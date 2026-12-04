"""How long a surge holds after a condition entry (일봉 시세 유지 구간, 2026-12-04 사용자 정의).

The definition the user gave (ADR 0057 "급등 뒤 시세 유지 구간"):

- **D0 (surge day):** a US session in which the realtime condition `SIW_당일급등주`
  (ADR 0051) added the symbol during regular hours, 09:30-16:00 New York. Entries before the
  open or after the close do not make a D0.
- **Hold line L (시세 유지선):** the lower of the session-before-D0 low and the D0 low (daily bars).
- **Hold window:** the sessions after D0 whose regular-session close is not below L. The
  first session closing below L ends the window; there is no longest length.
- **Re-entries:** an entry on a session inside a holding window continues it (D0 and L stay).
  An entry after the window ended starts a new D0. An entry on the very session that closed
  below L came while the window still held (an entry is intraday, the close comes after):
  it continues that window, which then ends; no new D0 (2026-12-04 사용자 결정 "연장 후
  종료, 새 D0 없음"). The next D0 is a later session's entry.
- Sessions are counted from D0 on the exchange calendar: D+1, D+2, ...

Only records and daily bars are read; nothing is stored. Daily bars are regular-session
bars (`session: "regular"`, ADR 0041) and only final ones are judged.

How a regular-hours entry is known from the record:

- an `enter` event received in [regular open, regular close);
- a symbol in a watch's opening list that the watch before did not hold, when the earliest
  time it could have entered (as in `candidates.read_watched`) is already at or after the
  regular open. When that earliest time is before the open and the list came after it, the
  entry may have been pre-market or regular: it is reported as `ambiguous` and is not a D0.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal

from services.backtest.data_indicators import SURGE_HOLD_RATIOS
from services.market_data.calendar import NEW_YORK, SEOUL, SessionWindow, UsEquityCalendar
from services.market_data.provider import BarsQuery, BarsResult
from services.screening.candidates import GAP_SECONDS
from services.screening.record_copies import (
    WATCH_RENEW_SECONDS,
    choose_condition_record,
)

DEFINITION_VERSION = "surge-hold-1"
DEFINITION_RULE = "user-2026-12-04"
#: Sessions a request may cover at most (entry dates).
MAX_SESSIONS = 130
GetBars = Callable[[BarsQuery], BarsResult]
EntryHow = Literal["enter_event", "list_regular"]


def _parse(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def _utc(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _kst(moment: datetime) -> str:
    return moment.astimezone(SEOUL).strftime("%Y-%m-%d %H:%M")


@dataclass(frozen=True)
class RegularEntry:
    """A symbol the condition added in one session's regular hours."""

    symbol: str
    session_date: date
    # The event time, or for a list entry the time the list was received.
    seen_at_utc: datetime
    how: EntryHow
    # For a list entry: the earliest time it could have entered.
    entered_after_utc: datetime | None = None


@dataclass(frozen=True)
class AmbiguousEntry:
    """A list entry that may have entered before the open: not a D0."""

    symbol: str
    session_date: date
    seen_at_utc: datetime
    entered_after_utc: datetime


@dataclass
class SessionRecord:
    """What the record holds for one session's regular hours."""

    session_date: date
    entries: list[RegularEntry] = field(default_factory=list)
    ambiguous: list[AmbiguousEntry] = field(default_factory=list)
    # Stretches of the regular session no watch covered (an entry there may be missing).
    gaps: list[tuple[datetime, datetime, str]] = field(default_factory=list)
    record: str | None = None  # "local:this_mac", "pulled:mini-pc" or None


def _watches(
    path: Path, condition_name: str, low: datetime, high: datetime
) -> list[tuple[sqlite3.Row, list[sqlite3.Row]]]:
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    try:
        watches = db.execute(
            "SELECT watch_id, started_at_utc, ended_at_utc, end_reason FROM watches "
            "WHERE condition_name = ? AND started_at_utc < ? "
            "AND (ended_at_utc IS NULL OR ended_at_utc >= ?) ORDER BY watch_id",
            (condition_name, _utc(high), _utc(low - timedelta(seconds=WATCH_RENEW_SECONDS))),
        ).fetchall()
        return [
            (
                watch,
                db.execute(
                    "SELECT received_at_utc, kind, symbol FROM watch_events "
                    "WHERE watch_id = ? AND received_at_utc < ? ORDER BY event_id",
                    (watch["watch_id"], _utc(high)),
                ).fetchall(),
            )
            for watch in watches
        ]
    except sqlite3.DatabaseError:
        return []
    finally:
        db.close()


