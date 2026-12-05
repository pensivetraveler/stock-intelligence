"""Rule candidates from one ledger's trades (ADR 0064 §4, stage 2). No LLM.

What it does, step by step:

1. **Entries.** The chosen trades' entry days (long trades only; several trades of one
   instrument on one day are one entry). They come from one ledger and one book.
2. **Snapshot at decision time.** Each entry is described by daily bars that had
   *closed before the entry day began*: the previous session's close. This is the
   conservative reading ADR 0064 asks for when the fill time is coarse, and it is used
   for every trade so a candidate means the same thing whatever the time precision.
   A rule built this way signals on that session's close and enters at the next open,
   which is how the backtest engine runs a daily rules strategy.
3. **Control set.** Days the same instrument was *not* entered: sessions from 60 before
   its first entry to its last activity, minus entry days and days a position was held.
4. **Features.** A fixed list of engine indicators, each written as a rule operand pair,
   so a threshold on a feature *is* a rule condition (`left >= right * t`). A feature
   whose warm-up is longer than the history before more than 10% of the entries is left
   out (mondash #505).
5. **Search (script, no LLM).** Thresholds are quantiles of the entry values, rounded
   to three significant digits. Single conditions are scored by recall on entries minus
   the share of control days they fire on (Youden's J), with at least half the entries
   kept; the best are extended by AND with other features up to three conditions (a
   beam over one path of a shallow decision tree).
6. **Report.** Every candidate is turned into a rules strategy, validated, and its
   numbers are recomputed with the engine's own `RuleEvaluator`, so the report says what
   a backtest of it would see. With 20 or more entries the first 70% (by date) choose
   the thresholds and the rest only check them (walk-forward, ADR 0032).
7. **Exit.** Take-profit and stop-loss come from the median gain and loss of the closed
   trades. There is no exit condition.

Below 30 entries the result is explanatory only and cannot be saved (ADR 0064 §8-5).
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from services.backtest.indicators import Bar
from services.backtest.strategy import RuleEvaluator, validate_definition

MIN_ENTRIES = 30
WALK_FORWARD_MIN = 20
FIT_SHARE = 0.7
CONTROL_SESSIONS_BEFORE = 60
WARMUP_SESSIONS = 250
MAX_MISSING_SHARE = 0.10
MIN_RECALL = 0.5
# A condition is added only when it raises the score by at least this much: otherwise
# the search pads candidates with conditions that hold almost always (RSI >= 9).
MIN_GAIN = 0.02
BEAM = 6
MAX_CONDITIONS = 3
TOP_CANDIDATES = 5
QUANTILES = tuple(q / 20 for q in range(0, 21))  # includes the lowest and highest entry
MAX_INSTRUMENTS = 40
INFERENCE_VERSION = "rule-inference-1"


@dataclass(frozen=True)
class Feature:
    key: str
    label: str
    left: dict[str, Any]
    # None: compare `left` with a fixed value; else the ratio left / right.
    right: dict[str, Any] | None
    warmup: int


def _ind(indicator: str, output: str = "value", **params: float) -> dict[str, Any]:
    return {"indicator": indicator, "params": dict(params), "output": output}


FEATURES: tuple[Feature, ...] = (
    Feature("rsi14", "RSI(14)", _ind("rsi", length=14), None, 42),
    Feature("close_sma20", "close/SMA(20)", {"price": "close"}, _ind("sma", length=20), 20),
    Feature("close_sma60", "close/SMA(60)", {"price": "close"}, _ind("sma", length=60), 60),
    Feature(
        "volume_avg20",
        "volume/avg volume(20)",
        {"price": "volume"},
        _ind("volma", "average", length=20),
        20,
    ),
    Feature(
        "close_5d",
        "close/close 5 sessions ago",
        {"price": "close"},
        {"price": "close", "offset": 5},
        6,
    ),
    Feature(
        "close_high20",
        "close/20-session high",
        {"price": "close"},
        _ind("dc", "upper", length=20),
        20,
    ),
    Feature("bbpb20", "Bollinger %B(20)", _ind("bbpb", length=20, mult=2), None, 20),
    Feature("atr14_pct", "ATR(14)/close", _ind("atr", length=14), {"price": "close"}, 42),
)
BY_KEY = {feature.key: feature for feature in FEATURES}


def register_features(features: Sequence[Feature]) -> None:
    """Make another feature list's keys known to the condition helpers."""
    for feature in features:
        BY_KEY[feature.key] = feature


