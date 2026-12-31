"""Stage 3 condition simulator (ADR 0057 §3 and implementation unit 8, mondash #135).

Replays the stage 3 flow watch (`services/screening/flow_watch.py`) over a past session
with other numbers: for every set of rules, at every closed minute from the moment a
candidate was first seen, would it have been eligible? The flow watch itself keeps the
numbers the user fixed (ADR 0057); this module only reports what other numbers would have
done, so they can be compared before anyone changes them.

- Candidates are the session's U0 record (`SIW_당일급등주`, ADR 0055), the same one the
  candidate list reads (this Mac's file or the copy pulled from the mini PC).
- Each minute's state uses that minute and the ones before it only, exactly as the live
  watch does; the default rules give the live watch's states (tested against
  `flow_watch.timeline`). Minutes before the candidate was first seen still fill the
  windows, but only minutes ending at or after it are counted.
- Halts come from the halt record under the data dir when there is one; halted minutes
  without a trade are left out of the windows, as in the live watch.
- Stage 2 (news) is not applied: every recorded candidate is replayed.
- A result built from bars fetched after the session is not what the live watch saw at
  the time (late prints, revisions). It is labelled as a replay.

Nothing is stored and no order is involved.
"""

from __future__ import annotations

import argparse
import itertools
import json
import statistics
import sys
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, fields
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from functools import partial
from pathlib import Path
from typing import Any

from services.screening import flow_watch
from services.screening.flow_watch import Minute, minutes_from_bars, settled_halts, tick_size
from services.screening.halts import HaltRead, HaltSpan

SIMULATOR_VERSION = "flow-simulator-2"
CONDITION_NAME = "SIW_당일급등주"
#: The most rule sets one run may compare (the product of the value lists).
MAX_RULE_SETS = 400


@dataclass(frozen=True)
class Rules:
    """The stage 3 numbers. Defaults are the ones the user fixed (ADR 0057 §3)."""

    min_dollars: Decimal = flow_watch.MIN_DOLLARS
    min_shares: Decimal = flow_watch.MIN_SHARES
    liquidity_window: int = flow_watch.LIQUIDITY_WINDOW
    liquidity_required: int = flow_watch.LIQUIDITY_REQUIRED
    volatility_window: int = flow_watch.VOLATILITY_WINDOW
    volatility_required: int = flow_watch.VOLATILITY_REQUIRED
    min_move_ratio: Decimal = flow_watch.MIN_MOVE_RATIO
    min_move_ticks: int = flow_watch.MIN_MOVE_TICKS

    def __post_init__(self) -> None:
        if not 0 < self.liquidity_required <= self.liquidity_window:
            raise ValueError("liquidity_required must be between 1 and liquidity_window")
        if not 0 < self.volatility_required <= self.volatility_window:
            raise ValueError("volatility_required must be between 1 and volatility_window")
        if self.min_dollars < 0 or self.min_shares < 0 or self.min_move_ratio < 0:
            raise ValueError("thresholds cannot be negative")
        if self.min_move_ticks < 0:
            raise ValueError("min_move_ticks cannot be negative")

    @property
    def is_live(self) -> bool:
        return self == Rules()

    def document(self) -> dict[str, Any]:
        return {
            "min_dollar_volume": _text(self.min_dollars),
            "min_volume": _text(self.min_shares),
            "liquidity": f"{self.liquidity_required}/{self.liquidity_window}",
            "volatility": f"{self.volatility_required}/{self.volatility_window}",
            "min_move_percent": _text(self.min_move_ratio * 100),
            "min_move_ticks": self.min_move_ticks,
            "live_rules": self.is_live,
        }


def _text(value: Decimal) -> str:
    text = format(value.normalize(), "f")
    return "0" if text in ("-0", "") else text


def _utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _parse(text: str) -> datetime:
    return datetime.fromisoformat(str(text).replace("Z", "+00:00"))


def liquid(minute: Minute, rules: Rules) -> bool:
    dollars = minute.dollars
    return (
        dollars is not None
        and minute.volume is not None
        and dollars >= rules.min_dollars
        and minute.volume >= rules.min_shares
    )


def volatile(minute: Minute, rules: Rules) -> bool:
    move = minute.move
    if move is None or minute.open is None or minute.open <= 0:
        return False
    return move / minute.open >= rules.min_move_ratio and move >= rules.min_move_ticks * tick_size(
        minute.open
    )