def session_record(
    data_dir: Path, window: SessionWindow, condition_name: str, now: datetime
) -> SessionRecord:
    """The regular-hours entries of one session, from the one record file that holds it."""
    found = SessionRecord(window.session_date)
    open_, close = window.regular_open_utc, window.regular_close_utc
    choice = choose_condition_record(data_dir, window.pre_open_utc, close, condition_name)
    if choice.file is None:
        found.gaps.append((open_, min(close, now), "no_record"))
        return found
    found.record = f"{choice.file.origin}:{choice.file.device}"
    high = choice.cut(min(close, now))
    low = window.pre_open_utc
    members: set[str] | None = None  # the previous watch's list at its end
    covered_until = low
    previous: tuple[datetime, str | None] | None = None  # (started, end_reason)
    for watch, rows in _watches(choice.file.path, condition_name, low, high):
        started = _parse(str(watch["started_at_utc"]))
        ended_text = watch["ended_at_utc"]
        if ended_text is None:
            last = max([started, *(_parse(str(row["received_at_utc"])) for row in rows)])
            ended = max(last, started + timedelta(seconds=WATCH_RENEW_SECONDS))
            ended = min(ended, high)
            end_reason: str | None = None if ended >= high else "unclosed"
        else:
            ended, end_reason = min(_parse(str(ended_text)), high), watch["end_reason"]
        if ended < low:
            continue
        after_gap = (started - covered_until).total_seconds() > GAP_SECONDS
        broken = previous is not None and previous[1] != "renewed"
        if after_gap and started > open_ and covered_until < close:
            found.gaps.append((max(covered_until, open_), min(started, close), "between_watches"))
        if previous is None or members is None:
            entered_after, known = low, None
        elif after_gap or broken:
            entered_after, known = covered_until, None
        else:
            entered_after, known = max(previous[0], low), members
        current: set[str] = set()
        for row in rows:
            moment = _parse(str(row["received_at_utc"]))
            symbol = str(row["symbol"])
            if row["kind"] == "leave":
                current.discard(symbol)
                continue
            if row["kind"] == "enter":
                current.add(symbol)
                if open_ <= moment < close:
                    found.entries.append(
                        RegularEntry(symbol, window.session_date, moment, "enter_event")
                    )
                continue
            # A watch's opening list.
            current.add(symbol)
            if known is not None and symbol in known:
                continue  # held over from the watch before: not an entry
            if moment < open_ or moment >= close:
                continue
            if entered_after >= open_:
                found.entries.append(
                    RegularEntry(symbol, window.session_date, moment, "list_regular", entered_after)
                )
            else:
                found.ambiguous.append(
                    AmbiguousEntry(symbol, window.session_date, moment, entered_after)
                )
        members = current
        covered_until = max(covered_until, ended)
        previous = (started, end_reason)
    if (min(close, high) - max(covered_until, open_)).total_seconds() > GAP_SECONDS:
        reason = "not_pulled" if high < min(close, now) else "not_recording"
        found.gaps.append((max(covered_until, open_), min(close, now), reason))
    elif high < min(close, now):
        found.gaps.append((high, min(close, now), "not_pulled"))
    return found


# -- hold windows ----------------------------------------------------------------------


@dataclass(frozen=True)
class DailyBar:
    session_date: date
    low: Decimal
    close: Decimal
    high: Decimal | None = None


@dataclass
class HoldDay:
    session_date: date
    offset: int  # D+offset
    close: Decimal | None  # None: no final daily bar for the session
    held: bool | None  # None when the close is unknown


@dataclass
class HoldWindow:
    symbol: str
    d0: date
    previous_session: date
    hold_line: Decimal | None
    low_previous: Decimal | None
    low_d0: Decimal | None
    status: Literal["holding", "ended", "no_bars"]
    end_date: date | None = None  # the session that closed below L
    held_days: int = 0  # sessions after D0 that closed at or above L
    last_judged: date | None = None
    reentries: list[date] = field(default_factory=list)
    days: list[HoldDay] = field(default_factory=list)
    note: str | None = None


