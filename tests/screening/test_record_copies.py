"""Reading a session from this Mac's own record or from a copy pulled from the mini PC
(ADR 0059 §2). The two are never merged; a copy is read only up to its snapshot."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from packages.contracts.validator import validate_document
from services.api.main import _error_response
from services.api.screening_routes import register_screening_routes
from services.collector.condition_watch import ConditionWatchStore
from services.collector.halt_watch import StatusWatchStore
from services.market_data.broker_common import instrument_listing
from services.market_data.kiwoom_conditions import ConditionEvent, ConditionTicker
from services.screening.candidates import read_condition
from services.screening.halts import recorded_halts_in
from services.screening.record_copies import (
    CONDITION_FILE,
    STATUS_FILE,
    choose_condition_record,
)
from services.screening.store import ScreeningStore
from tests.backtest.test_backtest_api import synthetic_bars
from tests.screening.test_screening import CALENDAR, CONDITION, WINDOW, at, record

NEXT = CALENDAR.window_for_date(date(2026, 11, 10))
assert NEXT is not None


def utc(moment: datetime) -> str:
    return moment.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def copy_folder(data_dir: Path) -> Path:
    folder = data_dir / "screeners" / "pulled" / "mini-pc"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def write_manifest(data_dir: Path, snapshots: dict[str, datetime]) -> None:
    (copy_folder(data_dir) / "pull.json").write_text(
        json.dumps(
            {
                "device": "mini-pc",
                "host": "minipc.test",
                "pulled_at_utc": utc(max(snapshots.values()) + timedelta(seconds=30)),
                "files": {name: {"snapshot_at_utc": utc(m)} for name, m in snapshots.items()},
            }
        ),
        encoding="utf-8",
    )


def pulled_watch(data_dir: Path, start: datetime, symbol: str = "NEXT") -> None:
    """A copy whose watch was still open when it was backed up."""
    store = ConditionWatchStore(copy_folder(data_dir) / CONDITION_FILE)
    watch = store.start(CONDITION, "real", start, (ConditionTicker("AAPL", "ND"),))
    store.add(watch, start + timedelta(minutes=4), ConditionEvent("enter", symbol, "ND", None, {}))
    store.add(
        watch, start + timedelta(minutes=200), ConditionEvent("enter", "LATER", "ND", None, {})
    )
    store.close()


def test_each_session_is_read_from_the_file_that_holds_it(tmp_path: Path) -> None:
    record(tmp_path)  # this Mac's own file: the 2026-11-09 session
    start = NEXT.pre_open_utc + timedelta(minutes=1)
    pulled_watch(tmp_path, start)
    write_manifest(tmp_path, {CONDITION_FILE: start + timedelta(minutes=300)})

    old, old_source = read_condition(tmp_path, WINDOW, at(60), CONDITION.name)
    assert old_source.file is not None and old_source.file.origin == "local"
    assert {item.symbol for item in old.symbols} == {"AAPL", "CDT", "COIN"}

    cutoff = start + timedelta(minutes=20)
    new, new_source = read_condition(tmp_path, NEXT, cutoff, CONDITION.name, now=cutoff)
    assert new_source.file is not None and new_source.file.origin == "pulled"
    assert new_source.file.device == "mini-pc" and not new_source.also_recorded_in
    # Nothing from the Mac's file leaks into the other session.
    assert [item.symbol for item in new.symbols] == ["AAPL", "NEXT"]
    assert new.coverage.open_now


def test_a_copy_is_read_only_up_to_its_snapshot(tmp_path: Path) -> None:
    start = NEXT.pre_open_utc + timedelta(minutes=1)
    pulled_watch(tmp_path, start)
    snapshot = start + timedelta(minutes=60)
    write_manifest(tmp_path, {CONDITION_FILE: snapshot})
    cutoff = start + timedelta(minutes=300)
    read, source = read_condition(tmp_path, NEXT, cutoff, CONDITION.name, now=cutoff)
    # LATER arrived after the snapshot: the copy cannot know it, even though the file has it.
    assert [item.symbol for item in read.symbols] == ["AAPL", "NEXT"]
    assert not read.coverage.open_now
    last = read.coverage.gaps[-1]
    assert last.reason == "not_pulled"
    assert (last.from_utc, last.to_utc) == (utc(snapshot), utc(cutoff))
    document = source.document(cutoff)
    assert document["origin"] == "pulled" and document["age_seconds"] == 240 * 60


def test_a_copy_older_than_the_session_is_one_not_pulled_gap(tmp_path: Path) -> None:
    record(tmp_path)
    pulled_watch(tmp_path, WINDOW.pre_open_utc + timedelta(minutes=1))
    write_manifest(tmp_path, {CONDITION_FILE: WINDOW.post_close_utc})
    cutoff = NEXT.pre_open_utc + timedelta(minutes=90)
    read, source = read_condition(tmp_path, NEXT, cutoff, CONDITION.name, now=cutoff)
    assert source.file is not None and source.file.origin == "pulled"
    assert read.symbols == []
    assert [(gap.reason, gap.from_utc) for gap in read.coverage.gaps] == [
        ("not_pulled", utc(NEXT.pre_open_utc))
    ]


def test_when_both_hold_the_session_the_copy_is_read_and_the_other_is_named(
    tmp_path: Path,
) -> None:
    record(tmp_path)
    pulled_watch(tmp_path, at(2), symbol="ONLYPC")
    write_manifest(tmp_path, {CONDITION_FILE: at(400)})
    choice = choose_condition_record(tmp_path, WINDOW.pre_open_utc, at(60), CONDITION.name)
    assert choice.file is not None and choice.file.origin == "pulled"
    assert [(item.origin, item.device) for item in choice.also_recorded_in] == [
        ("local", "this_mac")
    ]
    read, _ = read_condition(tmp_path, WINDOW, at(60), CONDITION.name)
    assert "COIN" not in {item.symbol for item in read.symbols}  # not merged


def test_a_copy_without_its_manifest_is_not_read(tmp_path: Path) -> None:
    record(tmp_path)
    pulled_watch(tmp_path, at(2), symbol="ONLYPC")
    choice = choose_condition_record(tmp_path, WINDOW.pre_open_utc, at(60), CONDITION.name)
    assert choice.file is not None and choice.file.origin == "local"


def test_halts_are_read_from_the_copy_and_cut_at_its_snapshot(tmp_path: Path) -> None:
    store = StatusWatchStore(copy_folder(tmp_path) / STATUS_FILE)
    listen = store.start("sip", at(0))
    halted = {"T": "s", "S": "VEMB", "sc": "H", "t": utc(at(10)), "z": "C"}
    store.record(listen, halted, at(10))
    store.heard(listen, at(120))
    store.close()
    write_manifest(tmp_path, {STATUS_FILE: at(60)})
    read = recorded_halts_in(tmp_path)("VEMB", WINDOW, at(180))
    assert read.available and len(read.spans) == 1
    assert "mini-pc 사본" in read.note and "아직 받지 않음" in read.note
    assert read.gaps[-1] == (at(60), at(180))


def test_candidates_route_reports_the_record_source(tmp_path: Path) -> None:
    start = NEXT.pre_open_utc + timedelta(minutes=1)
    pulled_watch(tmp_path, start)
    snapshot = start + timedelta(minutes=60)
    write_manifest(tmp_path, {CONDITION_FILE: snapshot})
    now = start + timedelta(minutes=90)
    screening = ScreeningStore(tmp_path / "screening.sqlite3", lambda: now)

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
    with TestClient(app) as client:
        document = client.get("/v1/screening/candidates").json()
    screening.close()
    validate_document(document)
    assert document["session_date"] == "2026-11-10"
    assert [row["symbol"] for row in document["candidates"]] == ["AAPL", "NEXT"]
    source = document["record_source"]
    assert source["origin"] == "pulled" and source["device"] == "mini-pc"
    assert source["snapshot_at_utc"] == utc(snapshot) and source["age_seconds"] == 1800.0
    assert document["watch_coverage"]["gaps"][-1]["reason"] == "not_pulled"


def test_a_copy_says_whether_its_source_was_recording_when_made(tmp_path: Path) -> None:
    start = NEXT.pre_open_utc + timedelta(minutes=1)
    pulled_watch(tmp_path, start)
    cutoff = start + timedelta(minutes=25)
    # Made while the watch was open (within its 30-minute renewal): recording then.
    write_manifest(tmp_path, {CONDITION_FILE: start + timedelta(minutes=20)})
    read, source = read_condition(tmp_path, NEXT, cutoff, CONDITION.name, now=cutoff)
    assert source.recording_at_snapshot is True and not read.coverage.open_now
    assert source.document(cutoff)["recording_at_snapshot"] is True
    # Made after the watch went silent past its renewal: not recording then.
    write_manifest(tmp_path, {CONDITION_FILE: start + timedelta(minutes=60)})
    later = start + timedelta(minutes=90)
    _, stale = read_condition(tmp_path, NEXT, later, CONDITION.name, now=later)
    assert stale.recording_at_snapshot is False
    # A copy newer than the cutoff did not cut the read.
    _, whole = read_condition(tmp_path, NEXT, start + timedelta(minutes=10), CONDITION.name)
    assert whole.recording_at_snapshot is None