def states(
    minutes: Sequence[Minute], rules: Rules, halts: Sequence[HaltSpan] = ()
) -> list[tuple[datetime, str]]:
    """`(end of minute, state)` for every minute of the grid, as the live watch decides it
    (`flow_watch.timeline`) but with `rules`."""
    keep = max(rules.liquidity_window, rules.volatility_window)
    recent: list[Minute] = []
    out: list[tuple[datetime, str]] = []
    for minute in minutes:
        if not minute.left_out:
            recent.append(minute)
            if len(recent) > keep:
                del recent[0]
        as_of = minute.end_utc
        liquidity = recent[-rules.liquidity_window :]
        volatility = recent[-rules.volatility_window :]
        if any(h.open_at(as_of) for h in halts):
            state = "halted"
        elif any(m.kind == "unknown" for m in recent[-keep:]):
            state = "unknown"
        elif len(liquidity) < rules.liquidity_window or len(volatility) < rules.volatility_window:
            state = "warming_up"
        elif (
            sum(1 for m in liquidity if liquid(m, rules)) >= rules.liquidity_required
            and sum(1 for m in volatility if volatile(m, rules)) >= rules.volatility_required
        ):
            state = "eligible"
        else:
            state = "excluded"
        out.append((as_of, state))
    return out


def rules_grid(values: Mapping[str, Sequence[Any]]) -> list[Rules]:
    """Every combination of the given values; fields not given keep the live value.

    Combinations that cannot hold (required larger than its window) are skipped.
    """
    names = {f.name for f in fields(Rules)}
    unknown = set(values) - names
    if unknown:
        raise ValueError(f"unknown rule fields: {sorted(unknown)}")
    keys = [name for name in (f.name for f in fields(Rules)) if name in values]
    combos = 1
    for key in keys:
        combos *= max(1, len(values[key]))
    if combos > MAX_RULE_SETS:
        raise ValueError(f"{combos} rule sets asked; at most {MAX_RULE_SETS} per run")
    grid: list[Rules] = []
    seen: set[Rules] = set()
    for combo in itertools.product(*(values[key] for key in keys)):
        try:
            rules = Rules(**dict(zip(keys, combo, strict=True)))
        except ValueError:
            continue
        if rules not in seen:
            seen.add(rules)
            grid.append(rules)
    live = Rules()
    if live not in seen:
        grid.insert(0, live)
    return grid


#: Horizons (minutes after the first eligible minute) for the outcome measures.
OUTCOME_HORIZONS = (15, 30, 60)
#: First touch of these, measured from the entry close: the default target and stop of the
#: stage 5 price rules (ADR 0057: +20% when no selling pressure is known, stop 8% below).
TARGET_RATIO = Decimal("0.20")
STOP_RATIO = Decimal("0.08")


def _pct(value: Decimal, base: Decimal) -> float:
    return float(round((value - base) / base * 100, 2))


def outcome(minutes: Sequence[Minute], as_of: datetime) -> dict[str, Any] | None:
    """What happened after `as_of` (the end of the first eligible minute). For evaluation
    only: these values use later minutes and never feed a judgment.

    The entry price is the close of the minute that ended at `as_of`. Returns are in
    percent. `first_touch` is which of +20% (target) or -8% (stop) the later highs and lows
    reached first, by the end of the session; a minute reaching both counts as `stop`
    (the order inside a minute is unknown, so the worse case is taken).
    """
    entry_minute = next((m for m in minutes if m.end_utc == as_of), None)
    if entry_minute is None or entry_minute.close is None or entry_minute.close <= 0:
        return None
    entry = entry_minute.close
    later = [m for m in minutes if m.end_utc > as_of and m.kind == "bar"]
    result: dict[str, Any] = {"entry_close": _text(entry)}
    for horizon in OUTCOME_HORIZONS:
        limit = as_of + timedelta(minutes=horizon)
        window = [m for m in later if m.end_utc <= limit]
        closes = [m.close for m in window if m.close is not None]
        highs = [m.high for m in window if m.high is not None]
        lows = [m.low for m in window if m.low is not None]
        result[f"return_{horizon}m"] = None if not closes else _pct(closes[-1], entry)
        result[f"max_up_{horizon}m"] = None if not highs else _pct(max(highs), entry)
        result[f"max_down_{horizon}m"] = None if not lows else _pct(min(lows), entry)
    target, stop = entry * (1 + TARGET_RATIO), entry * (1 - STOP_RATIO)
    touch = "neither"
    for m in later:
        hit_stop = m.low is not None and m.low <= stop
        hit_target = m.high is not None and m.high >= target
        if hit_stop:
            touch = "stop"
            break
        if hit_target:
            touch = "target"
            break
    result["first_touch"] = touch
    return result


