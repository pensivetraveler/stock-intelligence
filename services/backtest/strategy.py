"""Strategy definitions: validation, fingerprints and the declarative rule evaluator.

A definition is plain JSON. `rules` definitions are evaluated here and never run code;
`python` definitions carry source code that only ever runs in the sandbox worker.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any
from zoneinfo import ZoneInfo

from services.backtest.data_indicators import DATA_INDICATORS
from services.backtest.indicators import (
    INDICATORS,
    SOURCE_INDICATORS,
    SOURCES,
    Bar,
    Series,
    compute,
)
from services.custom_indicators.runner import IndicatorError, clean_params

COMPARISONS = ("cross_above", "cross_below", "gt", "gte", "lt", "lte")
PRICES = ("open", "high", "low", "close", "volume")
#: Larger timeframes an indicator operand may be computed on (ADR 0027, 0034, 0039).
HIGHER_TIMEFRAMES = ("15m", "30m", "60m", "120m", "240m", "1d", "1w")


def timeframe_rank(timeframe: str) -> int:
    """Minutes in a timeframe, for ordering: 1d and 1w count as a day and a week."""
    if timeframe == "1d":
        return 24 * 60
    if timeframe == "1w":
        return 7 * 24 * 60
    match = re.fullmatch(r"(\d+)m", timeframe)
    return int(match.group(1)) if match else 0


def higher_choices(run_timeframe: str) -> tuple[str, ...]:
    """Larger timeframes a run on `run_timeframe` can use, like the chart's choices."""
    return tuple(t for t in HIGHER_TIMEFRAMES if timeframe_rank(t) > timeframe_rank(run_timeframe))


SIZING_MODES = ("percent_equity", "fixed_cash", "fixed_shares")
# Only with a setup (ADR 0061): shares so that a stop at the setup's stop loses this % of equity.
SETUP_SIZING_MODES = (*SIZING_MODES, "risk_pct")
SETUP_KINDS = ("base_fib",)
BASE_FIELDS = ("open", "high", "low", "close", "volume", "value")
MAX_LEGS = 4
MAX_TARGETS = 4
MAX_SETUP_BARS = 500
MAX_CODE_BYTES = 100_000
MAX_DEPTH = 6
MAX_CONDITIONS = 40
MAX_BARS_BACK = 500
MAX_ATR_LENGTH = 500
CLOCK_TIME = re.compile(r"^([01][0-9]|2[0-3]):[0-5][0-9]$")
CUSTOM_TYPE = re.compile(r"^py:([A-Za-z0-9_-]{1,64})@([1-9][0-9]{0,8})$")

# A saved Python indicator version (ADR 0023) by ID and version; raises LookupError.
CustomLookup = Callable[[str, int], dict[str, Any]]


class StrategyError(ValueError):
    """A strategy definition is invalid."""