class InferenceError(ValueError):
    """The selection cannot be inferred from (not one bad instrument)."""


@dataclass(frozen=True)
class Entry:
    instrument_id: str
    day: date


@dataclass(frozen=True)
class TradeInput:
    """What inference needs from one trade of the selection."""

    trade_id: str
    instrument_id: str
    opened_on: date
    last_day: date  # closing day, or the last fill's day when still open
    long: bool
    return_pct: Decimal | None  # closed trades: average exit / average entry - 1, in %
    holding_days: int | None


@dataclass
class _Instrument:
    instrument_id: str
    bars: list[Bar]
    days: list[date]
    evaluator: RuleEvaluator
    signal: dict[date, int] = field(default_factory=dict)  # entry day -> signal index
    control: list[int] = field(default_factory=list)  # signal indexes of control days


@dataclass(frozen=True)
class _Point:
    """One signal index: an entry (positive) or a control day."""

    instrument: str
    index: int
    day: date  # the day that would be entered (the session after the signal)
    positive: bool


Condition = tuple[str, str, float]  # feature key, "gte" | "lte", threshold


def _round3(value: float, direction: str = "nearest") -> float:
    """Three significant digits. `down`/`up` round so a `gte`/`lte` threshold still keeps
    the value it was taken from."""
    if value == 0 or not math.isfinite(value):
        return value
    digits = 2 - int(math.floor(math.log10(abs(value))))
    scale = 10.0**digits
    if direction == "down":
        return math.floor(value * scale) / scale
    if direction == "up":
        return math.ceil(value * scale) / scale
    return round(value, digits)


def _text(value: float) -> str:
    return format(Decimal(repr(value)).normalize(), "f")


def condition_document(condition: Condition) -> dict[str, Any]:
    key, op, threshold = condition
    feature = BY_KEY[key]
    if feature.right is None:
        return {"op": op, "left": feature.left, "right": {"value": _text(threshold)}}
    return {"op": op, "left": feature.left, "right": {**feature.right, "mult": _text(threshold)}}


def condition_label(condition: Condition) -> str:
    key, op, threshold = condition
    return f"{BY_KEY[key].label} {'≥' if op == 'gte' else '≤'} {_text(threshold)}"


def _feature_value(item: _Instrument, feature: Feature, index: int) -> float | None:
    if index < feature.warmup:
        return None
    left = item.evaluator.value(feature.left, index)
    if left is None:
        return None
    if feature.right is None:
        return left
    right = item.evaluator.value(feature.right, index)
    if right is None or right <= 0:
        return None
    return left / right


def entries_of(trades: Sequence[TradeInput]) -> list[Entry]:
    return sorted(
        {Entry(t.instrument_id, t.opened_on) for t in trades if t.long},
        key=lambda e: (e.day, e.instrument_id),
    )


def _prepare(
    instrument_id: str,
    bars: Sequence[Bar],
    days: Sequence[date],
    entry_days: set[date],
    held: list[tuple[date, date]],
    time_zone: str,
) -> _Instrument:
    item = _Instrument(
        instrument_id,
        list(bars),
        list(days),
        RuleEvaluator({}, list(bars), time_zone),
    )
    for day in sorted(entry_days):
        before = [i for i, d in enumerate(item.days) if d < day]
        # The previous session must be recent: a gap of more than a week means bars are
        # missing, and an older close would describe a different moment.
        if before and (day - item.days[before[-1]]).days <= 7:
            item.signal[day] = before[-1]
    if not entry_days:
        return item
    first = min(entry_days)
    last = max(end for _start, end in held) if held else max(entry_days)
    start_index = max(
        0, next((i for i, d in enumerate(item.days) if d >= first), 0) - CONTROL_SESSIONS_BEFORE
    )
    for i in range(start_index, len(item.days) - 1):
        next_day = item.days[i + 1]
        if next_day > last or next_day in entry_days:
            continue
        if any(start <= next_day <= end for start, end in held):
            continue
        item.control.append(i)
    return item