def _median(values: Iterable[float | None]) -> float | None:
    present = [v for v in values if v is not None]
    return None if not present else round(statistics.median(present), 2)


def outcome_summary(outcomes: Sequence[Mapping[str, Any] | None]) -> dict[str, Any]:
    """Medians and first-touch counts over the given symbols' outcomes."""
    present = [o for o in outcomes if o is not None]
    summary: dict[str, Any] = {"symbols": len(present)}
    for horizon in OUTCOME_HORIZONS:
        for key in (f"return_{horizon}m", f"max_up_{horizon}m", f"max_down_{horizon}m"):
            summary[f"median_{key}"] = _median(o[key] for o in present)
    for touch in ("target", "stop", "neither"):
        summary[f"first_touch_{touch}"] = sum(1 for o in present if o["first_touch"] == touch)
    return summary


@dataclass(frozen=True)
class SymbolRun:
    """One candidate under one set of rules, counted from when it was first seen."""

    eligible_minutes: int
    counted_minutes: int
    first_eligible_utc: str | None
    entries: int
    unknown_minutes: int
    #: After the first eligible minute (evaluation only, uses later minutes).
    outcome: dict[str, Any] | None = None

    @property
    def ever_eligible(self) -> bool:
        return self.eligible_minutes > 0


def run_symbol(
    minutes: Sequence[Minute],
    rules: Rules,
    first_seen: datetime,
    halts: Sequence[HaltSpan] = (),
) -> SymbolRun:
    """Minutes eligible under `rules` among those ending at or after `first_seen`."""
    eligible = counted = entries = unknown = 0
    first: str | None = None
    previous: str | None = None
    for as_of, state in states(minutes, rules, halts):
        if as_of < first_seen:
            previous = state
            continue
        counted += 1
        if state == "eligible":
            eligible += 1
            if first is None:
                first = _utc(as_of)
            if previous != "eligible":
                entries += 1
        elif state == "unknown":
            unknown += 1
        previous = state
    after = None if first is None else outcome(minutes, _parse(first))
    return SymbolRun(eligible, counted, first, entries, unknown, after)


@dataclass(frozen=True)
class Candidate:
    symbol: str
    first_seen_utc: datetime
    minutes: tuple[Minute, ...]
    halts: tuple[HaltSpan, ...] = ()
    #: Why the candidate has no minutes (no listing, a bars error), else None.
    skipped: str | None = None


def summarize(candidates: Sequence[Candidate], grid: Sequence[Rules]) -> list[dict[str, Any]]:
    """Per rule set: how many candidates were ever eligible and for how long."""
    usable = [c for c in candidates if c.skipped is None]
    rows: list[dict[str, Any]] = []
    for rules in grid:
        runs = {c.symbol: run_symbol(c.minutes, rules, c.first_seen_utc, c.halts) for c in usable}
        delays = [
            (_parse(run.first_eligible_utc) - c.first_seen_utc).total_seconds() / 60
            for c in usable
            if (run := runs[c.symbol]).first_eligible_utc is not None
        ]
        rows.append(
            {
                "rules": rules.document(),
                "candidates": len(usable),
                "ever_eligible": sum(1 for run in runs.values() if run.ever_eligible),
                "eligible_minutes": sum(run.eligible_minutes for run in runs.values()),
                "counted_minutes": sum(run.counted_minutes for run in runs.values()),
                "unknown_minutes": sum(run.unknown_minutes for run in runs.values()),
                "median_minutes_to_first_eligible": None
                if not delays
                else round(statistics.median(delays), 1),
                # After each symbol's first eligible minute: evaluation only, later minutes.
                "outcomes": outcome_summary([run.outcome for run in runs.values()]),
                "symbols": {symbol: asdict(run) for symbol, run in sorted(runs.items())},
            }
        )
    return rows


# --- reading a past session -------------------------------------------------------------

