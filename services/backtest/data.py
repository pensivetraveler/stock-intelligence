"""Loads and pins the bars a backtest runs on, through the same bar service as the charts.

Daily and weekly runs read the whole date range in one query. Intraday runs read each
regular session separately (at most MAX_INTRADAY_SESSIONS), because aggregated bars are
built per session. In bar-count mode a run takes the first `bar_count` bars (at most
MAX_BAR_COUNT) from the start date, reading sessions forward until it has them; the end
date then only bounds the search, so any past window works. Every input is pinned:
source, feed, adjustment, revisions, coverage, missing intervals, non-final bars and a
SHA-256 of the bars exactly as the engine got them.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from services.market_data.aggregation import timeframe_minutes
from services.market_data.calendar import CalendarError
from services.market_data.daily import aggregate_weekly
from services.market_data.instruments import calendar_for
from services.market_data.provider import BarsQuery, BarsResult, InvalidBarsQueryError

MAX_INTRADAY_SESSIONS = 60
MAX_BAR_COUNT = 5_000  # also the Python indicator limit (ADR 0023)
MAX_COUNT_SESSIONS = 3_000  # bar-count mode: never more sessions than this (about 12 years)


def count_session_limit(timeframe: str, bar_count: int) -> int:
    """Sessions a bar-count run may read: enough for `bar_count` bars of this timeframe
    in regular sessions (390 minutes; early closes and gaps get 25% room), capped."""
    minutes = timeframe_minutes(timeframe) or (1 if timeframe == "1m" else 390)
    per_session = math.ceil(390 / minutes)
    return min(MAX_COUNT_SESSIONS, math.ceil(bar_count / per_session * 1.25) + 10)


MAX_DAILY_DAYS = 366 * 30
#: Larger bars a rule operand warms up on at most, like the chart's MAX_WARMUP_BARS.
MAX_HIGHER_WARMUP = 1_000
#: Sessions of larger intraday bars at most (run plus warm-up), like the chart's 120.
MAX_HIGHER_SESSIONS = 120
MISSING_LIST_LIMIT = 50
ASOF = re.compile(r"asof-(\d{4}-\d{2}-\d{2})")

GetBars = Callable[[BarsQuery], BarsResult]
#: Adjusted daily bars: (a "1d" query, "split_adjusted" | "fully_adjusted").
GetAdjusted = Callable[[BarsQuery, str], BarsResult]
ADJUSTMENTS = ("raw", "split_adjusted", "fully_adjusted")


@dataclass(frozen=True)
class EngineBar:
    time: int  # interval start, epoch seconds
    end: int
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    final: bool
    # When the bar became available (epoch seconds); None: at its end. Read only for
    # larger-timeframe rule operands (B3), which wait for a bar's publication.
    available: int | None = None

    @property
    def published(self) -> int:
        """`max(interval end, available_at)`, the moment a later bar may see this one."""
        return self.end if self.available is None else max(self.end, self.available)


@dataclass
class HigherInput:
    """One larger timeframe's bars for rule operands (B3), pinned like the run's own."""

    timeframe: str
    bars: list[EngineBar]
    pin: dict[str, Any]


@dataclass
class InstrumentInput:
    instrument_id: str
    time_zone: str
    bars: list[EngineBar]
    pin: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    # The same warnings as codes, so a screen can word them in its own language.
    warning_details: list[dict[str, Any]] = field(default_factory=list)
    # Larger-timeframe bars by timeframe, loaded when rule operands ask for them (B3).
    higher: dict[str, HigherInput] = field(default_factory=dict)
    # Data indicator values (`data_indicators`) by indicator, then exchange-local session
    # date (YYYY-MM-DD), then output; loaded when rule operands ask for them.
    data_levels: dict[str, dict[str, dict[str, float]]] = field(default_factory=dict)


def _epoch(text: str) -> int:
    return int(datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp())


def _utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sessions(instrument_id: str, start: date, end: date) -> list[Any]:
    calendar = calendar_for(instrument_id)
    windows = []
    day = start
    try:
        while day <= end:
            window = calendar.window_for_date(day)
            if window is not None:
                windows.append(window)
            day += timedelta(days=1)
    except CalendarError as exc:
        raise InvalidBarsQueryError(str(exc)) from exc
    return windows


def _bars(count: int, noun: str) -> str:
    """'1 bar is', '3 bars are'."""
    return f"{count} {noun} is" if count == 1 else f"{count} {noun}s are"


def suspected_splits(bars: list[EngineBar]) -> list[str]:
    """UTC dates where the open sits near a whole split ratio of the previous close.

    Only a hint for unadjusted prices: the bars are never changed. A gap that happens to
    look like a split is reported too.
    """
    found: list[str] = []
    for before, bar in zip(bars, bars[1:], strict=False):
        if before.close <= 0 or bar.open <= 0:
            continue
        ratio = bar.open / before.close
        jump = ratio if ratio >= 1 else 1 / ratio
        if jump < Decimal("1.8"):
            continue
        nearest = jump.to_integral_value()
        if abs(jump - nearest) / nearest <= Decimal("0.06"):
            found.append(datetime.fromtimestamp(bar.time, timezone.utc).date().isoformat())
    return found


def load_instrument(
    get_bars: GetBars,
    instrument_id: str,
    timeframe: str,
    start: date,
    end: date,
    as_of_utc: datetime | None = None,
    adjustment: str = "raw",
    get_adjusted: GetAdjusted | None = None,
    bar_count: int | None = None,
    max_sessions: int = MAX_INTRADAY_SESSIONS,
) -> InstrumentInput:
    if adjustment not in ADJUSTMENTS:
        raise InvalidBarsQueryError("adjustment must be raw, split_adjusted or fully_adjusted")
    if adjustment != "raw" and timeframe not in ("1d", "1w"):
        raise InvalidBarsQueryError("adjusted prices are available for daily and weekly runs")
    if end < start:
        raise InvalidBarsQueryError("end_date must not be before start_date")
    if bar_count is not None and not 1 <= bar_count <= MAX_BAR_COUNT:
        raise InvalidBarsQueryError(f"bar_count must be 1 to {MAX_BAR_COUNT}")
    if (end - start).days > MAX_DAILY_DAYS:
        raise InvalidBarsQueryError("a backtest may span at most 30 years")
    calendar = calendar_for(instrument_id)
    windows = _sessions(instrument_id, start, end)
    if not windows:
        raise InvalidBarsQueryError(f"{instrument_id} has no trading session in the range")
    if timeframe in ("1d", "1w"):
        # Whole days, so both regular-session and whole-day (08:00-20:00 KST) bars fit.
        ranges = [(windows[0].pre_open_utc, windows[-1].post_close_utc)]
    elif bar_count is not None:
        ranges = [(w.regular_open_utc, w.regular_close_utc) for w in windows]
    else:
        if len(windows) > max_sessions:
            raise InvalidBarsQueryError(
                f"intraday backtests may span at most {max_sessions} sessions"
            )
        ranges = [(w.regular_open_utc, w.regular_close_utc) for w in windows]

    documents: list[dict[str, Any]] = []
    coverages: list[dict[str, Any]] = []
    for index, (range_start, range_end) in enumerate(ranges):
        if bar_count is not None and len(documents) >= bar_count:
            break
        if bar_count is not None and index >= count_session_limit(timeframe, bar_count):
            break
        query = BarsQuery(instrument_id, timeframe, range_start, range_end, as_of_utc=as_of_utc)
        if adjustment == "raw":
            result = get_bars(query)
        else:
            if get_adjusted is None:
                raise InvalidBarsQueryError("adjusted prices are not available here")
            result = get_adjusted(replace(query, timeframe="1d"), adjustment)
            if timeframe == "1w":
                result = aggregate_weekly(query, result, calendar)
        documents.extend(result.bars)
        coverages.append(result.coverage)

    documents.sort(key=lambda bar: str(bar["interval_start_utc"]))
    missing = [gap for coverage in coverages for gap in coverage["missing_intervals"]]
    expected_count = sum(int(c["expected_interval_count"]) for c in coverages)
    requested_end = ranges[len(coverages) - 1][1]
    if bar_count is not None and len(documents) > bar_count:
        # Keep the first bar_count bars; what lay after the last kept bar was not used.
        documents = documents[:bar_count]
        cut = str(documents[-1]["interval_end_utc"])
        missing = [gap for gap in missing if str(gap["start_utc"]) < cut]
        expected_count = len(documents) + len(missing)
        requested_end = datetime.fromisoformat(cut.replace("Z", "+00:00"))
    bars = [
        EngineBar(
            time=_epoch(bar["interval_start_utc"]),
            end=_epoch(bar["interval_end_utc"]),
            open=Decimal(bar["open"]),
            high=Decimal(bar["high"]),
            low=Decimal(bar["low"]),
            close=Decimal(bar["close"]),
            volume=Decimal(bar["volume"]),
            final=bool(bar["is_final"]),
            available=_epoch(bar["available_at_utc"]) if "available_at_utc" in bar else None,
        )
        for bar in documents
    ]
    non_final = sum(1 for bar in bars if not bar.final)
    adjustments = sorted({str(c["adjustment"]) for c in coverages})
    digest = hashlib.sha256(
        json.dumps(documents, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    pin = {
        "instrument_id": instrument_id,
        "timeframe": timeframe,
        "calendar_id": calendar.calendar_id,
        "calendar_version": calendar.calendar_version,
        "requested_start_utc": _utc(ranges[0][0]),
        "requested_end_utc": _utc(requested_end),
        "as_of_utc": None if as_of_utc is None else _utc(as_of_utc),
        "source_ids": sorted({str(c["source_id"]) for c in coverages}),
        "feed_scopes": sorted({str(c["source_feed_scope"]) for c in coverages}),
        "adjustments": adjustments,
        "dataset_revisions": sorted({str(c["dataset_revision"]) for c in coverages}),
        "bar_count": len(bars),
        "expected_interval_count": expected_count,
        "missing_interval_count": len(missing),
        "missing_intervals": missing[:MISSING_LIST_LIMIT],
        "non_final_bar_count": non_final,
        "bars_sha256": digest,
        "adjustment_requested": adjustment,
    }
    if bar_count is not None:
        pin["bar_count_requested"] = bar_count
    warnings: list[str] = []
    details: list[dict[str, Any]] = []

    def warn(
        code: str, text: str, count: int | None = None, dates: list[str] | None = None
    ) -> None:
        warnings.append(f"{instrument_id}: {text}")
        details.append(
            {
                "code": code,
                "instrument_id": instrument_id,
                "count": count,
                "dates": dates or [],
            }
        )

    if missing:
        warn(
            "missing_intervals",
            f"{_bars(len(missing), 'expected interval')} have no bar",
            len(missing),
        )
    if non_final:
        warn(
            "non_final_bars", f"{_bars(non_final, 'bar')} not final and give no signals", non_final
        )
    splits = suspected_splits(bars) if "raw" in adjustments else []
    pin["suspected_split_dates"] = splits
    if "raw" in adjustments:
        warn(
            "raw_prices",
            "prices are not adjusted; a split or dividend in the range shows up as a price jump",
        )
    if splits:
        warn(
            "suspected_splits",
            f"the price jumps by about a whole split ratio on {', '.join(splits[:5])}; "
            "results around those dates are likely wrong",
            dates=splits[:5],
        )
    if adjustment != "raw":
        fetched = sorted(
            {
                m.group(1)
                for c in coverages
                if (m := ASOF.search(str(c["dataset_revision"]))) is not None
            }
        )
        warn(
            "adjusted_prices",
            f"prices are adjusted with the corporate actions known on {', '.join(fetched)}; "
            "price levels before an action differ from what actually traded",
            dates=fetched,
        )
    if not bars:
        warn("no_bars", "no bars in the range")
    elif bar_count is not None and len(bars) < bar_count:
        warn(
            "fewer_bars",
            f"only {len(bars)} of the {bar_count} requested bars exist between the start "
            "date and the end of the search",
            len(bars),
        )
    return InstrumentInput(instrument_id, str(calendar.zone), bars, pin, warnings, details)


def _local_date(epoch: int, zone: Any) -> date:
    return datetime.fromtimestamp(epoch, zone).date()


def load_higher(
    get_bars: GetBars,
    item: InstrumentInput,
    timeframe: str,
    lookback: int,
    as_of_utc: datetime | None = None,
    adjustment: str = "raw",
    get_adjusted: GetAdjusted | None = None,
) -> HigherInput:
    """Larger-timeframe bars for rule operands over `item`'s run (B3, ADR 0027/0034).

    The range is the run's first to last bar plus warm-up for `lookback` (three times it
    plus five larger bars, at most MAX_HIGHER_WARMUP), as the chart fetches them. Weeks
    are read whole, Monday to Sunday, so a week cut by the range is never taken as a
    final week. Larger intraday buckets are read per session, at most
    MAX_HIGHER_SESSIONS sessions with the warm-up shortened to fit. Which bars a run
    bar may see is decided later, by publication time (`visible_index`).
    """
    calendar = calendar_for(item.instrument_id)
    zone = calendar.zone
    pin: dict[str, Any] = {"timeframe": timeframe, "warmup_bars": 0}
    if not item.bars:
        return HigherInput(timeframe, [], {**pin, "bar_count": 0})
    warm = min(MAX_HIGHER_WARMUP, lookback * 3 + 5)
    first = _local_date(item.bars[0].time, zone)
    # A bar's end is the next one's start: one second earlier stays on its own day.
    last = _local_date(item.bars[-1].end - 1, zone)
    if timeframe in ("1d", "1w"):
        days = math.ceil(warm * (7 if timeframe == "1w" else 1.6))
        start = first - timedelta(days=days)
        if timeframe == "1w":
            start -= timedelta(days=start.weekday())  # that week's Monday
            last += timedelta(days=6 - last.weekday())  # that week's Sunday
        loaded = load_instrument(
            get_bars,
            item.instrument_id,
            timeframe,
            start,
            last,
            as_of_utc,
            adjustment,
            get_adjusted,
        )
    else:
        run_sessions = len(_sessions(item.instrument_id, first, last))
        if run_sessions > MAX_HIGHER_SESSIONS:
            raise InvalidBarsQueryError(
                f"a {timeframe} rule operand needs a run of at most {MAX_HIGHER_SESSIONS} sessions"
            )
        minutes = timeframe_minutes(timeframe) or 60
        wanted = math.ceil(warm / math.ceil(390 / minutes)) + 1
        wanted = min(wanted, MAX_HIGHER_SESSIONS - run_sessions)
        start = first
        found = 0
        day = first - timedelta(days=1)
        # Calendar days back: sessions are at most about five of every seven days.
        for _ in range(wanted * 2 + 14):
            if found >= wanted:
                break
            try:
                window = calendar.window_for_date(day)
            except CalendarError:
                break  # before the calendar's range: warm up on what there is
            if window is not None:
                found += 1
                start = day
            day -= timedelta(days=1)
        loaded = load_instrument(
            get_bars,
            item.instrument_id,
            timeframe,
            start,
            last,
            as_of_utc,
            "raw",
            None,
            max_sessions=MAX_HIGHER_SESSIONS,
        )
    source = loaded.pin
    run_start = item.bars[0].time
    pin.update(
        {
            "requested_start_utc": source["requested_start_utc"],
            "requested_end_utc": source["requested_end_utc"],
            "source_ids": source["source_ids"],
            "feed_scopes": source["feed_scopes"],
            "adjustments": source["adjustments"],
            "dataset_revisions": source["dataset_revisions"],
            "bar_count": source["bar_count"],
            "missing_interval_count": source["missing_interval_count"],
            "non_final_bar_count": source["non_final_bar_count"],
            "bars_sha256": source["bars_sha256"],
            "warmup_bars": sum(1 for bar in loaded.bars if bar.final and bar.end <= run_start),
        }
    )
    return HigherInput(timeframe, loaded.bars, pin)