def daily_bars(result: BarsResult) -> dict[date, DailyBar]:
    """Final regular-session daily bars by session date (others are left out)."""
    found: dict[date, DailyBar] = {}
    for bar in result.bars:
        if not bar.get("is_final") or bar.get("session", "regular") != "regular":
            continue
        day = _parse(str(bar["interval_start_utc"])).astimezone(NEW_YORK).date()
        found[day] = DailyBar(
            day,
            Decimal(str(bar["low"])),
            Decimal(str(bar["close"])),
            Decimal(str(bar["high"])) if bar.get("high") is not None else None,
        )
    return found


def hold_windows(
    symbol: str,
    entry_dates: Iterable[date],
    bars: Mapping[date, DailyBar],
    sessions: list[date],
) -> list[HoldWindow]:
    """The hold windows of one symbol, in order.

    `sessions` are the exchange sessions in order, from the session before the first entry
    through the latest session that can be judged (its daily bar final or missing for good).
    """
    index = {day: position for position, day in enumerate(sessions)}
    entries = sorted({day for day in entry_dates if day in index and index[day] > 0})
    windows: list[HoldWindow] = []
    current: HoldWindow | None = None
    for day in entries:
        if current is not None and current.status == "holding":
            current.reentries.append(day)
            continue
        if current is not None and current.end_date is not None and day <= current.end_date:
            current.reentries.append(day)
            continue
        current = _window(symbol, day, bars, sessions, index)
        windows.append(current)
    return windows


def _window(
    symbol: str,
    d0: date,
    bars: Mapping[date, DailyBar],
    sessions: list[date],
    index: Mapping[date, int],
) -> HoldWindow:
    position = index[d0]
    previous = sessions[position - 1]
    before, first = bars.get(previous), bars.get(d0)
    window = HoldWindow(
        symbol,
        d0,
        previous,
        None,
        None if before is None else before.low,
        None if first is None else first.low,
        "no_bars",
    )
    if before is None or first is None:
        window.note = "no final daily bar for " + (
            "the session before D0" if before is None else "D0"
        )
        window.last_judged = d0
        return window
    reference = min(before.low, first.low)
    window.hold_line, window.status, window.last_judged = reference, "holding", d0
    for offset, day in enumerate(sessions[position + 1 :], start=1):
        bar = bars.get(day)
        if bar is None:
            window.days.append(HoldDay(day, offset, None, None))
            continue
        held = bar.close >= reference
        window.days.append(HoldDay(day, offset, bar.close, held))
        window.last_judged = day
        if not held:
            window.status, window.end_date = "ended", day
            break
        window.held_days += 1
    return window


# -- hold line and Fibonacci retracement per session -----------------------------------

#: Retracement ratios from the window high (0) to the hold line (1), 2026-12-04 사용자 결정
#: "일반 피보나치".
FIB_RATIOS = ("0", "0.236", "0.382", "0.5", "0.618", "0.786", "1")


@dataclass(frozen=True)
class WindowLevel:
    """One session's levels inside a window, known at that session's close."""

    session_date: date
    hold_line: Decimal
    high: Decimal  # the highest high from D0 through this session
    fib: tuple[tuple[str, Decimal], ...]  # (ratio, price): high - ratio * (high - hold_line)
    # 숏 커버링 창 (2026-12-04 사용자 결정): the latest session whose high set a new window
    # high (D0 first), and which trading day of the window this session is (that day = 1).
    cover_start: date | None = None
    cover_day: int = 1


#: Trading days a short-covering window lasts from its latest new high (that day is day 1).
SHORT_COVER_DAYS = 5


def fib_prices(high: Decimal, hold_line: Decimal) -> tuple[tuple[str, Decimal], ...]:
    span = high - hold_line
    return tuple((ratio, high - Decimal(ratio) * span) for ratio in FIB_RATIOS)


def window_levels(window: HoldWindow, bars: Mapping[date, DailyBar]) -> list[WindowLevel]:
    """The hold line and the retracement of each session from D0 to the window's last day.

    The last day is the session that closed below the hold line (the line is drawn on it so
    the break shows), or the latest judged session while the window holds. The high is the
    running highest high from D0, so a session's levels use no later bar. Sessions without a
    final bar carry the levels of the session before.
    """
    if window.hold_line is None:
        return []
    first = bars.get(window.d0)
    if first is None or first.high is None:
        return []
    high = first.high
    start, count = window.d0, 1
    levels = [
        WindowLevel(
            window.d0, window.hold_line, high, fib_prices(high, window.hold_line), start, count
        )
    ]
    for day in window.days:
        bar = bars.get(day.session_date)
        count += 1  # a session without a final bar is still a trading day
        if bar is not None and bar.high is not None and bar.high > high:
            high, start, count = bar.high, day.session_date, 1
        levels.append(
            WindowLevel(
                day.session_date,
                window.hold_line,
                high,
                fib_prices(high, window.hold_line),
                start,
                count,
            )
        )
    return levels