#: `(instrument_id, start, end) -> (bars, missing_intervals)`.
FetchBars = Callable[[str, datetime, datetime], tuple[list[dict[str, Any]], list[dict[str, Any]]]]
#: `symbol -> instrument_id or None`.
FindInstrument = Callable[[str], str | None]
GetHalts = Callable[[str, Any, datetime], HaltRead]


def _only_bars(
    fetch_bars: FetchBars, instrument: str, start: datetime, end: datetime
) -> list[dict[str, Any]]:
    return fetch_bars(instrument, start, end)[0]


def load_candidates(
    data_dir: Path,
    session_date: date,
    fetch_bars: FetchBars,
    find_instrument: FindInstrument,
    get_halts: GetHalts | None = None,
    symbols: Iterable[str] | None = None,
) -> tuple[Any, list[Candidate], dict[str, Any]]:
    """The session window, its recorded candidates with their minutes, and the record read."""
    from services.market_data.calendar import UsEquityCalendar
    from services.screening.candidates import read_condition
    from services.screening.halts import recorded_halts_in

    window = UsEquityCalendar("XNAS").window_for_date(session_date)
    if window is None:
        raise ValueError(f"{session_date} has no US session")
    end = window.post_close_utc
    watched, choice = read_condition(data_dir, window, end, CONDITION_NAME, now=end)
    read_halts = get_halts or recorded_halts_in(data_dir)
    wanted = None if symbols is None else {s.strip().upper() for s in symbols}
    out: list[Candidate] = []
    for item in watched.symbols:
        if wanted is not None and item.symbol not in wanted:
            continue
        first_seen = _parse(item.first_seen_utc)
        instrument = find_instrument(item.symbol)
        if instrument is None:
            out.append(Candidate(item.symbol, first_seen, (), skipped="no_listing"))
            continue
        try:
            bars, missing = fetch_bars(instrument, window.pre_open_utc, end)
        except Exception as exc:  # noqa: BLE001 - one symbol's failure is reported, not fatal
            out.append(Candidate(item.symbol, first_seen, (), skipped=f"bars: {str(exc)[:160]}"))
            continue
        try:
            halt_read = settled_halts(
                read_halts(item.symbol, window, end),
                bars,
                window,
                partial(_only_bars, fetch_bars, instrument),
            )
        except Exception as exc:  # noqa: BLE001 - one symbol's failure is reported, not fatal
            out.append(Candidate(item.symbol, first_seen, (), skipped=f"halts: {str(exc)[:160]}"))
            continue
        minutes = tuple(
            m for m in minutes_from_bars(bars, missing, halt_read.spans, end) if m.end_utc <= end
        )
        out.append(Candidate(item.symbol, first_seen, minutes, tuple(halt_read.spans)))
    record = {
        "recorded": watched.recorded,
        "watches": watched.coverage.watches,
        "gaps": [
            {"from_utc": gap.from_utc, "to_utc": gap.to_utc, "reason": gap.reason}
            for gap in watched.coverage.gaps
        ],
        "source": choice.document(end),
    }
    return window, out, record


def api_fetchers(base_url: str) -> tuple[FetchBars, FindInstrument]:
    """Bars and symbol lookup through a running SIW API (no credentials handled here)."""

    def get(path: str, **query: Any) -> dict[str, Any]:
        url = base_url.rstrip("/") + path + "?" + urllib.parse.urlencode(query)
        with urllib.request.urlopen(url, timeout=120) as response:  # noqa: S310 - local API
            loaded: dict[str, Any] = json.load(response)
            return loaded

    def find(symbol: str) -> str | None:
        found = get("/v1/market/symbols", q=symbol, limit=5)
        for row in found.get("results", []):
            instrument = row["listing"]["instrument"]
            if instrument["symbol"] == symbol:
                return str(instrument["instrument_id"])
        return None

    def fetch(instrument: str, start: datetime, end: datetime):  # type: ignore[no-untyped-def]
        body = get(
            "/v1/market/bars", instrument_id=instrument, start_utc=_utc(start), end_utc=_utc(end)
        )
        if "error" in body:
            raise RuntimeError(body["error"].get("message", "bars request failed"))
        coverage = body.get("coverage", {})
        return list(body.get("bars", [])), list(coverage.get("missing_intervals", []))

    return fetch, find