@dataclass
class _Sets:
    fit: list[_Point]
    check: list[_Point]


def _split(instruments: Mapping[str, _Instrument]) -> tuple[_Sets, date | None]:
    positives = sorted(
        (
            _Point(item.instrument_id, index, day, True)
            for item in instruments.values()
            for day, index in item.signal.items()
        ),
        key=lambda p: (p.day, p.instrument),
    )
    negatives = [
        _Point(item.instrument_id, i, item.days[i + 1], False)
        for item in instruments.values()
        for i in item.control
    ]
    if len(positives) < WALK_FORWARD_MIN:
        return _Sets(positives + negatives, []), None
    cut = positives[max(0, math.ceil(len(positives) * FIT_SHARE) - 1)].day
    fit = [p for p in positives + negatives if p.day <= cut]
    check = [p for p in positives + negatives if p.day > cut]
    return _Sets(fit, check), cut


class _Values:
    """Feature values of every point, computed once."""

    def __init__(
        self,
        instruments: Mapping[str, _Instrument],
        points: Sequence[_Point],
        features: Sequence[Feature] = FEATURES,
    ) -> None:
        self._values: dict[tuple[str, str, int], float | None] = {}
        for point in points:
            item = instruments[point.instrument]
            for feature in features:
                self._values[(feature.key, point.instrument, point.index)] = _feature_value(
                    item, feature, point.index
                )

    def get(self, key: str, point: _Point) -> float | None:
        return self._values[(key, point.instrument, point.index)]

    def holds(self, condition: Condition, point: _Point) -> bool:
        key, op, threshold = condition
        value = self.get(key, point)
        if value is None:
            return False
        return value >= threshold if op == "gte" else value <= threshold


def _score(conditions: Sequence[Condition], values: _Values, points: Sequence[_Point]) -> float:
    positives = [p for p in points if p.positive]
    negatives = [p for p in points if not p.positive]
    if not positives:
        return -1.0
    caught = sum(all(values.holds(c, p) for c in conditions) for p in positives)
    recall = caught / len(positives)
    if recall < MIN_RECALL:
        return -1.0
    fired = sum(all(values.holds(c, p) for c in conditions) for p in negatives)
    return recall - (fired / len(negatives) if negatives else 0.0)


def _best_condition(
    key: str, values: _Values, points: Sequence[_Point], base: Sequence[Condition]
) -> tuple[float, Condition] | None:
    """The best threshold for one feature, given the conditions already chosen."""
    kept = [p for p in points if p.positive and all(values.holds(c, p) for c in base)]
    sample = sorted(v for p in kept if (v := values.get(key, p)) is not None)
    if not sample:
        return None
    picks = {sample[min(len(sample) - 1, int(q * len(sample)))] for q in QUANTILES}
    options = sorted(
        {("gte", _round3(value, "down")) for value in picks}
        | {("lte", _round3(value, "up")) for value in picks}
    )
    best: tuple[float, Condition] | None = None
    for op, threshold in options:
        condition: Condition = (key, op, threshold)
        score = _score([*base, condition], values, points)
        if best is None or score > best[0]:
            best = (score, condition)
    return best if best is not None and best[0] > 0 else None