def _add_sessions(calendar: UsEquityCalendar, day: date, count: int) -> date:
    """The session `count` sessions after `day` (a session itself)."""
    found = day
    while count > 0:
        found += timedelta(days=1)
        if calendar.window_for_date(found) is not None:
            count -= 1
    return found


def short_cover(
    window: HoldWindow, levels: list[WindowLevel], calendar: UsEquityCalendar
) -> dict[str, Any] | None:
    """The window's short-covering window as of its last level (2026-12-04 사용자 결정).

    It runs SHORT_COVER_DAYS trading days from the latest new window high (that day is day
    1), starts again on each new high, and ends with the hold window ("함께 끝남").
    `status`: `active` (holding, within the days), `expired` (the days ran out without a new
    high), `ended_with_window` (the hold window ended within the days).
    """
    if not levels or levels[-1].cover_start is None:
        return None
    last = levels[-1]
    start = last.cover_start
    assert start is not None
    planned_end = _add_sessions(calendar, start, SHORT_COVER_DAYS - 1)
    if last.cover_day > SHORT_COVER_DAYS:
        status, ends_on = "expired", planned_end
    elif window.status == "ended":
        status, ends_on = "ended_with_window", window.end_date or last.session_date
    else:
        status, ends_on = "active", planned_end
    return {
        "start": start.isoformat(),
        "day": min(last.cover_day, SHORT_COVER_DAYS) if status != "expired" else None,
        "status": status,
        "ends_on": ends_on.isoformat(),
        "new_highs": sorted(
            {level.cover_start.isoformat() for level in levels if level.cover_start}
        ),
    }


# -- the whole report ------------------------------------------------------------------


def _text(value: Decimal | None) -> str | None:
    return None if value is None else format(value.normalize(), "f")


def _sessions_between(calendar: UsEquityCalendar, first: date, last: date) -> list[date]:
    days, day = [], first
    while day <= last:
        if calendar.window_for_date(day) is not None:
            days.append(day)
        day += timedelta(days=1)
    return days


def _previous_session(calendar: UsEquityCalendar, day: date) -> date:
    probe = day - timedelta(days=1)
    for _ in range(14):
        if calendar.window_for_date(probe) is not None:
            return probe
        probe -= timedelta(days=1)
    raise ValueError(f"no session found before {day.isoformat()}")


def latest_closed_session(calendar: UsEquityCalendar, now: datetime) -> date:
    """The latest session whose regular session has closed by `now`."""
    day = now.astimezone(NEW_YORK).date()
    while True:
        window = calendar.window_for_date(day)
        if window is not None and window.regular_close_utc <= now:
            return day
        day -= timedelta(days=1)


def judge_symbol(
    symbol: str,
    dates: list[date],
    instrument_id: str,
    calendar: UsEquityCalendar,
    get_bars: GetBars,
    last_session: date,
    now: datetime,
) -> tuple[list[HoldWindow], dict[date, DailyBar]]:
    """One symbol's windows from its entry dates (sorted), judged through `last_session`."""
    start = _previous_session(calendar, dates[0])
    sessions = _sessions_between(calendar, start, max(last_session, dates[-1]))
    first_window = calendar.window_for_date(start)
    assert first_window is not None
    # Bars queries take whole seconds only (`validate_bars_query`).
    end = now.replace(microsecond=0)
    result = get_bars(BarsQuery(instrument_id, "1d", first_window.pre_open_utc, end))
    bars = {day: bar for day, bar in daily_bars(result).items() if day <= last_session}
    # An entry in today's open session has no final D0 bar yet: `no_bars` for now.
    found = hold_windows(symbol, dates, bars, sessions)
    for window in found:
        window.days = [day for day in window.days if day.session_date <= last_session]
    return found, bars


