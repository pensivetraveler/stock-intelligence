"""일봉 시세 유지 구간 (2026-12-04 사용자 정의): `services.screening.surge_hold`."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from packages.contracts.validator import validate_document
from services.api.main import _error_response
from services.api.screening_routes import register_screening_routes
from services.collector.condition_watch import ConditionWatchStore
from services.market_data.broker_common import instrument_listing
from services.market_data.calendar import UsEquityCalendar
from services.market_data.kiwoom_conditions import Condition, ConditionEvent, ConditionTicker
from services.market_data.provider import BarsQuery, BarsResult, validate_bars_query
from services.screening.surge_hold import (
    FIB_RATIOS,
    DailyBar,
    format_table,
    hold_windows,
    session_record,
    short_cover,
    window_levels,
)

CALENDAR = UsEquityCalendar("XNAS")
CONDITION = Condition("2", "SIW_당일급등주")
FIXTURE = Path("tests/fixtures/contracts/valid/surge-hold-windows.json")
SERIES_FIXTURE = Path("tests/fixtures/contracts/valid/surge-hold-series.json")
# Monday 2026-11-09 (EST): pre-open 09:00Z, regular 14:30Z-21:00Z.
MONDAY = date(2026, 11, 9)


def utc(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=timezone.utc)


def ticker(symbol: str) -> ConditionTicker:
    return ConditionTicker(symbol, "ND")


def event(kind: str, symbol: str) -> ConditionEvent:
    return ConditionEvent(kind, symbol, "ND", None, {})  # type: ignore[arg-type]


def record_monday(data_dir: Path) -> None:
    store = ConditionWatchStore.in_data_dir(data_dir)
    first = store.start(CONDITION, "real", utc(MONDAY, 9, 1), (ticker("PRE"),))
    store.add(first, utc(MONDAY, 13, 0), event("enter", "EARLY"))  # 08:00 ET, pre-market
    store.add(first, utc(MONDAY, 14, 0), event("leave", "EARLY"))
    store.end(first, utc(MONDAY, 14, 31), "renewed")
    # Renewal at 09:31 ET: PRE held over; NEWL entered after the previous watch started
    # (09:01Z, before the open), so its time is unknown: ambiguous.
    second = store.start(CONDITION, "real", utc(MONDAY, 14, 31), (ticker("PRE"), ticker("NEWL")))
    store.add(second, utc(MONDAY, 15, 0), event("enter", "SURGE"))  # 10:00 ET, regular
    store.end(second, utc(MONDAY, 15, 1), "renewed")
    # The next renewal starts inside regular hours: a new list name entered after 14:31Z.
    third = store.start(
        CONDITION, "real", utc(MONDAY, 15, 1), (ticker("PRE"), ticker("NEWL"), ticker("LATE"))
    )
    store.add(third, utc(MONDAY, 21, 30), event("enter", "AFTER"))  # 16:30 ET, aftermarket
    store.end(third, utc(MONDAY, 23, 0), "stopped")
    store.close()


def test_only_regular_hours_entries_are_d0(tmp_path: Path) -> None:
    record_monday(tmp_path)
    window = CALENDAR.window_for_date(MONDAY)
    assert window is not None
    found = session_record(tmp_path, window, CONDITION.name, utc(MONDAY + timedelta(days=1), 0))
    assert [(entry.symbol, entry.how) for entry in found.entries] == [
        ("SURGE", "enter_event"),
        ("LATE", "list_regular"),
    ]
    assert [item.symbol for item in found.ambiguous] == ["NEWL"]
    assert found.gaps == []
    assert found.record == "local:this_mac"


def test_a_late_first_watch_leaves_a_gap_and_ambiguous_lists(tmp_path: Path) -> None:
    store = ConditionWatchStore.in_data_dir(tmp_path)
    watch = store.start(CONDITION, "real", utc(MONDAY, 16, 0), (ticker("SEEN"),))
    store.end(watch, utc(MONDAY, 21, 0), "stopped")
    store.close()
    window = CALENDAR.window_for_date(MONDAY)
    assert window is not None
    found = session_record(tmp_path, window, CONDITION.name, utc(MONDAY + timedelta(days=1), 0))
    assert found.entries == []
    assert [item.symbol for item in found.ambiguous] == ["SEEN"]
    assert [(start, end, reason) for start, end, reason in found.gaps] == [
        (utc(MONDAY, 14, 30), utc(MONDAY, 16, 0), "between_watches")
    ]


def sessions(first: date, count: int) -> list[date]:
    days: list[date] = []
    day = first
    while len(days) < count:
        if CALENDAR.window_for_date(day) is not None:
            days.append(day)
        day += timedelta(days=1)
    return days


def bars(days: list[date], values: list[tuple[str, str]]) -> dict[date, DailyBar]:
    return {
        day: DailyBar(day, Decimal(low), Decimal(close))
        for day, (low, close) in zip(days, values, strict=True)
    }


def test_window_holds_until_the_first_close_below_the_hold_line() -> None:
    days = sessions(date(2026, 11, 6), 7)  # Fri 11-06 .. Mon 11-16
    found = bars(
        days,
        [
            ("4.00", "4.10"),  # the session before D0: low 4.00
            ("4.20", "6.00"),  # D0 11-09: low 4.20 -> L = 4.00
            ("5.00", "5.50"),  # D+1 held
            ("3.90", "4.00"),  # D+2 a low below L, but the close is not below: held
            ("3.50", "3.99"),  # D+3 closes below: the window ends
            ("3.00", "3.50"),
            ("3.00", "3.50"),
        ],
    )
    (window,) = hold_windows("SURGE", [days[1], days[2]], found, days)
    assert window.hold_line == Decimal("4.00")
    assert window.status == "ended" and window.end_date == days[4]
    assert window.held_days == 2
    assert window.reentries == [days[2]]
    assert [day.held for day in window.days] == [True, True, False]


def test_an_entry_on_the_break_day_continues_the_window_then_a_later_one_starts_anew() -> None:
    days = sessions(date(2026, 11, 6), 6)
    found = bars(
        days,
        [
            ("4.00", "4.10"),
            ("4.20", "6.00"),  # D0
            ("3.00", "3.50"),  # an entry intraday, then closes below 4.00: the window ends
            ("3.20", "3.60"),  # an entry: a new D0, L = min(3.00, 3.20) = 3.00
            ("3.10", "3.30"),
            ("3.05", "3.40"),
        ],
    )
    first, second = hold_windows("SURGE", [days[1], days[2], days[3]], found, days)
    assert first.status == "ended" and first.end_date == days[2]
    assert first.reentries == [days[2]]
    assert second.d0 == days[3] and second.hold_line == Decimal("3.00")
    assert second.status == "holding" and second.held_days == 2
    # Only the break-day entry: no new window after it.
    (only,) = hold_windows("SURGE", [days[1], days[2]], found, days)
    assert only.end_date == days[2] and only.reentries == [days[2]]


def test_missing_bars_are_reported_not_guessed() -> None:
    days = sessions(date(2026, 11, 6), 4)
    found = bars(days[1:], [("4.20", "6.00"), ("5.00", "5.50"), ("5.00", "5.50")])
    (window,) = hold_windows("SURGE", [days[1]], found, days)
    assert window.status == "no_bars" and window.hold_line is None
    assert window.note == "no final daily bar for the session before D0"
    # A session without a final bar inside a window neither holds nor ends it.
    found = bars(days, [("4.00", "4.10"), ("4.20", "6.00"), ("5.0", "5.5"), ("5.0", "5.5")])
    del found[days[2]]
    (window,) = hold_windows("SURGE", [days[1]], found, days)
    assert window.status == "holding" and window.held_days == 1
    assert [day.held for day in window.days] == [None, True]


def daily(instrument_id: str, values: dict[date, tuple[str, str]]) -> BarsResult:
    rows = []
    for day, (low, close) in sorted(values.items()):
        window = CALENDAR.window_for_date(day)
        assert window is not None
        rows.append(
            {
                "instrument_id": instrument_id,
                "interval_start_utc": window.regular_open_utc.isoformat().replace("+00:00", "Z"),
                "low": low,
                "close": close,
                "session": "regular",
                "is_final": True,
            }
        )
    return BarsResult(tuple(rows), {})


def test_api_reports_windows_from_the_record(tmp_path: Path) -> None:
    record_monday(tmp_path)
    # Thursday after the close; a clock with milliseconds, as the app's is.
    now = utc(date(2026, 11, 12), 22).replace(microsecond=123456)
    asked: list[BarsQuery] = []

    def get_bars(query: BarsQuery) -> BarsResult:
        validate_bars_query(query)  # the bars service rejects sub-second times
        asked.append(query)
        symbol = query.instrument_id.split(":")[1]
        values = {
            "surge": {
                date(2026, 11, 6): ("4.00", "4.10"),
                MONDAY: ("4.20", "6.00"),
                date(2026, 11, 10): ("5.00", "5.50"),
                date(2026, 11, 11): ("4.50", "4.60"),
                date(2026, 11, 12): ("4.10", "4.30"),
            },
            "late": {
                date(2026, 11, 6): ("10.0", "10.0"),
                MONDAY: ("10.5", "12.0"),
                date(2026, 11, 10): ("9.0", "9.5"),
            },
        }[symbol]
        return daily(query.instrument_id, values)

    def listing_for(symbol: str) -> dict[str, Any] | None:
        return instrument_listing(symbol, "XNAS", "test", "test-r1", "test")

    app = FastAPI()
    register_screening_routes(
        app,
        store=lambda: None,
        data_dir=lambda: tmp_path,
        listing_for=listing_for,
        get_bars=lambda: get_bars,
        error_response=_error_response,
        clock=lambda: now,
    )
    with TestClient(app) as client:
        document = client.get("/v1/screening/surge-hold?from_date=2026-11-09").json()
        bad = client.get("/v1/screening/surge-hold?from_date=2026-11-12&to_date=2026-11-09")
    validate_document(document)
    assert bad.status_code == 422
    assert document["judged_through"] == "2026-11-12"
    windows = {item["symbol"]: item for item in document["windows"]}
    assert set(windows) == {"SURGE", "LATE"}
    surge = windows["SURGE"]
    assert surge["hold_line"] == "4" and surge["status"] == "holding"
    assert surge["held_days"] == 3 and surge["current_offset"] == 3
    assert surge["first_entry_kst"] == "2026-11-10 00:00"
    late = windows["LATE"]
    assert late["status"] == "ended" and late["end_date"] == "2026-11-10"
    assert late["first_entry_how"] == "list_regular"
    assert document["sessions"][0]["ambiguous"][0]["symbol"] == "NEWL"
    assert document["summary"] == {"d0_count": 2, "holding": 1, "ended": 1, "no_bars": 0}
    assert all(query.timeframe == "1d" for query in asked)
    assert "SURGE" in format_table(document)
    # The contract fixture is this document.
    assert json.loads(FIXTURE.read_text(encoding="utf-8")) == document


def test_levels_use_the_running_high_and_reach_the_break() -> None:
    days = sessions(date(2026, 11, 6), 6)
    found = {
        day: DailyBar(day, Decimal(low), Decimal(close), Decimal(high))
        for day, (low, close, high) in zip(
            days,
            [
                ("4.00", "4.10", "4.20"),
                ("4.20", "6.00", "6.50"),  # D0: L = 4.00, high 6.50
                ("5.00", "5.50", "7.00"),  # new high 7.00
                ("4.50", "4.60", "6.00"),  # the high stays 7.00
                ("3.50", "3.90", "4.40"),  # closes below 4.00: the last day
                ("3.00", "3.50", "8.00"),  # after the window: not drawn
            ],
            strict=True,
        )
    }
    (window,) = hold_windows("SURGE", [days[1]], found, days)
    levels = window_levels(window, found)
    assert [level.session_date for level in levels] == days[1:5]
    assert [level.high for level in levels] == [
        Decimal(v) for v in ("6.50", "7.00", "7.00", "7.00")
    ]
    fib = dict(levels[1].fib)
    assert fib["0"] == Decimal("7.00") and fib["1"] == Decimal("4.00")
    assert fib["0.5"] == Decimal("5.500") and fib["0.618"] == Decimal("5.14600")
    assert tuple(fib) == FIB_RATIOS


def test_series_api_gives_one_symbols_levels(tmp_path: Path) -> None:
    record_monday(tmp_path)
    now = utc(date(2026, 11, 12), 22).replace(microsecond=5000)
    values = {
        date(2026, 11, 6): ("4.00", "4.10", "4.30"),
        MONDAY: ("4.20", "6.00", "6.40"),
        date(2026, 11, 10): ("5.00", "5.50", "6.80"),
        date(2026, 11, 11): ("4.50", "4.60", "5.00"),
        date(2026, 11, 12): ("4.10", "4.30", "4.70"),
    }

    def get_bars(query: BarsQuery) -> BarsResult:
        validate_bars_query(query)
        result = daily(query.instrument_id, {day: (lo, cl) for day, (lo, cl, _) in values.items()})
        bars = []
        for bar in result.bars:
            day = datetime.fromisoformat(bar["interval_start_utc"].replace("Z", "+00:00")).date()
            bars.append({**bar, "high": values[day][2]})
        return BarsResult(tuple(bars), {})

    def listing_for(symbol: str) -> dict[str, Any] | None:
        if symbol == "NOPE":
            return None
        return instrument_listing(symbol, "XNAS", "test", "test-r1", "test")

    app = FastAPI()
    register_screening_routes(
        app,
        store=lambda: None,
        data_dir=lambda: tmp_path,
        listing_for=listing_for,
        get_bars=lambda: get_bars,
        error_response=_error_response,
        clock=lambda: now,
    )
    with TestClient(app) as client:
        document = client.get("/v1/screening/surge-hold/series?symbol=surge").json()
        empty = client.get("/v1/screening/surge-hold/series?symbol=AAPL").json()
        unknown = client.get("/v1/screening/surge-hold/series?symbol=NOPE")
    validate_document(document)
    validate_document(empty)
    assert unknown.status_code == 422
    assert empty["windows"] == []
    (window,) = document["windows"]
    assert window["d0"] == "2026-11-09" and window["hold_line"] == "4"
    assert [level["high"] for level in window["levels"]] == ["6.4", "6.8", "6.8", "6.8"]
    last = window["levels"][-1]
    assert last["session_date"] == "2026-11-12"
    assert {item["ratio"]: item["price"] for item in last["fib"]}["0.5"] == "5.4"
    assert json.loads(SERIES_FIXTURE.read_text(encoding="utf-8")) == document


def test_short_cover_window_restarts_on_new_highs_and_ends_with_the_window() -> None:
    calendar = UsEquityCalendar("XNAS")
    days = sessions(date(2026, 11, 6), 10)  # 11-06 .. 11-19

    def found_bars(rows: list[tuple[str, str, str]]) -> dict[date, DailyBar]:
        return {
            day: DailyBar(day, Decimal(low), Decimal(close), Decimal(high))
            for day, (low, close, high) in zip(days, rows, strict=True)
        }

    rows = [
        ("4.00", "4.10", "4.20"),  # before D0
        ("4.20", "6.00", "6.50"),  # D0 11-09: new high, day 1
        ("5.00", "5.50", "7.00"),  # 11-10: new high, day 1 again
        ("5.00", "5.50", "6.90"),  # day 2
        ("5.00", "5.50", "6.90"),  # day 3
        ("5.00", "5.50", "6.90"),  # day 4
        ("5.00", "5.50", "6.90"),  # day 5 (11-16)
        ("5.00", "5.50", "6.90"),  # day 6: expired
        ("5.00", "5.50", "6.90"),
        ("5.00", "5.50", "6.90"),
    ]
    bars_ = found_bars(rows)
    (window,) = hold_windows("SURGE", [days[1]], bars_, days)
    levels = window_levels(window, bars_)
    assert [(lv.cover_start, lv.cover_day) for lv in levels[:3]] == [
        (days[1], 1),
        (days[2], 1),
        (days[2], 2),
    ]
    cover = short_cover(window, levels, calendar)
    assert cover == {
        "start": "2026-11-10",
        "day": None,
        "status": "expired",
        "ends_on": "2026-11-16",
        "new_highs": ["2026-11-09", "2026-11-10"],
    }
    # Still within the days while holding: active, planned end four sessions after the high.
    cover = short_cover(window, levels[:4], calendar)
    assert cover is not None and cover["status"] == "active" and cover["day"] == 3
    # The hold window ends on day 3: the covering window ends with it.
    rows[4] = ("3.50", "3.90", "4.50")  # closes below 4.00 on 11-12
    bars_ = found_bars(rows)
    (window,) = hold_windows("SURGE", [days[1]], bars_, days)
    cover = short_cover(window, window_levels(window, bars_), calendar)
    assert cover is not None
    assert (cover["status"], cover["ends_on"], cover["day"]) == (
        "ended_with_window",
        "2026-11-12",
        3,
    )