def search(
    usable: Sequence[str], values: _Values, points: Sequence[_Point]
) -> list[tuple[float, tuple[Condition, ...]]]:
    """Candidate condition sets, best first (scored on `points`)."""
    found: dict[frozenset[str], tuple[float, tuple[Condition, ...]]] = {}
    beam: list[tuple[float, tuple[Condition, ...]]] = []
    for key in usable:
        best = _best_condition(key, values, points, [])
        if best is not None:
            beam.append((best[0], (best[1],)))
    beam.sort(key=lambda item: -item[0])
    beam = beam[:BEAM]
    for score, conditions in beam:
        found[frozenset(c[0] for c in conditions)] = (score, conditions)
    for _depth in range(2, MAX_CONDITIONS + 1):
        grown: list[tuple[float, tuple[Condition, ...]]] = []
        for score, conditions in beam:
            used = {c[0] for c in conditions}
            for key in usable:
                if key in used:
                    continue
                best = _best_condition(key, values, points, conditions)
                if best is None or best[0] < score + MIN_GAIN:
                    continue
                combined = (*conditions, best[1])
                signature = frozenset(c[0] for c in combined)
                if signature not in found or found[signature][0] < best[0]:
                    found[signature] = (best[0], combined)
                    grown.append((best[0], combined))
        if not grown:
            break
        grown.sort(key=lambda item: -item[0])
        beam = grown[:BEAM]
    ranked = sorted(found.values(), key=lambda item: (-item[0], len(item[1])))
    # A longer set that does no better than one of its own subsets adds nothing.
    kept: list[tuple[float, tuple[Condition, ...]]] = []
    for score, conditions in ranked:
        keys = {c[0] for c in conditions}
        if any({c[0] for c in other} < keys and best > score - MIN_GAIN for best, other in kept):
            continue
        kept.append((score, conditions))
    return kept


def _metrics(
    definition: dict[str, Any], instruments: Mapping[str, _Instrument], points: Sequence[_Point]
) -> dict[str, Any]:
    """The candidate's numbers as the engine's evaluator sees them."""
    entry = definition["entry"]
    positives = [p for p in points if p.positive]
    negatives = [p for p in points if not p.positive]
    caught = sum(instruments[p.instrument].evaluator.holds(entry, p.index) for p in positives)
    fired = sum(instruments[p.instrument].evaluator.holds(entry, p.index) for p in negatives)
    return {
        "entries": len(positives),
        "caught": caught,
        "recall": _ratio(caught, len(positives)),
        "control_days": len(negatives),
        "control_fired": fired,
        "control_rate": _ratio(fired, len(negatives)),
    }


def _ratio(part: int, whole: int) -> str | None:
    return None if whole == 0 else format(Decimal(part) / Decimal(whole), ".4f")


def exit_levels(trades: Sequence[TradeInput]) -> dict[str, Any]:
    closed = [t for t in trades if t.long and t.return_pct is not None]
    gains = [float(t.return_pct) for t in closed if t.return_pct is not None and t.return_pct > 0]
    losses = [-float(t.return_pct) for t in closed if t.return_pct is not None and t.return_pct < 0]
    holding = [t.holding_days for t in closed if t.holding_days is not None]
    take = _round3(statistics.median(gains)) if gains else None
    stop = _round3(statistics.median(losses)) if losses else None
    return {
        "closed_trades": len(closed),
        "take_profit_pct": None if take is None or take < 0.01 else _text(take),
        "stop_loss_pct": None if stop is None or stop < 0.01 else _text(stop),
        "median_holding_days": None if not holding else _text(float(statistics.median(holding))),
    }


def infer(
    trades: Sequence[TradeInput],
    bars: Mapping[str, tuple[Sequence[Bar], Sequence[date], str]],
    skipped: Sequence[dict[str, str]] = (),
) -> dict[str, Any]:
    """Rule candidates for the trades. `bars` maps an instrument to its final daily bars,
    each bar's session date, and the exchange time zone (instruments without bars are
    in `skipped`)."""
    entries = entries_of(trades)
    by_instrument: dict[str, set[date]] = {}
    for entry in entries:
        by_instrument.setdefault(entry.instrument_id, set()).add(entry.day)
    held: dict[str, list[tuple[date, date]]] = {}
    for trade in trades:
        held.setdefault(trade.instrument_id, []).append((trade.opened_on, trade.last_day))
    skipped_list = list(skipped)
    instruments: dict[str, _Instrument] = {}
    for instrument_id, days in by_instrument.items():
        if instrument_id not in bars:
            continue
        series, sessions, zone = bars[instrument_id]
        item = _prepare(instrument_id, series, sessions, days, held[instrument_id], zone)
        missing = len(days) - len(item.signal)
        if missing:
            skipped_list.append(
                {
                    "instrument_id": instrument_id,
                    "reason": f"{missing} entry day(s) had no previous session bar",
                }
            )
        instruments[instrument_id] = item
    return candidates_for(
        instruments,
        exit_levels(trades),
        skipped_list,
        FEATURES,
        timeframe="1d",
        snapshot="previous_session_close",
        warmup_unit="sessions",
    )