def entry_records(
    data_dir: Path,
    calendar: UsEquityCalendar,
    from_date: date,
    to_date: date,
    condition_name: str,
    now: datetime,
    max_sessions: int = MAX_SESSIONS,
) -> list[SessionRecord]:
    """The record of every session from `from_date` to `to_date` that has opened by `now`."""
    entry_sessions = _sessions_between(calendar, from_date, to_date)
    if len(entry_sessions) > max_sessions:
        raise ValueError(f"at most {max_sessions} sessions per request")
    records: list[SessionRecord] = []
    for day in entry_sessions:
        window = calendar.window_for_date(day)
        assert window is not None
        if window.regular_open_utc > now:
            continue
        records.append(session_record(data_dir, window, condition_name, now))
    return records


def surge_hold_series(
    data_dir: Path,
    calendar: UsEquityCalendar,
    symbol: str,
    instrument_id: str,
    from_date: date,
    to_date: date,
    condition_name: str,
    get_bars: GetBars,
    now: datetime,
) -> dict[str, Any]:
    """One symbol's windows with the hold line and retracement of each session, for the
    chart overlay and backtest operands (2026-12-04 사용자 결정)."""
    today = now.astimezone(NEW_YORK).date()
    to_date = min(to_date, today)
    records = entry_records(data_dir, calendar, from_date, to_date, condition_name, now)
    entries = [entry for record in records for entry in record.entries if entry.symbol == symbol]
    last_session = latest_closed_session(calendar, now)
    windows: list[dict[str, Any]] = []
    if entries:
        dates = sorted({entry.session_date for entry in entries})
        found, bars = judge_symbol(
            symbol, dates, instrument_id, calendar, get_bars, last_session, now
        )
        for window in found:
            levels = window_levels(window, bars)
            document = _window_document(
                window, entries, instrument_id, short_cover(window, levels, calendar)
            )
            document["levels"] = [
                {
                    "session_date": level.session_date.isoformat(),
                    "hold_line": _text(level.hold_line),
                    "high": _text(level.high),
                    "fib": [{"ratio": ratio, "price": _text(price)} for ratio, price in level.fib],
                    "cover_start": None
                    if level.cover_start is None
                    else level.cover_start.isoformat(),
                    "cover_day": level.cover_day if level.cover_day <= SHORT_COVER_DAYS else None,
                }
                for level in levels
            ]
            windows.append(document)
    return {
        "kind": "surge_hold_series",
        "schema_version": "0.1",
        "symbol": symbol,
        "instrument_id": instrument_id,
        "definition_version": DEFINITION_VERSION,
        "fib_ratios": list(FIB_RATIOS),
        "from_date": from_date.isoformat(),
        "to_date": to_date.isoformat(),
        "judged_through": last_session.isoformat(),
        "generated_at_utc": _utc(now),
        "record_gaps": [
            {
                "session_date": record.session_date.isoformat(),
                "from_utc": _utc(start),
                "to_utc": _utc(end),
                "reason": reason,
            }
            for record in records
            for start, end, reason in record.gaps
        ],
        "windows": windows,
    }


#: Sessions before a backtest's first date whose entries are read, so a window opened
#: before the run and still holding is not missed.
BACKTEST_LEAD_DAYS = 120
#: Sessions a backtest may read entries from (about ten years).
BACKTEST_MAX_SESSIONS = 2600
#: Where `SIW_당일급등주` regular-hours records begin (this Mac's record, ADR 0051).
RECORDS_BEGIN = date(2026, 11, 20)


def backtest_levels(
    data_dir: Path,
    calendar: UsEquityCalendar,
    symbol: str,
    instrument_id: str,
    first: date,
    last: date,
    condition_name: str,
    get_bars: GetBars,
    now: datetime,
    records_begin: date = RECORDS_BEGIN,
) -> tuple[dict[str, dict[str, float]], list[str]]:
    """시세 유지선·피보나치 values by session date and output key, for backtest operands
    (`services.backtest.data_indicators`), and notes for the run's warnings."""
    start = max(first - timedelta(days=BACKTEST_LEAD_DAYS), records_begin)
    end = min(last, now.astimezone(NEW_YORK).date())
    notes: list[str] = []
    if first < records_begin:
        notes.append(
            f"surge_hold: condition records begin {records_begin.isoformat()}; "
            "earlier sessions have no hold line"
        )
    if start > end:
        return {}, notes
    records = entry_records(
        data_dir, calendar, start, end, condition_name, now, BACKTEST_MAX_SESSIONS
    )
    gaps = sum(len(record.gaps) for record in records)
    if gaps:
        notes.append(
            f"surge_hold: {gaps} gap(s) in the condition record; entries there may be missing"
        )
    entries = [entry for record in records for entry in record.entries if entry.symbol == symbol]
    if not entries:
        return {}, notes
    dates = sorted({entry.session_date for entry in entries})
    found, bars = judge_symbol(
        symbol, dates, instrument_id, calendar, get_bars, latest_closed_session(calendar, now), now
    )
    levels: dict[str, dict[str, float]] = {}
    for window in found:
        for level in window_levels(window, bars):
            values = {SURGE_HOLD_RATIOS[ratio]: float(price) for ratio, price in level.fib}
            values["hold"] = float(level.hold_line)
            if level.cover_day <= SHORT_COVER_DAYS:
                values["cover"] = float(level.high)
            levels[level.session_date.isoformat()] = values
    return levels, notes


