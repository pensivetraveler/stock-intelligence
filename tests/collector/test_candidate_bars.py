"""Filling the closed sessions' candidates (ADR 0069). The source is faked."""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest

from services.collector.candidate_bars import (
    LEDGER_FILE,
    CandidateBarsLedger,
    InstrumentNames,
    fill_session,
)
from services.collector.condition_watch import ConditionWatchStore
from services.market_data import bar_receipts
from services.market_data.alpaca import AlpacaConfig, AlpacaMarketDataProvider
from services.market_data.calendar import UsEquityCalendar
from services.market_data.kiwoom_conditions import Condition, ConditionEvent, ConditionTicker
from services.market_data.provider import (
    BarsQuery,
    ProviderAuthError,
    ProviderUnavailableError,
)
from services.market_data.storage import LocalMarketDataStore
from services.screening.store import ScreeningStore

DAY = date(2026, 12, 29)
_window = UsEquityCalendar("XNAS").window_for_date(DAY)
assert _window is not None
WINDOW = _window
NOW = WINDOW.post_close_utc + timedelta(minutes=30)
CONDITION = "SIW_당일급등주"


class Source(AlpacaMarketDataProvider):
    """The real adapter with its HTTP page replaced by `bars[symbol]` minute offsets."""

    def __init__(self, bars: dict[str, list[int]]) -> None:
        super().__init__(AlpacaConfig("test", "test"), now=lambda: NOW)
        self.bars = bars
        self.errors: dict[str, list[Exception]] = {}
        self.asked: list[str] = []

    def _fetch(self, symbol: str, start: datetime, *_rest: Any, **_more: Any) -> Any:
        self.asked.append(symbol)
        if self.errors.get(symbol):
            raise self.errors[symbol].pop(0)
        return [
            {
                "t": (start + timedelta(minutes=n)).isoformat().replace("+00:00", "Z"),
                **{"o": 1, "h": 2, "l": 1, "c": 2, "v": 100, "n": 3, "vw": 1.5},
            }
            for n in self.bars.get(symbol, [])
        ]


def record(data_dir: Path, symbols: dict[str, str], dropped: tuple[str, ...] = ()) -> None:
    store = ConditionWatchStore.in_data_dir(data_dir)
    condition = Condition(seq="1", name=CONDITION)
    start = WINDOW.pre_open_utc + timedelta(minutes=1)
    tickers = tuple(ConditionTicker(symbol, venue) for symbol, venue in symbols.items())
    watch = store.start(condition, "real", start, tickers)
    for symbol in dropped:
        event = ConditionEvent("leave", symbol, symbols[symbol], None, {})
        store.add(watch, start + timedelta(minutes=5), event)
    store.end(watch, WINDOW.post_close_utc, "stopped")
    store.close()


def fill(
    data_dir: Path, source: AlpacaMarketDataProvider, stop: threading.Event | None = None
) -> dict[str, Any]:
    ledger = CandidateBarsLedger(data_dir / LEDGER_FILE, lambda: NOW)
    try:
        with LocalMarketDataStore(data_dir / "market") as market:
            summary = fill_session(
                data_dir,
                WINDOW,
                CONDITION,
                ledger=ledger,
                names=InstrumentNames(data_dir),
                market=market,
                provider=source,
                clock=lambda: NOW,
                stop=stop or threading.Event(),
                sleep=lambda _seconds: None,
            )
        return {**summary, "finished": ledger.finished(DAY)}
    finally:
        ledger.close()


def rows(data_dir: Path) -> dict[str, sqlite3.Row]:
    db = sqlite3.connect(data_dir / LEDGER_FILE)
    db.row_factory = sqlite3.Row
    try:
        return {row["symbol"]: row for row in db.execute("SELECT * FROM candidate_bars")}
    finally:
        db.close()


def listed(data_dir: Path, **venues: str) -> None:
    path = data_dir / "symbols" / "alpaca-sip.json"
    path.parent.mkdir(parents=True)
    symbols = [{"symbol": s, "name": s, "venue": v} for s, v in venues.items()]
    path.write_text(json.dumps({"symbols": symbols}))