def simulate(
    data_dir: Path,
    session_date: date,
    grid: Sequence[Rules],
    fetch_bars: FetchBars,
    find_instrument: FindInstrument,
    get_halts: GetHalts | None = None,
    symbols: Iterable[str] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    window, candidates, record = load_candidates(
        data_dir, session_date, fetch_bars, find_instrument, get_halts, symbols
    )
    created = now or datetime.now(timezone.utc)
    halts_known = any(c.halts for c in candidates)
    return {
        "kind": "screening_flow_simulation",
        "schema_version": "0.1",
        "version": SIMULATOR_VERSION,
        "live_rules_version": flow_watch.RULES_VERSION,
        "session_date": window.session_date.isoformat(),
        "created_at_utc": _utc(created),
        "replay": True,
        "record": record,
        "counted_from": "each candidate's first-seen time (earlier minutes only fill windows)",
        "stage2_applied": False,
        "halts_in_record": halts_known,
        "skipped": {c.symbol: c.skipped for c in candidates if c.skipped},
        "warnings": [
            "세션 뒤에 받은 봉으로 다시 만든 값이다. 그때 실시간 감시가 본 봉과 다를 수 있다.",
            "2단계(재료) 판정은 적용하지 않았다. 기록된 후보를 모두 되돌렸다.",
        ],
        "results": summarize(candidates, grid),
    }


def _values(text: str | None, kind: Callable[[str], Any]) -> list[Any] | None:
    if text is None:
        return None
    return [kind(part.strip()) for part in text.split(",") if part.strip()]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m services.screening.flow_simulator",
        description="Replay the stage 3 flow watch over a past session with other numbers.",
    )
    parser.add_argument("--session-date", required=True, type=date.fromisoformat)
    parser.add_argument("--data-dir", required=True, type=Path)
    parser.add_argument("--api", default="http://127.0.0.1:8765", help="SIW API for bars")
    parser.add_argument("--symbols", help="comma-separated subset of the candidates")
    parser.add_argument("--min-dollars", help="e.g. 2500,5000,10000")
    parser.add_argument("--min-shares", help="e.g. 500,1000")
    parser.add_argument("--liquidity", help="required/window pairs, e.g. 4/5,3/5")
    parser.add_argument("--volatility", help="required/window pairs, e.g. 3/20,2/20")
    parser.add_argument("--min-move-percent", help="e.g. 0.5,1,2")
    parser.add_argument("--min-move-ticks", help="e.g. 1,2")
    parser.add_argument("--details", action="store_true", help="keep the per-symbol rows")
    args = parser.parse_args(argv)

    values: dict[str, list[Any]] = {}
    for name, text, kind in (
        ("min_dollars", args.min_dollars, Decimal),
        ("min_shares", args.min_shares, Decimal),
        ("min_move_ticks", args.min_move_ticks, int),
    ):
        parsed = _values(text, kind)
        if parsed:
            values[name] = parsed
    percents = _values(args.min_move_percent, Decimal)
    if percents:
        values["min_move_ratio"] = [p / 100 for p in percents]
    pairs: dict[str, list[tuple[int, int]]] = {}
    for name, text in (("liquidity", args.liquidity), ("volatility", args.volatility)):
        parsed_pairs = _values(text, lambda s: tuple(int(x) for x in s.split("/")))
        if parsed_pairs:
            pairs[name] = parsed_pairs
    grid: list[Rules] = []
    base = rules_grid(values)
    for rules in base:
        for liq in pairs.get("liquidity", [(rules.liquidity_required, rules.liquidity_window)]):
            for vol in pairs.get(
                "volatility", [(rules.volatility_required, rules.volatility_window)]
            ):
                try:
                    candidate = Rules(
                        **{
                            **{f.name: getattr(rules, f.name) for f in fields(Rules)},
                            "liquidity_required": liq[0],
                            "liquidity_window": liq[1],
                            "volatility_required": vol[0],
                            "volatility_window": vol[1],
                        }
                    )
                except ValueError:
                    continue
                if candidate not in grid:
                    grid.append(candidate)
    if len(grid) > MAX_RULE_SETS:
        parser.error(f"{len(grid)} rule sets asked; at most {MAX_RULE_SETS} per run")
    if Rules() not in grid:
        grid.insert(0, Rules())
    fetch, find = api_fetchers(args.api)
    document = simulate(
        args.data_dir,
        args.session_date,
        grid,
        fetch,
        find,
        symbols=_values(args.symbols, str),
    )
    if not args.details:
        for row in document["results"]:
            row.pop("symbols", None)
    json.dump(document, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