def surge_hold_report(
    data_dir: Path,
    calendar: UsEquityCalendar,
    from_date: date,
    to_date: date,
    condition_name: str,
    instrument_for: Callable[[str], str | None],
    get_bars: GetBars,
    now: datetime,
) -> dict[str, Any]:
    """D0s from the entries of sessions `from_date`..`to_date`, and each hold window up to
    the latest final daily bar.
    """
    today = now.astimezone(NEW_YORK).date()
    to_date = min(to_date, today)
    records = entry_records(data_dir, calendar, from_date, to_date, condition_name, now)
    by_symbol: dict[str, list[RegularEntry]] = {}
    for record in records:
        for entry in record.entries:
            by_symbol.setdefault(entry.symbol, []).append(entry)
    last_session = latest_closed_session(calendar, now)
    windows: list[dict[str, Any]] = []
    unknown_symbols: list[str] = []
    failures: list[dict[str, str]] = []
    for symbol in sorted(by_symbol):
        entries = by_symbol[symbol]
        dates = sorted({entry.session_date for entry in entries})
        instrument_id = instrument_for(symbol)
        if instrument_id is None:
            unknown_symbols.append(symbol)
            continue
        try:
            found_windows, symbol_bars = judge_symbol(
                symbol, dates, instrument_id, calendar, get_bars, last_session, now
            )
        except Exception as exc:  # a provider error leaves this symbol out, said why
            failures.append({"symbol": symbol, "error": type(exc).__name__, "message": str(exc)})
            continue
        for found in found_windows:
            cover = short_cover(found, window_levels(found, symbol_bars), calendar)
            windows.append(_window_document(found, entries, instrument_id, cover))
    windows.sort(key=lambda item: (item["d0"], item["symbol"]))
    return {
        "kind": "surge_hold_windows",
        "schema_version": "0.1",
        "definition": {
            "version": DEFINITION_VERSION,
            "rule": DEFINITION_RULE,
            "condition_name": condition_name,
            "d0": "regular-hours entry (09:30-16:00 New York)",
            "hold_line": "min(low of the session before D0, low of D0)",
            "held": "regular-session close >= hold_line",
            "calendar_id": calendar.calendar_id,
            "calendar_version": calendar.calendar_version,
        },
        "from_date": from_date.isoformat(),
        "to_date": to_date.isoformat(),
        "judged_through": last_session.isoformat(),
        "generated_at_utc": _utc(now),
        "sessions": [_record_document(record) for record in records],
        "windows": windows,
        "summary": {
            "d0_count": len(windows),
            "holding": sum(1 for item in windows if item["status"] == "holding"),
            "ended": sum(1 for item in windows if item["status"] == "ended"),
            "no_bars": sum(1 for item in windows if item["status"] == "no_bars"),
        },
        "unknown_symbols": unknown_symbols,
        "bar_failures": failures,
    }


def _record_document(record: SessionRecord) -> dict[str, Any]:
    return {
        "session_date": record.session_date.isoformat(),
        "record": record.record,
        "regular_entries": len({entry.symbol for entry in record.entries}),
        "ambiguous": [
            {
                "symbol": item.symbol,
                "seen_at_utc": _utc(item.seen_at_utc),
                "entered_after_utc": _utc(item.entered_after_utc),
            }
            for item in record.ambiguous
        ],
        "gaps": [
            {"from_utc": _utc(start), "to_utc": _utc(end), "reason": reason}
            for start, end, reason in record.gaps
        ],
    }