def test_every_candidate_is_filled_and_minutes_without_trades_are_counted(tmp_path: Path) -> None:
    listed(tmp_path, AAA="XNAS", BBB="XNYS", HND="XNAS", QQT="XNAS")
    record(tmp_path, {"AAA": "ND", "BBB": "NY", "QQT": "ND"}, dropped=("BBB",))
    screening = ScreeningStore(tmp_path / "screening.sqlite3", lambda: NOW)
    screening.add_manual(DAY, "HND")
    screening.close()
    source = Source({"AAA": [0, 1, 959], "BBB": [600], "HND": [2]})

    summary = fill(tmp_path, source)

    assert (summary["candidates"], summary["filled"], summary["no_trades"]) == (4, 3, 1)
    assert summary["record_complete"] is True and summary["finished"] is True
    found = rows(tmp_path)
    aaa = found["AAA"]
    assert (aaa["bar_count"], aaa["no_trade_minutes"], aaa["expected_minutes"]) == (3, 957, 960)
    assert aaa["first_bar_utc"] == "2026-12-29T09:00:00Z"
    assert aaa["last_bar_utc"] == "2026-12-30T00:59:00Z"
    assert aaa["filled_at_utc"] == NOW.isoformat().replace("+00:00", "Z")
    assert found["BBB"]["status"] == "filled"  # it left the list during the session
    assert found["BBB"]["instrument_id"] == "us:bbb:xnys:2026"
    assert found["HND"]["origins"] == "manual"
    assert (found["QQT"]["status"], found["QQT"]["no_trade_minutes"]) == ("no_trades", 960)
    with LocalMarketDataStore(tmp_path / "market") as market:
        query = BarsQuery("us:aaa:xnas:2026", "1m", WINDOW.pre_open_utc, WINDOW.post_close_utc)
        stored = market.read_exact(query, "alpaca-sip")
    assert stored is not None and len(stored.bars) == 3


def test_receipts_call_a_closed_session_backfill_never_live(tmp_path: Path) -> None:
    """The adapter's own HTTP path, so the response body is recorded (ADR 0070)."""
    listed(tmp_path, AAA="XNAS")
    record(tmp_path, {"AAA": "ND"})
    start = WINDOW.pre_open_utc.isoformat().replace("+00:00", "Z")
    item = {"t": start, "o": 1, "h": 2, "l": 1, "c": 2, "v": 100}
    source = AlpacaMarketDataProvider(
        AlpacaConfig("test", "test"),
        transport=httpx.MockTransport(
            lambda _request: httpx.Response(200, json={"bars": {"AAA": [item]}})
        ),
        now=lambda: NOW,
    )
    moment = (int(NOW.timestamp()) * 10**9, 1)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(bar_receipts, "read_clock", lambda: moment)
        assert fill(tmp_path, source)["filled"] == 1
    db = sqlite3.connect(tmp_path / "market" / bar_receipts.LEDGER_FILE)
    try:
        found = db.execute("SELECT origin, mode, mode_reason, usable FROM bar_arrivals").fetchall()
    finally:
        db.close()
    assert found == [("fill-candidates", "backfill", "after_session", 1)]


def test_a_rerun_asks_only_what_failed(tmp_path: Path) -> None:
    listed(tmp_path, AAA="XNAS", BBB="XNAS")
    record(tmp_path, {"AAA": "ND", "BBB": "ND"})
    source = Source({"AAA": [0], "BBB": [0]})
    source.errors["BBB"] = [ProviderUnavailableError("down") for _ in range(4)]

    first = fill(tmp_path, source)
    assert (first["filled"], first["failed"], first["finished"]) == (1, 1, False)
    failed = rows(tmp_path)["BBB"]
    assert (failed["reason"], failed["filled_at_utc"]) == ("upstream_error", None)

    source.asked.clear()
    second = fill(tmp_path, source)
    assert source.asked == ["BBB"]
    assert (second["filled"], second["finished"]) == (2, True)
    assert rows(tmp_path)["BBB"]["attempts"] == 2