def canonical(definition: dict[str, Any]) -> str:
    return json.dumps(definition, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def fingerprint(definition: dict[str, Any]) -> str:
    return hashlib.sha256(canonical(definition).encode()).hexdigest()


def _decimal(value: object, what: str, low: Decimal, high: Decimal) -> str:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise StrategyError(f"{what} must be a number")
    try:
        number = Decimal(str(value))
    except InvalidOperation as exc:
        raise StrategyError(f"{what} must be a number") from exc
    if not number.is_finite() or not low <= number <= high:
        raise StrategyError(f"{what} must be between {low} and {high}")
    return format(number.normalize(), "f")


def parse_custom(indicator: str) -> tuple[str, int] | None:
    """`py:<id>@<version>` -> (id, version); None for a built-in indicator ID."""
    match = CUSTOM_TYPE.fullmatch(indicator)
    return None if match is None else (match.group(1), int(match.group(2)))


def _custom_operand(value: dict[str, Any], custom: CustomLookup | None) -> dict[str, Any]:
    indicator = str(value["indicator"])
    parsed = parse_custom(indicator)
    if parsed is None:
        raise StrategyError(f"{indicator!r} must look like py:<indicator_id>@<version>")
    if custom is None:
        raise StrategyError("Python indicators need the indicator store (set SIW_DATA_DIR)")
    try:
        saved = custom(*parsed)
    except LookupError as exc:
        raise StrategyError(f"{indicator} is not a saved Python indicator version") from exc
    params = value.get("params", {})
    if not isinstance(params, dict):
        raise StrategyError("indicator params must be an object")
    output = value.get("output", saved["outputs"][0])
    if output not in saved["outputs"]:
        raise StrategyError(f"{indicator} has no output {output!r}")
    extra = set(value) - {"indicator", "params", "output"}
    if extra:
        raise StrategyError(f"unexpected operand fields: {', '.join(sorted(extra))}")
    try:
        clean_params(saved, params)
    except IndicatorError as exc:
        raise StrategyError(f"{indicator}: {exc}") from exc
    return {"indicator": indicator, "params": dict(params), "output": output}


def _data_operand(value: dict[str, Any]) -> dict[str, Any]:
    """An operand read from outside the bars (`data_indicators`): no params or source."""
    indicator = str(value["indicator"])
    outputs = DATA_INDICATORS[indicator]
    output = value.get("output", outputs[0])
    if output not in outputs:
        raise StrategyError(f"{indicator} has no output {output!r}")
    extra = set(value) - {"indicator", "params", "output"}
    if extra:
        raise StrategyError(f"unexpected operand fields: {', '.join(sorted(extra))}")
    if value.get("params", {}) != {}:
        raise StrategyError(f"{indicator} takes no params")
    return {"indicator": indicator, "params": {}, "output": output}


def _operand(
    value: object, custom: CustomLookup | None = None, base_ok: bool = False
) -> dict[str, Any]:
    """An operand, optionally `offset` bars back and scaled by `mult`; absent keeps old
    fingerprints.

    `base_ok`: a setup's breakout condition may read the base bar (`{"base": "high"}`)."""
    if isinstance(value, dict) and "base" in value:
        if not base_ok:
            raise StrategyError("a base bar value is only for a setup's breakout condition")
        if set(value) != {"base"} or value["base"] not in BASE_FIELDS:
            raise StrategyError(f"base must be one of {', '.join(BASE_FIELDS)}, alone")
        return {"base": value["base"]}
    if isinstance(value, dict) and "mult" in value:
        # "1.3 times the 20-day average volume", "0.65 of the 52-week high": an indicator or
        # price operand scaled by a fixed number (card 841c304b, 2026-11-28).
        if "value" in value:
            raise StrategyError("a fixed value takes no mult; write the product")
        mult = _decimal(value["mult"], "mult", Decimal("0.0001"), Decimal(1000))
        rest = {name: item for name, item in value.items() if name != "mult"}
        return {**_operand(rest, custom, base_ok), "mult": mult}
    if not isinstance(value, dict) or "offset" not in value:
        return _current_operand(value, custom)
    offset = value["offset"]
    if isinstance(offset, bool) or not isinstance(offset, int) or not 1 <= offset <= MAX_BARS_BACK:
        raise StrategyError(f"offset must be a whole number from 1 to {MAX_BARS_BACK}")
    if "value" in value:
        raise StrategyError("a fixed value has no earlier bar")
    rest = {name: item for name, item in value.items() if name != "offset"}
    return {**_current_operand(rest, custom), "offset": offset}


def _current_operand(value: object, custom: CustomLookup | None = None) -> dict[str, Any]:
    if not isinstance(value, dict) or len(value) == 0:
        raise StrategyError("an operand must be an indicator, a price or a value")
    if "indicator" in value and str(value.get("indicator")).startswith("py:"):
        return _custom_operand(value, custom)
    if "indicator" in value and value.get("indicator") in DATA_INDICATORS:
        return _data_operand(value)
    if "indicator" in value:
        indicator_id = value.get("indicator")
        spec = INDICATORS.get(str(indicator_id))
        if spec is None:
            raise StrategyError(f"unknown indicator {indicator_id!r}")
        params = value.get("params", {})
        if not isinstance(params, dict):
            raise StrategyError("indicator params must be an object")
        output = value.get("output", spec.outputs[0])
        if output not in spec.outputs:
            raise StrategyError(f"{indicator_id} has no output {output!r}")
        extra = set(value) - {"indicator", "params", "output", "source", "timeframe"}
        if extra:
            raise StrategyError(f"unexpected operand fields: {', '.join(sorted(extra))}")
        # The chart's "Source" (ADR 0039); the close when absent, so older definitions
        # keep their meaning and fingerprint.
        source = value.get("source", "close")
        if source not in SOURCES:
            raise StrategyError(f"source must be one of {', '.join(SOURCES)}")
        if source != "close" and indicator_id not in SOURCE_INDICATORS:
            raise StrategyError(f"{indicator_id} takes no source: it reads more than the close")
        clean: dict[str, float] = {}
        for name, number in params.items():
            if name not in spec.params:
                raise StrategyError(f"{indicator_id} does not take {name}")
            if isinstance(number, bool) or not isinstance(number, (int, float)):
                raise StrategyError(f"{indicator_id} {name} must be a number")
            clean[name] = number
        try:
            compute(str(indicator_id), [], clean)  # checks the parameter ranges
        except ValueError as exc:
            raise StrategyError(str(exc)) from exc
        operand: dict[str, Any] = {"indicator": indicator_id, "params": clean, "output": output}
        if source != "close":
            operand["source"] = source
        # A larger timeframe (ADR 0039 amendment B3); absent: the run's own bars. Whether
        # it is larger than the run's is checked when a run starts.
        if "timeframe" in value:
            if value["timeframe"] not in HIGHER_TIMEFRAMES:
                raise StrategyError(f"timeframe must be one of {', '.join(HIGHER_TIMEFRAMES)}")
            operand["timeframe"] = value["timeframe"]
        return operand
    if set(value) == {"price"}:
        if value["price"] not in PRICES:
            raise StrategyError(f"price must be one of {', '.join(PRICES)}")
        return {"price": value["price"]}
    if set(value) == {"value"}:
        return {"value": _decimal(value["value"], "value", Decimal("-1e12"), Decimal("1e12"))}
    raise StrategyError("an operand must be an indicator, a price or a value")


def _time_window(value: object) -> dict[str, str]:
    """A bar's start in the exchange's local time: `from` <= start < `to`, same day."""
    if not isinstance(value, dict) or set(value) != {"from", "to"}:
        raise StrategyError("a time condition needs exactly from and to")
    start, end = value["from"], value["to"]
    if not isinstance(start, str) or not isinstance(end, str):
        raise StrategyError("time condition from and to must look like 09:30")
    if not CLOCK_TIME.fullmatch(start) or not CLOCK_TIME.fullmatch(end):
        raise StrategyError("time condition from and to must look like 09:30")
    if start >= end:
        raise StrategyError("time condition from must be before to")
    return {"from": start, "to": end}


def _condition(
    value: object,
    depth: int,
    counter: list[int],
    custom: CustomLookup | None,
    base_ok: bool = False,
) -> dict[str, Any]:
    counter[0] += 1
    if counter[0] > MAX_CONDITIONS:
        raise StrategyError(f"a rule may hold at most {MAX_CONDITIONS} conditions")
    if depth > MAX_DEPTH:
        raise StrategyError("conditions are nested too deeply")
    if not isinstance(value, dict):
        raise StrategyError("a condition must be an object")
    for group in ("all", "any"):
        if group in value:
            items = value[group]
            if set(value) != {group} or not isinstance(items, list) or not items:
                raise StrategyError(f"{group!r} must be the only field and a non-empty list")
            return {
                group: [_condition(item, depth + 1, counter, custom, base_ok) for item in items]
            }
    if "time" in value:
        if set(value) != {"time"}:
            raise StrategyError("'time' must be the only field of its condition")
        return {"time": _time_window(value["time"])}
    if set(value) != {"op", "left", "right"} or value["op"] not in COMPARISONS:
        raise StrategyError(f"a comparison needs op ({', '.join(COMPARISONS)}), left and right")
    return {
        "op": value["op"],
        "left": _operand(value["left"], custom, base_ok),
        "right": _operand(value["right"], custom, base_ok),
    }


def _order(value: object, what: str) -> dict[str, Any]:
    """A rules strategy's order: market, or limit/stop at an offset from the signal close."""
    if not isinstance(value, dict) or value.get("type") not in ("market", "limit", "stop"):
        raise StrategyError(f"{what} type must be market, limit or stop")
    if value["type"] == "market":
        if set(value) != {"type"}:
            raise StrategyError(f"a market {what} takes no price or expiry")
        return {"type": "market"}
    if set(value) - {"type", "offset_pct", "expire_bars"} or "offset_pct" not in value:
        raise StrategyError(f"a {value['type']} {what} needs offset_pct (and may set expire_bars)")
    expire = value.get("expire_bars", 1)
    if isinstance(expire, bool) or not isinstance(expire, int) or not 1 <= expire <= 100:
        raise StrategyError(f"{what} expire_bars must be a whole number from 1 to 100")
    return {
        "type": value["type"],
        "offset_pct": _decimal(
            value["offset_pct"], f"{what} offset_pct", Decimal(-90), Decimal(1000)
        ),
        "expire_bars": expire,
    }


def _risk(definition: dict[str, Any], clean: dict[str, Any]) -> None:
    for name in ("stop_loss_pct", "take_profit_pct"):
        value = definition.get(name)
        clean[name] = (
            None if value is None else _decimal(value, name, Decimal("0.01"), Decimal("1000"))
        )
    clean["max_positions"] = _max_positions(definition)


def _atr_distance(value: dict[str, Any], what: str) -> dict[str, Any]:
    length = value.get("length")
    if isinstance(length, bool) or not isinstance(length, int) or not 1 <= length <= MAX_ATR_LENGTH:
        raise StrategyError(f"{what} length must be a whole number from 1 to {MAX_ATR_LENGTH}")
    return {
        "length": length,
        "mult": _decimal(value.get("mult"), f"{what} mult", Decimal("0.01"), Decimal(100)),
    }


def _protective_stops(definition: dict[str, Any], clean: dict[str, Any]) -> None:
    """ATR and trailing stops; left out when unused, so saved strategies keep fingerprints."""
    atr = definition.get("stop_loss_atr")
    if atr is not None:
        if clean["stop_loss_pct"] is not None:
            raise StrategyError("use stop_loss_pct or stop_loss_atr, not both")
        if not isinstance(atr, dict) or set(atr) != {"length", "mult"}:
            raise StrategyError("stop_loss_atr needs exactly length and mult")
        clean["stop_loss_atr"] = _atr_distance(atr, "stop_loss_atr")
    trailing = definition.get("trailing_stop")
    if trailing is None:
        return
    mode = trailing.get("mode") if isinstance(trailing, dict) else None
    if mode == "pct":
        if set(trailing) != {"mode", "value"}:
            raise StrategyError("a pct trailing_stop needs exactly mode and value")
        clean["trailing_stop"] = {
            "mode": "pct",
            "value": _decimal(
                trailing["value"], "trailing_stop value", Decimal("0.01"), Decimal(100)
            ),
        }
    elif mode == "atr":
        if set(trailing) != {"mode", "length", "mult"}:
            raise StrategyError("an atr trailing_stop needs exactly mode, length and mult")
        clean["trailing_stop"] = {"mode": "atr", **_atr_distance(trailing, "trailing_stop")}
    else:
        raise StrategyError("trailing_stop mode must be pct or atr")


def _bars(value: object, what: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= MAX_SETUP_BARS:
        raise StrategyError(f"{what} must be a whole number from 1 to {MAX_SETUP_BARS}")
    return value


def _level(value: object, what: str) -> str:
    return _decimal(value, what, Decimal(0), Decimal(1))


def _setup(value: object, counter: list[int], custom: CustomLookup | None) -> dict[str, Any]:
    """A base-bar Fibonacci setup (ADR 0061): legs, their targets and the stop line."""
    fields = {"kind", "base", "breakout", "breakout_within", "entry_within", "legs"}
    fields |= {"stop_level", "breakeven_after_target"}
    if not isinstance(value, dict) or set(value) != fields:
        raise StrategyError(f"a setup needs exactly {', '.join(sorted(fields))}")
    if value["kind"] not in SETUP_KINDS:
        raise StrategyError(f"setup kind must be one of {', '.join(SETUP_KINDS)}")
    breakout = value["breakout"]
    legs = value["legs"]
    if not isinstance(legs, list) or not 1 <= len(legs) <= MAX_LEGS:
        raise StrategyError(f"a setup needs 1 to {MAX_LEGS} legs")
    stop = _level(value["stop_level"], "stop_level")
    clean_legs: list[dict[str, Any]] = []
    previous = Decimal(-1)
    for n, leg in enumerate(legs):
        what = f"leg {n}"
        if not isinstance(leg, dict) or set(leg) != {"level", "size_pct", "targets"}:
            raise StrategyError(f"{what} needs exactly level, size_pct and targets")
        level = _level(leg["level"], f"{what} level")
        if Decimal(level) <= previous:
            raise StrategyError("legs must go deeper: each level above the one before")
        if Decimal(level) >= Decimal(stop):
            raise StrategyError(f"{what} level must be above the stop line (below stop_level)")
        previous = Decimal(level)
        targets = leg["targets"]
        if not isinstance(targets, list) or not 1 <= len(targets) <= MAX_TARGETS:
            raise StrategyError(f"{what} needs 1 to {MAX_TARGETS} targets")
        clean_targets: list[dict[str, str]] = []
        above = Decimal(level)
        for k, target in enumerate(targets):
            name = f"{what} target {k}"
            if not isinstance(target, dict) or set(target) != {"level", "sell_pct"}:
                raise StrategyError(f"{name} needs exactly level and sell_pct")
            line = _level(target["level"], f"{name} level")
            if Decimal(line) >= above:
                raise StrategyError(f"{name} must be above the one before (a smaller level)")
            above = Decimal(line)
            share = _decimal(target["sell_pct"], f"{name} sell_pct", Decimal("0.01"), Decimal(100))
            clean_targets.append({"level": line, "sell_pct": share})
        if Decimal(clean_targets[-1]["sell_pct"]) != 100:
            raise StrategyError(f"{what}'s last target must sell 100 (what is left)")
        size = _decimal(leg["size_pct"], f"{what} size_pct", Decimal("0.01"), Decimal(100))
        clean_legs.append({"level": level, "size_pct": size, "targets": clean_targets})
    if sum(Decimal(leg["size_pct"]) for leg in clean_legs) != 100:
        raise StrategyError("the legs' size_pct must add up to 100")
    if not isinstance(value["breakeven_after_target"], bool):
        raise StrategyError("breakeven_after_target must be true or false")
    return {
        "kind": value["kind"],
        "base": _condition(value["base"], 0, counter, custom),
        "breakout": None
        if breakout is None
        else _condition(breakout, 0, counter, custom, base_ok=True),
        "breakout_within": _bars(value["breakout_within"], "breakout_within"),
        "entry_within": _bars(value["entry_within"], "entry_within"),
        "legs": clean_legs,
        "stop_level": stop,
        "breakeven_after_target": value["breakeven_after_target"],
    }


def _sizing(definition: dict[str, Any], modes: tuple[str, ...]) -> dict[str, str]:
    sizing = definition.get("sizing", {"mode": "percent_equity", "value": 10})
    if not isinstance(sizing, dict) or sizing.get("mode") not in modes:
        raise StrategyError(f"sizing mode must be one of {', '.join(modes)}")
    if set(sizing) != {"mode", "value"}:
        raise StrategyError("sizing needs exactly mode and value")
    mode = sizing["mode"]
    high = Decimal("100") if mode in ("percent_equity", "risk_pct") else Decimal("1e12")
    amount = _decimal(sizing["value"], "sizing value", Decimal("0.0001"), high)
    if mode == "fixed_shares" and Decimal(amount) != Decimal(amount).to_integral_value():
        raise StrategyError("fixed_shares must be a whole number")
    return {"mode": mode, "value": amount}


def _max_positions(definition: dict[str, Any]) -> int:
    limit = definition.get("max_positions", 10)
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise StrategyError("max_positions must be a whole number from 1 to 100")
    return int(limit)


def uses_time_conditions(condition: dict[str, Any] | None) -> bool:
    if condition is None:
        return False
    if "time" in condition:
        return True
    return any(uses_time_conditions(item) for g in ("all", "any") for item in condition.get(g, []))


def validate_definition(definition: object, custom: CustomLookup | None = None) -> dict[str, Any]:
    """Return the normalized definition, or raise StrategyError.

    `custom` resolves `py:<id>@<version>` operands; without it they are refused.
    """
    if not isinstance(definition, dict):
        raise StrategyError("a strategy definition must be an object")
    kind = definition.get("type")
    clean: dict[str, Any] = {"type": kind}
    if kind == "rules" and "setup" in definition:
        # A setup strategy (ADR 0061) places and manages its own orders: nothing else trades.
        extra = set(definition) - {"type", "setup", "sizing", "max_positions"}
        if extra:
            raise StrategyError(f"a setup strategy does not take: {', '.join(sorted(extra))}")
        counter = [0]
        clean["setup"] = _setup(definition["setup"], counter, custom)
        clean["sizing"] = _sizing(definition, SETUP_SIZING_MODES)
        clean["max_positions"] = _max_positions(definition)
    elif kind == "rules":
        allowed = {"type", "entry", "exit", "stop_loss_pct", "take_profit_pct"}
        allowed |= {"sizing", "max_positions", "entry_order", "exit_order"}
        allowed |= {"stop_loss_atr", "trailing_stop"}
        extra = set(definition) - allowed
        if extra:
            raise StrategyError(f"unexpected fields: {', '.join(sorted(extra))}")
        counter = [0]
        clean["entry"] = _condition(definition.get("entry"), 0, counter, custom)
        exit_rule = definition.get("exit")
        clean["exit"] = None if exit_rule is None else _condition(exit_rule, 0, counter, custom)
        clean["sizing"] = _sizing(definition, SIZING_MODES)
        # Absent means market at the next open, as before (keeps old fingerprints).
        for name in ("entry_order", "exit_order"):
            if name in definition:
                clean[name] = _order(definition[name], name.replace("_", " "))
        _risk(definition, clean)
        _protective_stops(definition, clean)
    elif kind == "python":
        extra = set(definition) - {"type", "code", "params", "stop_loss_pct", "take_profit_pct"}
        extra -= {"max_positions"}
        if extra:
            raise StrategyError(f"unexpected fields: {', '.join(sorted(extra))}")
        code = definition.get("code")
        if not isinstance(code, str) or not code.strip():
            raise StrategyError("a Python strategy needs code")
        if len(code.encode()) > MAX_CODE_BYTES:
            raise StrategyError(f"code must be at most {MAX_CODE_BYTES} bytes")
        try:
            compile(code, "<strategy>", "exec")
        except SyntaxError as exc:
            raise StrategyError(f"code does not compile: line {exc.lineno}: {exc.msg}") from exc
        params = definition.get("params", {})
        if not isinstance(params, dict) or len(canonical(params)) > 10_000:
            raise StrategyError("params must be a small JSON object")
        clean["code"] = code
        clean["params"] = params
        _risk(definition, clean)
    else:
        raise StrategyError("type must be rules or python")
    return clean


@dataclass(frozen=True)
class HigherBars:
    """One larger timeframe's final bars for a rule (B3), and for each of the run's bars
    the index of the latest larger bar published by that bar's end (-1: none yet)."""

    bars: Sequence[Bar]
    visible: Sequence[int]


def visible_index(published: Sequence[int], ends: Sequence[int]) -> list[int]:
    """For each run bar end, the last larger bar whose publication time is no later.

    `published` is each larger bar's `max(interval end, available_at)` in epoch seconds,
    oldest first; `ends` the run bars' interval ends. The same rule as the chart's
    `alignToChart` (ADR 0027): a value steps forward only once its bar is published."""
    out: list[int] = []
    j = -1
    for end in ends:
        while j + 1 < len(published) and published[j + 1] <= end:
            j += 1
        out.append(j)
    return out


@dataclass
class RuleEvaluator:
    """Evaluates a rules definition over one instrument's bars, one index at a time.

    Indicator series are computed once over all bars; they are causal (checked by tests),
    so the value at index i depends only on bars 0..i. A missing value makes a condition
    false. Python indicator series (`py:` operands) are not computed here: the caller puts
    them in `custom_series`, keyed by `canonical(operand)`.
    """

    definition: dict[str, Any]
    bars: Sequence[Bar]
    time_zone: str
    custom_series: dict[str, Series] = field(default_factory=dict)
    _cache: dict[str, Series] = field(default_factory=dict)
    # The setup's base bar (ADR 0061), read by `{"base": ...}` operands; None: no value.
    base_index: int | None = None
    # Larger-timeframe bars by timeframe, for operands with a `timeframe` (B3).
    higher: dict[str, HigherBars] = field(default_factory=dict)

    def _series(self, operand: dict[str, Any]) -> Series | None:
        if "indicator" not in operand:
            return None
        key = canonical(operand)
        if key in self.custom_series:
            return self.custom_series[key]
        if parse_custom(operand["indicator"]) is not None:
            raise StrategyError(f"{operand['indicator']} was not computed for this run")
        if operand["indicator"] in DATA_INDICATORS:
            raise StrategyError(f"{operand['indicator']} was not loaded for this run")
        if key not in self._cache:
            timeframe = operand.get("timeframe")
            higher = None if timeframe is None else self.higher.get(timeframe)
            if timeframe is not None and higher is None:
                raise StrategyError(f"{timeframe} bars were not loaded for this run")
            outputs = compute(
                operand["indicator"],
                self.bars if higher is None else higher.bars,
                operand["params"],
                self.time_zone,
                operand.get("source", "close"),
            )
            series = outputs[operand["output"]]
            if higher is not None:
                # Computed on the larger bars, read on the run's: a run bar sees the
                # latest larger bar published by its own end, never a forming one.
                series = [series[j] if j >= 0 else None for j in higher.visible]
            self._cache[key] = series
        return self._cache[key]

    def _value(self, operand: dict[str, Any], i: int) -> float | None:
        if "base" in operand:
            # Only bars before i: the base bar always closed before its breakout.
            if self.base_index is None or self.base_index >= i:
                return None
            bar = self.bars[self.base_index]
            if operand["base"] == "value":
                return bar.close * bar.volume
            return float(getattr(bar, operand["base"]))
        if "mult" in operand:
            unscaled = {name: item for name, item in operand.items() if name != "mult"}
            found = self._value(unscaled, i)
            return None if found is None else found * float(operand["mult"])
        i -= operand.get("offset", 0)
        if i < 0:
            return None
        series = self._series(operand)
        if series is not None:
            return series[i]
        if "price" in operand:
            return float(getattr(self.bars[i], operand["price"]))
        return float(operand["value"])

    def value(self, operand: dict[str, Any], i: int) -> float | None:
        """An operand's value at index i, as a condition sees it (None when missing)."""
        return self._value(operand, i)

    def _in_window(self, window: dict[str, str], i: int) -> bool:
        start = datetime.fromtimestamp(self.bars[i].time, ZoneInfo(self.time_zone))
        return window["from"] <= start.strftime("%H:%M") < window["to"]

    def holds(self, condition: dict[str, Any], i: int) -> bool:
        if "all" in condition:
            return all(self.holds(item, i) for item in condition["all"])
        if "any" in condition:
            return any(self.holds(item, i) for item in condition["any"])
        if "time" in condition:
            return self._in_window(condition["time"], i)
        left, right = self._value(condition["left"], i), self._value(condition["right"], i)
        if left is None or right is None:
            return False
        op = condition["op"]
        if op in ("cross_above", "cross_below"):
            before_left = self._value(condition["left"], i - 1)
            before_right = self._value(condition["right"], i - 1)
            if before_left is None or before_right is None:
                return False
            if op == "cross_above":
                return before_left <= before_right and left > right
            return before_left >= before_right and left < right
        return {
            "gt": left > right,
            "gte": left >= right,
            "lt": left < right,
            "lte": left <= right,
        }[op]