def candidates_for(
    instruments: Mapping[str, _Instrument],
    levels: dict[str, Any],
    skipped_list: list[dict[str, str]],
    feature_list: Sequence[Feature],
    *,
    timeframe: str,
    snapshot: str,
    warmup_unit: str,
    extra: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Search, validate and report, for prepared instruments (daily or intraday)."""
    sets, cut = _split(instruments)
    all_points = sets.fit + sets.check
    values = _Values(instruments, all_points, feature_list)
    fit_positives = [p for p in sets.fit if p.positive]
    features: list[dict[str, Any]] = []
    usable = []
    for feature in feature_list:
        missing = sum(values.get(feature.key, p) is None for p in fit_positives)
        share = missing / len(fit_positives) if fit_positives else 1.0
        if share > MAX_MISSING_SHARE:
            features.append(
                {
                    "key": feature.key,
                    "label": feature.label,
                    "status": "excluded",
                    "reason": f"no value at {missing} of {len(fit_positives)} entries "
                    f"(warm-up {feature.warmup} {warmup_unit})",
                }
            )
        else:
            usable.append(feature.key)
            features.append(
                {"key": feature.key, "label": feature.label, "status": "used", "reason": None}
            )
    candidates = []
    for score, conditions in search(usable, values, sets.fit)[:TOP_CANDIDATES]:
        draft: dict[str, Any] = {
            "type": "rules",
            "entry": condition_document(conditions[0])
            if len(conditions) == 1
            else {"all": [condition_document(c) for c in conditions]},
        }
        for name in ("take_profit_pct", "stop_loss_pct"):
            if levels[name] is not None:
                draft[name] = levels[name]
        definition = validate_definition(draft)
        candidates.append(
            {
                "label": " & ".join(condition_label(c) for c in conditions),
                "conditions": [
                    {
                        "feature": key,
                        "op": op,
                        "threshold": _text(threshold),
                        "label": condition_label((key, op, threshold)),
                    }
                    for key, op, threshold in conditions
                ],
                "fit_score": format(Decimal(repr(score)), ".4f"),
                "definition": definition,
                "fit": _metrics(definition, instruments, sets.fit),
                "check": _metrics(definition, instruments, sets.check) if sets.check else None,
            }
        )
    count = len(fit_positives) + sum(p.positive for p in sets.check)
    return {
        "inference_version": INFERENCE_VERSION,
        "timeframe": timeframe,
        "snapshot": snapshot,
        "entries": count,
        "min_entries": MIN_ENTRIES,
        "explanatory_only": count < MIN_ENTRIES,
        "fit_until": None
        if cut is None
        else (cut.date() if isinstance(cut, datetime) else cut).isoformat(),
        "features": features,
        "skipped": skipped_list,
        "exit": levels,
        "candidates": candidates,
        **(extra or {}),
    }


def session_dates(bars: Sequence[Mapping[str, Any]], zone: Any) -> list[date]:
    return [
        datetime.fromisoformat(str(b["interval_start_utc"]).replace("Z", "+00:00"))
        .astimezone(zone)
        .date()
        for b in bars
    ]


def history_start(entries: Sequence[Entry], instrument_id: str) -> date:
    first = min(e.day for e in entries if e.instrument_id == instrument_id)
    # Sessions are ~70% of calendar days: enough room for warm-up plus the control window.
    sessions = WARMUP_SESSIONS + CONTROL_SESSIONS_BEFORE
    return first - timedelta(days=math.ceil(sessions / 0.68) + 10)


def utc_midnight(day: date) -> datetime:
    return datetime.combine(day, datetime.min.time(), timezone.utc)


LoadBars = Callable[[str, date, date], tuple[list[Bar], list[date], str]]


__all__ = [
    "FEATURES",
    "INFERENCE_VERSION",
    "MAX_INSTRUMENTS",
    "MIN_ENTRIES",
    "Entry",
    "InferenceError",
    "LoadBars",
    "TradeInput",
    "entries_of",
    "history_start",
    "infer",
    "session_dates",
]
