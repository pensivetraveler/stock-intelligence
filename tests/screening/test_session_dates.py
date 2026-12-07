"""Sessions with a screening record (대시보드 451): `GET /v1/screening/sessions`."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from packages.contracts.validator import validate_document
from services.api.main import _error_response
from services.api.screening_routes import register_screening_routes
from services.collector.condition_watch import ConditionWatchStore
from services.market_data.broker_common import instrument_listing
from services.screening.record_copies import CONDITION_FILE
from services.screening.session_dates import condition_dates, day_summary, watch_spans
from services.screening.store import ScreeningStore
from tests.backtest.test_backtest_api import synthetic_bars
from tests.screening.test_record_copies import NEXT, pulled_watch, write_manifest
from tests.screening.test_screening import CALENDAR, CONDITION, record

FIXTURE = Path("tests/fixtures/contracts/valid/screening-sessions.json")


def check(session_date: str, symbol: str = "AAPL") -> dict[str, Any]:
    return {
        "session_date": session_date,
        "symbol": symbol,
        "check": "news",
        "status": "done",
        "cutoff_utc": "2026-11-03T15:00:00.000Z",
        "created_at_utc": "2026-11-03T15:00:00.000Z",
    }


def client_for(tmp_path: Path, screening: ScreeningStore | None, now: datetime) -> TestClient:
    def listing_for(symbol: str) -> dict[str, Any] | None:
        return instrument_listing(symbol, "XNAS", "test", "test-r1", "test")

    app = FastAPI()
    register_screening_routes(
        app,
        store=lambda: screening,
        data_dir=lambda: tmp_path,
        listing_for=listing_for,
        get_bars=lambda: synthetic_bars,
        error_response=_error_response,
        clock=lambda: now,
    )
    return TestClient(app)


def test_sessions_lists_every_source_newest_first(tmp_path: Path) -> None:
    # This Mac's own record on Monday 11-09, a pulled copy on Tuesday 11-10.
    record(tmp_path)
    start = NEXT.pre_open_utc + timedelta(minutes=1)
    pulled_watch(tmp_path, start)
    write_manifest(tmp_path, {CONDITION_FILE: start + timedelta(minutes=60)})
    now = datetime(2026, 11, 11, 15, 0, tzinfo=timezone.utc)  # Wednesday 10:00 ET
    screening = ScreeningStore(tmp_path / "screening.sqlite3", lambda: now)
    screening.add_manual(date(2026, 11, 5), "TSLA")
    screening.add_manual(date(2026, 11, 9), "TSLA")
    screening.add_check(check("2026-11-03"))
    # After today's session (a stray future row) and a weekend day: never listed.
    screening.add_manual(date(2026, 11, 12), "LATER")
    screening.add_check(check("2026-11-07"))
    with client_for(tmp_path, screening, now) as client:
        document = client.get("/v1/screening/sessions").json()
        short = client.get("/v1/screening/sessions?limit=2").json()
        bad = client.get("/v1/screening/sessions?limit=0")
    screening.close()
    validate_document(document)
    assert document["latest_session_date"] == "2026-11-11"
    assert [(row["session_date"], row["sources"]) for row in document["sessions"]] == [
        ("2026-11-10", ["condition"]),
        ("2026-11-09", ["condition", "manual"]),
        ("2026-11-05", ["manual"]),
        ("2026-11-03", ["checks"]),
    ]
    summaries = {
        row["session_date"]: (row["candidate_count"], row["stage2_pass_count"], row["gap_count"])
        for row in document["sessions"]
    }
    # 11-09: CDT, AAPL, COIN, LATE from the record and TSLA added; the record stops after
    # LATE (an unclosed watch), so the rest of the day is one long gap.
    assert summaries["2026-11-09"] == (5, None, 1)
    # A day with no condition record is one whole-day gap; a news check with no candidate
    # still says the day had checks (0, not null).
    assert summaries["2026-11-05"] == (1, None, 1)
    assert summaries["2026-11-03"] == (0, 0, 1)
    assert [row["session_date"] for row in short["sessions"]] == ["2026-11-10", "2026-11-09"]
    assert bad.status_code == 422


def news(session_date: str, symbol: str, filter_: str) -> dict[str, Any]:
    """A finished news check whose conclusions pass (`no`) or exclude (`yes`) the symbol."""
    conclusions = {"material": "present", "filter": filter_, "rationale": "yes"}
    return {**check(session_date, symbol), "result": {"news_check": {"conclusions": conclusions}}}


def test_day_summary_counts_stage2_and_long_gaps_only(tmp_path: Path) -> None:
    # The record (CDT, AAPL, COIN, LATE) starts one minute into the window: that designed
    # wait is not a gap in the summary. It stops after LATE: that long gap is.
    record(tmp_path)
    now = datetime(2026, 11, 11, 15, 0, tzinfo=timezone.utc)
    screening = ScreeningStore(tmp_path / "screening.sqlite3", lambda: now)
    screening.add_check(news("2026-11-09", "COIN", "yes"))  # excluded today
    screening.add_check(news("2026-11-09", "AAPL", "no"))  # passed with a rationale
    # CDT and LATE have no news check: they pass as unconfirmed, as in the panel.
    summary = day_summary(tmp_path, screening, CONDITION.name, CALENDAR, date(2026, 11, 9), now)
    screening.close()
    assert summary == {"candidate_count": 4, "stage2_pass_count": 3, "gap_count": 1}


def test_day_summary_leaves_out_a_copy_not_pulled_yet_while_the_session_runs(
    tmp_path: Path,
) -> None:
    # A mini PC copy backed up 20 minutes into 11-10, its watch still recording; the next
    # pull is not here yet.
    start = NEXT.pre_open_utc + timedelta(minutes=1)
    snapshot = start + timedelta(minutes=20)
    pulled_watch(tmp_path, start)
    write_manifest(tmp_path, {CONDITION_FILE: snapshot})
    during = snapshot + timedelta(minutes=5)
    after = datetime(2026, 11, 11, 15, 0, tzinfo=timezone.utc)
    screening = ScreeningStore(tmp_path / "screening.sqlite3", lambda: during)
    live = day_summary(tmp_path, screening, CONDITION.name, CALENDAR, NEXT.session_date, during)
    later = day_summary(tmp_path, screening, CONDITION.name, CALENDAR, NEXT.session_date, after)
    screening.close()
    assert live["gap_count"] == 0
    # Never pulled again after the close: the rest of the day is missing from this Mac.
    assert later["gap_count"] == 1


def test_day_summary_is_empty_when_the_record_cannot_be_read(tmp_path: Path) -> None:
    record(tmp_path)
    now = datetime(2026, 11, 11, 15, 0, tzinfo=timezone.utc)
    screening = ScreeningStore(tmp_path / "screening.sqlite3", lambda: now)
    path = tmp_path / "screeners" / CONDITION_FILE
    path.write_bytes(b"not a database" * 100)
    summary = day_summary(tmp_path, screening, CONDITION.name, CALENDAR, date(2026, 11, 9), now)
    screening.close()
    assert summary == {}


def test_sessions_needs_storage(tmp_path: Path) -> None:
    now = datetime(2026, 11, 11, 15, 0, tzinfo=timezone.utc)
    with client_for(tmp_path, None, now) as client:
        response = client.get("/v1/screening/sessions")
    assert response.status_code == 503


def test_an_open_watch_counts_for_its_renewal_period(tmp_path: Path) -> None:
    # A watch started 30 minutes before Tuesday's pre-open and never closed (its process
    # died) holds Tuesday; one closed before Monday's post-close does not reach Tuesday.
    store = ConditionWatchStore.in_data_dir(tmp_path)
    store.start(CONDITION, "real", NEXT.pre_open_utc - timedelta(minutes=30), ())
    store.close()
    spans = watch_spans(tmp_path / "screeners" / CONDITION_FILE, CONDITION.name)
    assert len(spans) == 1 and spans[0][1] - spans[0][0] == timedelta(minutes=32)
    assert condition_dates(tmp_path, CONDITION.name, CALENDAR) == {date(2026, 11, 10)}


def test_a_copy_is_cut_at_its_snapshot(tmp_path: Path) -> None:
    # The copy's watch is still open with events until 200 minutes after start, but the
    # snapshot was taken before Tuesday's session: it holds nothing of it.
    start = NEXT.pre_open_utc + timedelta(minutes=1)
    pulled_watch(tmp_path, start)
    write_manifest(tmp_path, {CONDITION_FILE: NEXT.pre_open_utc - timedelta(hours=12)})
    assert condition_dates(tmp_path, CONDITION.name, CALENDAR) == set()


def test_fixture_is_a_valid_document() -> None:
    validate_document(json.loads(FIXTURE.read_text(encoding="utf-8")))
