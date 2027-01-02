"""Bar receipts (ADR 0070): the real adapter, cache and store; only HTTP and the clock are faked."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest

from services.api import main as api_main
from services.collector.backfill import BackfillRequest, run_backfill
from services.market_data import bar_receipts
from services.market_data.alpaca import AlpacaConfig, AlpacaMarketDataProvider
from services.market_data.bar_receipts import LEDGER_FILE, bar_fingerprint
from services.market_data.provider import (
    BarsQuery,
    BarsResult,
    ProviderDataError,
    ProviderUnavailableError,
)
from services.market_data.storage import (
    CachedMarketDataProvider,
    CacheWriteError,
    LocalMarketDataStore,
)

SPY = "us:spy:arcx:2026"
SECRET = "test-secret-not-real"
DAY = "2026-10-09"  # a Friday; 13:30 UTC is the regular open


def at(clock: str, day: str = DAY) -> datetime:
    return datetime.fromisoformat(f"{day}T{clock}:00+00:00")


def query(start: str, end: str, **extra: Any) -> BarsQuery:
    return BarsQuery(SPY, "1m", at(start), at(end), **extra)


def bar(minute: str, close: str = "450.25") -> str:
    return (
        f'{{"t":"{DAY}T{minute}:00Z","o":450.10,"h":451,"l":449.9,"c":{close},"v":1200,"n":3,'
        '"vw":450.2}'
    )


def page(*bars: str, token: str | None = None) -> str:
    return f'{{"bars":{{"SPY":[{",".join(bars)}]}},"next_page_token":{json.dumps(token)}}}'


class World:
    """One machine: its clock, the source's next answers, and the store."""

    def __init__(self, root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.root = root
        self.now = at("14:00")
        self.mono = 10**12
        self.answers: list[str | int | Exception] = []
        self.sent = 0
        self.origin = "api"
        self.step_in_flight = timedelta(0)
        monkeypatch.setattr(bar_receipts, "read_clock", self.read)
        self.provider = AlpacaMarketDataProvider(
            AlpacaConfig("test-key", SECRET),
            transport=httpx.MockTransport(self.answer),
            now=lambda: self.now,
        )

    def read(self) -> tuple[int, int]:
        self.mono += 1
        return int(self.now.timestamp()) * 10**9 + self.mono % 10**9, self.mono

    def answer(self, _request: httpx.Request) -> httpx.Response:
        self.sent += 1
        self.now += self.step_in_flight
        item = self.answers.pop(0)
        if isinstance(item, Exception):
            raise item
        if isinstance(item, int):
            return httpx.Response(item, text="{}")
        return httpx.Response(200, text=item)

    def get(self, asked: BarsQuery, *answers: str | int | Exception) -> BarsResult:
        self.answers = list(answers)
        with LocalMarketDataStore(self.root, now=lambda: self.now) as store:
            cached = CachedMarketDataProvider(self.provider, store, origin=self.origin)
            return cached.get_bars(asked)

    def rows(self, sql: str) -> list[dict[str, Any]]:
        db = sqlite3.connect(self.root / LEDGER_FILE)
        db.row_factory = sqlite3.Row
        try:
            return [dict(row) for row in db.execute(sql)]
        finally:
            db.close()

    def arrivals(self) -> list[tuple[Any, ...]]:
        return [
            (r["interval_start_utc"][11:16], r["version_no"], r["change"], r["mode"], r["usable"])
            for r in self.rows("SELECT * FROM bar_arrivals ORDER BY version_id")
        ]


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    return World(tmp_path, monkeypatch)


def test_a_live_receipt_has_times_hashes_and_prices(world: World) -> None:
    world.now = at("13:46")  # the 13:30 bar is published at 13:46
    body = page(bar("13:30"))
    world.get(query("13:30", "13:31"), body)

    [row] = world.rows("SELECT * FROM bar_arrivals")
    assert (row["mode"], row["mode_reason"], row["origin"]) == ("live", "within_live_limit", "api")
    assert row["body_sha256"] == hashlib.sha256(body.encode()).hexdigest()
    prices = [row[key] for key in ("open", "high", "low", "close", "volume")]
    assert prices == ["450.10", "451", "449.9", "450.25", "1200"]
    assert row["bar_sha256"] == bar_fingerprint("alpaca-sip", SPY, row)
    times = [row[f"{stage}_mono_ns"] for stage in ("received", "verified", "stored")]
    assert times == sorted(times) and len(set(times)) == 3
    assert row["requested_utc_ns"] < row["received_utc_ns"] < row["stored_utc_ns"]
    assert row["usable"] == 1


def test_the_same_price_written_differently_is_the_same_version() -> None:
    bar_ = {"interval_start_utc": "x", "open": "1.10", "high": "2", "low": "1", "close": "2"}
    one = bar_fingerprint("s", "i", {**bar_, "volume": "100"})
    assert one == bar_fingerprint("s", "i", {**bar_, "open": "1.1", "volume": "100.0"})
    assert one != bar_fingerprint("s", "i", {**bar_, "volume": "101"})


def test_late_and_after_session_receipts_are_backfill(world: World) -> None:
    world.now = at("15:00")
    world.get(query("13:30", "13:31"), page(bar("13:30")))
    world.now = at("02:00", "2026-10-10")
    world.get(query("13:40", "13:41"), page(bar("13:40")))
    found = world.rows("SELECT mode, mode_reason FROM bars ORDER BY version_id")
    assert [tuple(row.values()) for row in found] == [
        ("backfill", "late_in_session"),
        ("backfill", "after_session"),
    ]


@pytest.mark.parametrize(
    ("origin", "expected"),
    [
        ("api", ("live", "within_live_limit")),
        ("backfill", ("backfill", "backfill_origin")),
        ("fill-candidates", ("backfill", "backfill_origin")),
        ("unspecified", ("unknown", "origin_not_known")),
        ("something-new", ("unknown", "origin_not_known")),
    ],
)
def test_only_a_live_origin_makes_a_prompt_receipt_live(
    world: World, origin: str, expected: tuple[str, str]
) -> None:
    world.now = at("13:46")
    world.origin = origin
    world.get(query("13:30", "13:31"), page(bar("13:30")))
    [row] = world.rows("SELECT origin, mode, mode_reason FROM bar_arrivals")
    assert tuple(row.values()) == (origin, *expected)


@pytest.mark.parametrize("origin", ["backfill", "fill-candidates", "unspecified"])
def test_an_earlier_version_is_a_refetch_for_every_origin(world: World, origin: str) -> None:
    world.now = at("13:46")
    world.get(query("13:30", "13:31"), page(bar("13:30")))
    world.now = at("13:47")
    world.origin = origin
    world.get(query("13:30", "13:32"), page(bar("13:30", "450.5"), bar("13:31")))
    assert [row[:4] for row in world.arrivals()[:2]] == [
        ("13:30", 1, "first", "live"),
        ("13:30", 2, "changed", "refetch"),
    ]


@pytest.mark.parametrize("origin", ["backfill", "fill-candidates"])
def test_missing_evidence_stays_unknown_for_a_fill_job(world: World, origin: str) -> None:
    world.now = at("13:46")
    world.origin = origin
    world.step_in_flight = timedelta(seconds=5)
    world.get(query("13:30", "13:31"), page(bar("13:30")))
    assert world.rows("SELECT mode, mode_reason FROM bars") == [
        {"mode": "unknown", "mode_reason": "clock_step_or_sleep"}
    ]


def test_the_api_names_itself(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(api_main, "provider_from_env", lambda _credentials: world.provider)
    monkeypatch.setattr(api_main, "market_data_dir_from_env", lambda: world.root)
    cached = api_main._default_market_data_provider(None)
    assert isinstance(cached, CachedMarketDataProvider)
    assert cached.origin == "api"


def test_a_refetch_is_never_live_and_lists_only_new_versions(world: World) -> None:
    world.now = at("13:47")
    world.get(query("13:30", "13:33"), page(bar("13:30"), bar("13:31")))
    # 13:32 is now published, 13:31 was corrected, 13:30 is the same.
    world.now = at("13:49")
    world.get(query("13:30", "13:34"), page(bar("13:30"), bar("13:31", "450.5"), bar("13:32")))
    assert world.arrivals() == [
        ("13:30", 1, "first", "live", 1),
        ("13:31", 1, "first", "live", 1),
        ("13:31", 2, "changed", "refetch", 1),
        ("13:32", 1, "first", "live", 1),
    ]
    first, second = world.rows("SELECT version_id, previous_version_id FROM bars")[1:3]
    assert second["previous_version_id"] == first["version_id"]
    verified = world.rows("SELECT * FROM outcomes WHERE outcome = 'verified' ORDER BY rowid")[1]
    assert json.loads(verified["unchanged_runs"]) == [[0, 1]]
    assert json.loads(verified["mode_counts"]) == {
        "live": 1,
        "backfill": 0,
        "refetch": 2,
        "unknown": 0,
    }


def test_a_bar_the_source_no_longer_has_is_withdrawn(world: World) -> None:
    world.get(query("13:30", "13:32"), page(bar("13:30"), bar("13:31")))
    world.get(query("13:30", "13:33"), page(bar("13:31")))
    assert world.arrivals()[-1] == ("13:30", 2, "withdrawn", "refetch", 1)


def test_missing_minutes_get_no_row_and_a_cache_hit_no_request(world: World) -> None:
    asked = query("13:30", "13:33")
    first = world.get(asked, page(bar("13:30"), bar("13:32")))
    assert world.get(asked).to_document() == first.to_document()
    assert world.sent == 1
    assert len(world.rows("SELECT * FROM requests")) == 1
    assert [row[0] for row in world.arrivals()] == ["13:30", "13:32"]


def test_bars_stored_before_the_ledger_stay_unknown(world: World) -> None:
    asked = query("13:30", "13:32")
    world.now = at("13:47")
    world.get(asked, page(bar("13:30")))
    for path in world.root.glob(f"{LEDGER_FILE}*"):
        path.unlink()  # as if the store had been filled before the ledger existed
    world.get(query("13:30", "13:33"), page(bar("13:30"), bar("13:32")))
    found = world.rows("SELECT interval_start_utc AS t, mode, mode_reason FROM bars")
    assert [(r["t"][11:16], r["mode"], r["mode_reason"]) for r in found] == [
        ("13:30", "unknown", "stored_without_receipt"),
        ("13:32", "live", "within_live_limit"),
    ]


def test_failures_are_recorded_and_raised_as_before(world: World) -> None:
    world.now = at("13:46")
    asked = query("13:30", "13:31")
    with pytest.raises(ProviderUnavailableError, match="in time"):
        world.get(asked, httpx.ReadTimeout(f"slow {SECRET}"))
    with pytest.raises(ProviderUnavailableError, match="503"):
        world.get(asked, 503)
    with pytest.raises(ProviderDataError):
        world.get(asked, "not json")
    answers = world.rows("SELECT http_status, error_type, received_utc_ns FROM responses")
    assert [(r["http_status"], r["error_type"]) for r in answers] == [
        (None, "ReadTimeout"),
        (503, None),
        (200, None),
    ]
    assert answers[0]["received_utc_ns"] is None
    failed = world.rows("SELECT outcome, failed_stage, error_type FROM outcomes")
    assert {(r["outcome"], r["failed_stage"]) for r in failed} == {("failed", "fetch")}
    # A body came before, and what it held was never listed: not provably the first receipt.
    world.get(asked, page(bar("13:30")))
    assert world.rows("SELECT mode, mode_reason FROM bars") == [
        {"mode": "unknown", "mode_reason": "earlier_body_not_listed"}
    ]
    links = world.rows("SELECT request_id, previous_request_id FROM requests ORDER BY rowid")
    assert [r["previous_request_id"] for r in links[1:]] == [r["request_id"] for r in links[:-1]]
    for path in world.root.glob(f"{LEDGER_FILE}*"):
        assert SECRET.encode() not in path.read_bytes()


def test_a_failed_store_is_not_usable_until_stored_again(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*_args: object) -> None:
        raise CacheWriteError("disk")

    world.now = at("13:46")
    with monkeypatch.context() as patch:
        patch.setattr(LocalMarketDataStore, "write_result", broken)
        with pytest.raises(CacheWriteError):
            world.get(query("13:30", "13:31"), page(bar("13:30")))
    world.get(query("13:30", "13:31"), page(bar("13:30")))
    assert world.arrivals() == [
        ("13:30", 1, "first", "live", 0),
        ("13:30", 2, "same_not_stored_before", "refetch", 1),
    ]


def test_an_interrupt_leaves_the_outcome_open(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    def killed(*_args: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(LocalMarketDataStore, "write_result", killed)
    with pytest.raises(KeyboardInterrupt):
        world.get(query("13:30", "13:31"), page(bar("13:30")))
    assert [r["outcome"] for r in world.rows("SELECT outcome FROM outcomes")] == ["verified"]
    assert world.arrivals()[0][-1] == 0


def test_a_clock_step_during_the_request_is_not_live(world: World) -> None:
    world.now = at("13:46")
    world.step_in_flight = timedelta(seconds=5)
    world.get(query("13:30", "13:31"), page(bar("13:30")))
    assert world.rows("SELECT mode, mode_reason FROM bars") == [
        {"mode": "unknown", "mode_reason": "clock_step_or_sleep"}
    ]


def test_bars_hidden_by_a_cutoff_are_not_called_live_later(world: World) -> None:
    world.now = at("13:47")
    world.get(query("13:30", "13:32", as_of_utc=at("13:46")), page(bar("13:30"), bar("13:31")))
    world.get(query("13:31", "13:32"), page(bar("13:31")))
    assert world.rows("SELECT mode_reason FROM bars ORDER BY version_id")[-1] == {
        "mode_reason": "earlier_body_not_listed"
    }


def test_every_page_is_recorded_and_the_last_one_is_the_arrival(world: World) -> None:
    pages = (page(bar("13:30"), token="n"), page(bar("13:31")))
    world.get(query("13:30", "13:32"), *pages)
    answers = world.rows("SELECT * FROM responses ORDER BY response_no")
    assert [r["body_sha256"] for r in answers] == [
        hashlib.sha256(text.encode()).hexdigest() for text in pages
    ]
    assert {r["received_mono_ns"] for r in world.rows("SELECT * FROM bar_arrivals")} == {
        answers[1]["received_mono_ns"]
    }


def test_polling_the_same_bars_adds_no_bar_rows_and_little_space(world: World) -> None:
    bars = [bar(f"{13 + (30 + n) // 60}:{(30 + n) % 60:02d}") for n in range(200)]
    world.now = at("18:00")
    world.get(query("13:30", "16:50"), page(*bars))
    size = (world.root / LEDGER_FILE).stat().st_size
    for n in range(1, 11):  # each poll asks a minute more, so the cache cannot answer
        end = at("16:50") + timedelta(minutes=n)
        world.get(BarsQuery(SPY, "1m", at("13:30"), end), page(*bars))
    assert len(world.rows("SELECT version_id FROM bars")) == 200
    grown = (world.root / LEDGER_FILE).stat().st_size - size
    assert grown < 10 * 8_192


def test_rows_cannot_be_changed_or_removed(world: World) -> None:
    world.get(query("13:30", "13:31"), page(bar("13:30")))
    db = sqlite3.connect(world.root / LEDGER_FILE)
    try:
        for table in bar_receipts.TABLES:
            column = db.execute(f"SELECT * FROM {table}").description[0][0]
            for sql in (f"UPDATE {table} SET {column} = {column}", f"DELETE FROM {table}"):
                with pytest.raises(sqlite3.IntegrityError, match="append-only"):
                    db.execute(sql)
    finally:
        db.close()


@pytest.mark.parametrize("trouble", ["corrupt", "locked", "newer_schema"])
def test_a_broken_ledger_never_changes_the_result(
    world: World, trouble: str, monkeypatch: pytest.MonkeyPatch, tmp_path_factory: Any
) -> None:
    asked, body = query("13:30", "13:33"), page(bar("13:30"), bar("13:32"))
    expected = World(tmp_path_factory.mktemp("plain"), monkeypatch).get(asked, body)
    monkeypatch.setattr(bar_receipts, "read_clock", world.read)
    monkeypatch.setattr(bar_receipts, "LOCK_TIMEOUT_SECONDS", 0.05)
    path = world.root / LEDGER_FILE
    holder = None
    if trouble == "corrupt":
        path.write_bytes(b"not a database, " * 100)
    else:
        world.get(query("15:00", "15:01"), page())
        holder = sqlite3.connect(path, isolation_level=None)
        if trouble == "locked":
            holder.execute("BEGIN IMMEDIATE")
        else:
            holder.execute("PRAGMA user_version = 99")
    try:
        assert world.get(asked, body).to_document() == expected.to_document()
    finally:
        if holder is not None:
            holder.close()
    if trouble == "locked":
        # The lost receipt is not forgotten: its minutes cannot be called live afterwards.
        world.get(query("13:30", "13:34"), page(bar("13:30"), bar("13:32")))
        assert {r["mode_reason"] for r in world.rows("SELECT * FROM bars")} == {
            "stored_without_receipt"
        }


def test_daily_and_other_sources_are_not_recorded(world: World) -> None:
    world.provider.config = AlpacaConfig("k", SECRET, feed="iex")
    world.get(query("13:30", "13:31"), page(bar("13:30")))
    assert not (world.root / LEDGER_FILE).exists()


def test_backfill_names_itself(world: World) -> None:
    world.answers = [429, page(bar("13:30"))]
    request = BackfillRequest(SPY, at("13:30"), at("13:31"))
    with LocalMarketDataStore(world.root, now=lambda: world.now) as store:
        summary = run_backfill(store, world.provider, request, sleep=lambda _seconds: None)
    assert summary["status"] == "succeeded"
    assert [r["origin"] for r in world.rows("SELECT origin FROM requests")] == ["backfill"] * 2