def _window_document(
    window: HoldWindow,
    entries: list[RegularEntry],
    instrument_id: str,
    cover: dict[str, Any] | None = None,
) -> dict[str, Any]:
    first = min(
        (entry for entry in entries if entry.session_date == window.d0),
        key=lambda entry: entry.seen_at_utc,
    )
    current_offset = len(window.days)
    return {
        "symbol": window.symbol,
        "instrument_id": instrument_id,
        "d0": window.d0.isoformat(),
        "first_entry_utc": _utc(first.seen_at_utc),
        "first_entry_kst": _kst(first.seen_at_utc),
        "first_entry_how": first.how,
        "previous_session": window.previous_session.isoformat(),
        "low_previous": _text(window.low_previous),
        "low_d0": _text(window.low_d0),
        "hold_line": _text(window.hold_line),
        "status": window.status,
        "end_date": None if window.end_date is None else window.end_date.isoformat(),
        "held_days": window.held_days,
        "current_offset": current_offset if window.status == "holding" else None,
        "reentries": [day.isoformat() for day in window.reentries],
        "days": [
            {
                "session_date": day.session_date.isoformat(),
                "offset": day.offset,
                "close": _text(day.close),
                "held": day.held,
            }
            for day in window.days
        ],
        "short_cover": cover,
        "note": window.note,
    }


# -- command line ----------------------------------------------------------------------


def _cover_text(cover: Mapping[str, Any] | None) -> str:
    """`3/5→12-08` while active, `exp 12-05` or `end 12-04`: the short-covering window."""
    if not cover:
        return "-"
    ends = str(cover["ends_on"])[5:]
    if cover["status"] == "active":
        return f"{cover['day']}/{SHORT_COVER_DAYS}→{ends}"
    return ("exp " if cover["status"] == "expired" else "end ") + ends


def format_table(document: Mapping[str, Any]) -> str:
    """One line per window, for reading in a terminal."""
    lines = [
        f"D0 {document['from_date']}..{document['to_date']}, judged through "
        f"{document['judged_through']} ({document['definition']['version']})",
        "D0          symbol   hold line    status   held  D+now  end         cover      reentries",
    ]
    for item in document["windows"]:
        lines.append(
            f"{item['d0']}  {item['symbol']:<7}  {item['hold_line'] or '-':<11}  "
            f"{item['status']:<7}  {item['held_days']:>4}  "
            f"{'' if item['current_offset'] is None else item['current_offset']:>5}  "
            f"{item['end_date'] or '':<10}  {_cover_text(item.get('short_cover')):<9}  "
            f"{','.join(item['reentries'])}"
        )
    summary = document["summary"]
    lines.append(
        f"D0 {summary['d0_count']}: holding {summary['holding']}, ended {summary['ended']}, "
        f"no bars {summary['no_bars']}; unknown symbols {len(document['unknown_symbols'])}, "
        f"bar failures {len(document['bar_failures'])}"
    )
    for record in document["sessions"]:
        if record["gaps"] or record["ambiguous"]:
            lines.append(
                f"  {record['session_date']}: gaps {len(record['gaps'])}, "
                f"ambiguous entries {len(record['ambiguous'])} (not a D0)"
            )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """`python -m services.screening.surge_hold [--from D] [--to D] [--json]`.

    Reads `GET /v1/screening/surge-hold` of the resident API (read only; no order).
    """
    import argparse
    import json
    import urllib.parse
    import urllib.request

    parser = argparse.ArgumentParser(prog="python -m services.screening.surge_hold")
    parser.add_argument("--api", default="http://127.0.0.1:8765")
    parser.add_argument("--from", dest="from_date", type=date.fromisoformat)
    parser.add_argument("--to", dest="to_date", type=date.fromisoformat)
    parser.add_argument("--json", action="store_true", help="print the whole document")
    args = parser.parse_args(argv)
    query = {
        key: value.isoformat()
        for key, value in (("from_date", args.from_date), ("to_date", args.to_date))
        if value is not None
    }
    url = f"{args.api.rstrip('/')}/v1/screening/surge-hold?{urllib.parse.urlencode(query)}"
    with urllib.request.urlopen(url, timeout=600) as response:  # noqa: S310 - local API
        document = json.loads(response.read().decode("utf-8"))
    text = json.dumps(document, ensure_ascii=False, indent=2) if args.json else None
    print(text or format_table(document))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