def test_unlisted_symbols_use_a_check_or_kiwooms_exchange(tmp_path: Path) -> None:
    record(tmp_path, {"OLD": "ND", "NEW": "NY", "NONE": "ND", "PFD-A": "NY", "ODD": "??"})
    screening = ScreeningStore(tmp_path / "screening.sqlite3", lambda: NOW)
    screening.close()
    db = sqlite3.connect(tmp_path / "screening.sqlite3")
    db.execute(
        "INSERT INTO checks (session_date, symbol, check_kind, status, cutoff_utc, "
        "created_at_utc, document) VALUES (?, 'OLD', 'news', 'ok', '', '', ?)",
        (DAY.isoformat(), json.dumps({"instrument_id": "us:old:xase:2026"})),
    )
    db.commit()
    db.close()

    summary = fill(tmp_path, Source({"OLD": [0], "NEW": [0]}))

    found = rows(tmp_path)
    assert found["OLD"]["instrument_id"] == "us:old:xase:2026"
    assert found["OLD"]["instrument_id_from"] == "session_check"
    assert found["NEW"]["instrument_id"] == "us:new:xnys:2026"
    assert found["NEW"]["instrument_id_from"] == "kiwoom_exchange"
    # No bars for a ticker no list knows is not proof that it did not trade.
    assert (found["NONE"]["status"], found["NONE"]["reason"]) == (
        "failed",
        "no_bars_unlisted_symbol",
    )
    assert (found["PFD-A"]["status"], found["PFD-A"]["reason"]) == (
        "not_attempted",
        "unsupported_symbol",
    )
    assert found["ODD"]["reason"] == "unknown_venue"
    assert summary["finished"] is False


def test_refused_keys_leave_the_rest_not_attempted(tmp_path: Path) -> None:
    listed(tmp_path, AAA="XNAS", BBB="XNAS")
    record(tmp_path, {"AAA": "ND", "BBB": "ND"})
    source = Source({})
    source.errors["AAA"] = [ProviderAuthError("refused")]
    with pytest.raises(ProviderAuthError):
        fill(tmp_path, source)
    found = rows(tmp_path)
    assert (found["AAA"]["status"], found["AAA"]["reason"]) == ("failed", "provider_auth")
    assert (found["BBB"]["status"], found["BBB"]["reason"]) == ("not_attempted", "pending")


def test_a_stop_leaves_the_rest_for_the_next_run(tmp_path: Path) -> None:
    listed(tmp_path, AAA="XNAS")
    record(tmp_path, {"AAA": "ND"})
    stop = threading.Event()
    stop.set()
    source = Source({"AAA": [0]})
    assert fill(tmp_path, source, stop)["not_attempted"] == 1
    assert source.asked == []


def test_a_copy_pulled_before_the_close_is_not_complete(tmp_path: Path) -> None:
    listed(tmp_path, AAA="XNAS")
    record(tmp_path, {"AAA": "ND"})
    folder = tmp_path / "screeners" / "pulled" / "mini-pc"
    folder.mkdir(parents=True)
    name = "kiwoom_condition_watch.sqlite3"
    (tmp_path / "screeners" / name).rename(folder / name)
    copy = sqlite3.connect(folder / name)
    copy.execute("PRAGMA journal_mode=DELETE")  # as the puller leaves it
    copy.close()
    snapshot = (WINDOW.post_close_utc - timedelta(hours=1)).isoformat()
    manifest = {
        "device": "mini-pc",
        "pulled_at_utc": snapshot,
        "files": {name: {"snapshot_at_utc": snapshot}},
    }
    (folder / "pull.json").write_text(json.dumps(manifest))
    summary = fill(tmp_path, Source({"AAA": [0]}))
    assert (summary["filled"], summary["record_complete"], summary["finished"]) == (1, False, False)


def test_an_open_session_is_refused(tmp_path: Path) -> None:
    ledger = CandidateBarsLedger(tmp_path / LEDGER_FILE, lambda: NOW)
    early = WINDOW.post_close_utc + timedelta(minutes=5)
    with LocalMarketDataStore(tmp_path / "market") as market, pytest.raises(ValueError):
        fill_session(
            tmp_path,
            WINDOW,
            CONDITION,
            ledger=ledger,
            names=InstrumentNames(tmp_path),
            market=market,
            provider=Source({}),
            clock=lambda: early,
            stop=threading.Event(),
        )
    ledger.close()


def test_the_command_refuses_other_sources(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from services.collector.cli import main

    monkeypatch.setenv("SIW_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("SIW_MARKET_DATA_PROVIDER", "fake")
    assert main(["fill-candidates", "--date", "2026-12-29"]) == 2
    assert "not alpaca-sip" in capsys.readouterr().out
    assert main(["fill-candidates", "--from-date", "2026-12-29"]) == 2
    assert main(["fill-candidates", "--date", "2026-12-26"]) == 2  # a Saturday
