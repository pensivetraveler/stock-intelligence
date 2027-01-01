"""The Alpaca premarket scan (ADR 0071). No network: bars come from a fake source."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from services.api.main import _error_response
from services.api.premarket_routes import (
    PremarketRunner,
    PremarketScans,
    premarket_scan_enabled,
    register_premarket_routes,
)
from services.market_data.provider import ProviderUnavailableError
from services.screening.market_cap import Shares
from services.screening.premarket_scan import (
    PreviousClose,
    judge,
    previous_closes,
    stock_universe,
)

DAY = date(2026, 12, 30)
OPEN = datetime(2026, 12, 30, 9, 0, tzinfo=timezone.utc)  # 04:00 New York
REGULAR = datetime(2026, 12, 30, 14, 30, tzinfo=timezone.utc)


def bar(minute: int, o: str, h: str, low: str, c: str, v: int) -> dict[str, Any]:
    start = OPEN + timedelta(minutes=minute)
    return {
        "t": start.isoformat().replace("+00:00", "Z"),
        "o": Decimal(o),
        "h": Decimal(h),
        "l": Decimal(low),
        "c": Decimal(c),
        "v": v,
    }


def daily(day: str, close: str) -> dict[str, Any]:
    return {"t": f"{day}T05:00:00Z", "c": Decimal(close)}


def previous(close: str) -> PreviousClose:
    return PreviousClose(Decimal(close), False)


def test_passes_at_the_first_bar_that_meets_every_part() -> None:
    rows = [
        bar(0, "1.00", "1.05", "1.00", "1.05", 60_000),
        bar(1, "1.05", "1.40", "1.05", "1.38", 39_999),  # +40%, one share short
        bar(5, "1.38", "1.39", "1.30", "1.35", 1),
        bar(6, "1.35", "1.60", "1.35", "1.55", 50_000),
    ]
    hit = judge(rows, previous("1.00"), OPEN + timedelta(minutes=10))
    assert hit is not None
    assert hit["first_pass_utc"] == "2026-12-30T09:06:00.000Z"
    assert hit["at_first_pass"]["price"] == "1.35"
    assert hit["at_first_pass"]["volume"] == "100000"
    assert hit["at_first_pass"]["rise"] == ["R", "S"]
    assert hit["latest"]["high"] == "1.60"
    assert hit["latest"]["change_percent"] == "55.00"


def test_a_bar_that_ends_after_the_cutoff_is_not_used() -> None:
    rows = [
        bar(0, "1.00", "1.10", "1.00", "1.10", 90_000),
        bar(1, "1.10", "1.50", "1.10", "1.50", 90_000),
    ]
    assert judge(rows, previous("1.00"), OPEN + timedelta(seconds=119)) is None
    assert judge(rows, previous("1.00"), OPEN + timedelta(minutes=2)) is not None


def test_rise_from_the_low_counts_below_the_previous_close() -> None:
    # A falling stock that bounced: S and T hold, R and U do not (ADR 0055, HRTX).
    rows = [
        bar(0, "0.60", "0.60", "0.50", "0.55", 1),
        bar(1, "0.55", "0.66", "0.55", "0.65", 10**6),
    ]
    hit = judge(rows, previous("1.00"), REGULAR)
    assert hit is not None
    assert (hit["at_first_pass"]["rise"], hit["at_first_pass"]["above"]) == (["S"], ["T"])
    # Below both the open and the previous close nothing passes.
    fallen = [bar(0, "0.70", "0.70", "0.50", "0.55", 10**6)]
    assert judge(fallen, previous("1.00"), REGULAR) is None


def test_without_a_previous_close_only_the_low_and_open_can_pass() -> None:
    hit = judge([bar(0, "1.00", "1.40", "1.00", "1.40", 10**6)], None, REGULAR)
    assert hit is not None
    assert hit["at_first_pass"]["rise"] == ["S"]
    assert hit["at_first_pass"]["change_percent"] is None
    assert hit["possible_split"] is False


def test_a_jump_like_an_unapplied_reverse_split_is_marked() -> None:
    hit = judge([bar(0, "2.80", "2.90", "2.78", "2.85", 10**6)], previous("0.16"), REGULAR)
    assert hit is not None
    assert hit["possible_split"] is True


def test_previous_close_takes_splits_up_to_the_session_only() -> None:
    raw = {
        "A": [daily("2026-12-29", "0.10"), daily("2026-12-30", "2.00")],  # 1:20 on the day
        "B": [daily("2026-12-29", "1.00"), daily("2026-12-30", "1.20")],  # 1:10 in January
        "C": [daily("2026-12-28", "5.00")],  # did not trade in the previous session
        "D": [daily("2026-12-29", "0.10")],  # live: no bar of the day yet
    }
    split = {
        "A": [daily("2026-12-29", "2.00"), daily("2026-12-30", "2.00")],
        "B": [daily("2026-12-29", "10.00"), daily("2026-12-30", "12.00")],
        "C": [daily("2026-12-28", "5.00")],
        "D": [daily("2026-12-29", "2.00")],
    }
    found = previous_closes(raw, split, date(2026, 12, 29), DAY)
    assert found["A"] == PreviousClose(Decimal("2.00"), True)
    assert found["B"] == PreviousClose(Decimal("1.00"), False)
    assert "C" not in found
    assert found["D"] == PreviousClose(Decimal("2.00"), True)


def test_universe_keeps_stocks_by_venue_and_name() -> None:
    names = {
        "GOOD": ("XNAS", "Good Inc. Common Stock"),
        "ADR": ("XNYS", "Foreign plc American Depositary Shares"),
        "MLP": ("XNYS", "Pipe Partners L.P. Common Units"),
        "ETFX": ("XNAS", "Some Bull 2X ETF"),
        "WARW": ("XNAS", "Good Inc. Warrant"),
        "UNTU": ("XNAS", "Blank Check Corp. Unit"),
        "PREF": ("XNYS", "Bank Corp 5% Preferred Stock"),
        "ARCA": ("ARCX", "Gold Trust"),
    }
    assets = [{"symbol": s, "venue": v, "name": n} for s, (v, n) in names.items()]
    assert set(stock_universe(assets)) == {"GOOD", "ADR", "MLP"}


class Source:
    def __init__(self) -> None:
        self.calls: list[tuple[str, datetime, datetime]] = []
        self.fail = False
        self.minutes = {
            "UPUP": [
                bar(0, "1.00", "1.10", "1.00", "1.10", 50_000),
                bar(3, "1.10", "1.50", "1.10", "1.45", 90_000),
            ],
            "FLAT": [bar(0, "9.00", "9.00", "9.00", "9.00", 10**6)],
        }

    def list_assets(self) -> list[dict[str, str]]:
        return [
            {"symbol": s, "venue": "XNAS", "name": f"{s} Inc. Common Stock"} for s in self.minutes
        ]

    def market_bars(
        self,
        symbols: Sequence[str],
        timeframe: Any,
        start: datetime,
        end: datetime,
        adjustment: Any = "raw",
    ) -> dict[str, list[dict[str, Any]]]:
        self.calls.append((timeframe, start, end))
        if timeframe == "1Day":
            return {"UPUP": [daily("2026-12-29", "1.00")], "FLAT": [daily("2026-12-29", "9.00")]}
        if self.fail:
            raise ProviderUnavailableError("Alpaca did not answer in time")
        picked = {}
        for symbol in symbols:
            rows = [
                row
                for row in self.minutes[symbol]
                if start <= datetime.fromisoformat(row["t"].replace("Z", "+00:00")) <= end
            ]
            if rows:
                picked[symbol] = rows
        return picked


class Bench:
    def __init__(self, tmp_path: Path, shares: Any = None) -> None:
        self.now = OPEN
        self.source = Source()
        self.scans = PremarketScans(
            data_dir=lambda: tmp_path,
            source=lambda: self.source,
            clock=lambda: self.now,
            read_shares=shares,
        )
        self.runner = PremarketRunner(self.scans)
        app = FastAPI()
        register_premarket_routes(app, scans=self.scans, error_response=_error_response)
        self.client = TestClient(app)

    def read(self) -> dict[str, Any]:
        response = self.client.get("/v1/screening/premarket", params={"session_date": str(DAY)})
        assert response.status_code == 200
        document: dict[str, Any] = response.json()
        return document


def test_live_passes_keep_the_time_a_hit_was_found(tmp_path: Path) -> None:
    bench = Bench(tmp_path)
    bench.now = OPEN + timedelta(seconds=30)
    assert bench.runner.tick() is None  # no closed minute yet
    bench.now = OPEN + timedelta(minutes=2, seconds=20)
    assert bench.runner.tick() == {
        "status": "ok",
        "cutoff_utc": "2026-12-30T09:02:00.000Z",
        "hits": 0,
    }
    bench.now = OPEN + timedelta(minutes=6, seconds=20)
    bench.runner.tick()
    bench.now = OPEN + timedelta(minutes=30, seconds=20)
    bench.runner.tick()

    document = bench.read()
    (hit,) = document["hits"]
    assert hit["symbol"] == "UPUP"
    assert hit["first_pass_utc"] == "2026-12-30T09:04:00.000Z"
    assert hit["first_found_at_utc"] == "2026-12-30T09:06:20.000Z"
    assert hit["found_after_the_fact"] is False
    assert hit["in_last_scan"] is True
    assert hit["market_cap"]["within_limit"] is None
    assert document["scans"] == 3
    # The assets and daily bars are read once, and later passes read only the recent minutes.
    minute_calls = [call for call in bench.source.calls if call[0] == "1Min"]
    assert len([c for c in bench.source.calls if c[0] == "1Day"]) == 2
    assert minute_calls[-1][1] == OPEN  # 09:06 - 10 minutes, not before the open
    bench.now = OPEN + timedelta(minutes=31, seconds=20)
    bench.runner.tick()
    assert bench.source.calls[-1][1] == OPEN + timedelta(minutes=20)


def test_a_failed_pass_is_recorded_and_changes_no_hit(tmp_path: Path) -> None:
    bench = Bench(tmp_path)
    bench.now = OPEN + timedelta(minutes=6)
    bench.runner.tick()
    bench.source.fail = True
    bench.now = OPEN + timedelta(minutes=7)
    report = bench.runner.tick()
    assert report is not None and report["status"] == "error"
    document = bench.read()
    assert document["failed_scans"] == 1
    assert document["last_scan"]["status"] == "error"
    assert document["last_good_scan"]["cutoff_utc"] == "2026-12-30T09:06:00.000Z"
    assert [hit["in_last_scan"] for hit in document["hits"]] == [True]


def test_the_runner_stops_after_the_last_premarket_minute(tmp_path: Path) -> None:
    bench = Bench(tmp_path)
    bench.now = REGULAR + timedelta(seconds=20)
    report = bench.runner.tick()
    assert report is not None and report["cutoff_utc"] == "2026-12-30T14:30:00.000Z"
    assert bench.runner.tick() is None
    bench.now = datetime(2027, 1, 2, 12, 0, tzinfo=timezone.utc)  # a Saturday
    assert bench.runner.tick() is None


@pytest.mark.parametrize(("count", "within"), [("1000000", True), ("900000000", False)])
def test_market_cap_is_marked_not_dropped(tmp_path: Path, count: str, within: bool) -> None:
    shares = Shares(Decimal(count), OPEN, "toss")
    bench = Bench(tmp_path, lambda _symbol, _instrument: shares)
    bench.now = OPEN + timedelta(minutes=6)
    bench.runner.tick()
    (hit,) = bench.read()["hits"]
    assert hit["market_cap"]["within_limit"] is within


def test_a_past_session_is_scanned_on_request_and_marked(tmp_path: Path) -> None:
    def no_read(_symbol: str, _instrument: str) -> Shares | None:
        raise AssertionError("today's share count must not be used for a past session")

    bench = Bench(tmp_path, no_read)
    bench.now = datetime(2027, 1, 2, 3, 0, tzinfo=timezone.utc)
    assert bench.read()["last_scan"] is None
    response = bench.client.post("/v1/screening/premarket/scan", json={"session_date": str(DAY)})
    assert response.status_code == 200
    (hit,) = response.json()["hits"]
    assert hit["found_after_the_fact"] is True
    assert hit["market_cap"]["usd"] is None


def test_route_errors(tmp_path: Path) -> None:
    bench = Bench(tmp_path)
    url = "/v1/screening/premarket/scan"
    bench.now = OPEN - timedelta(hours=1)
    assert bench.client.post(url, json={"session_date": str(DAY)}).status_code == 422
    assert bench.client.post(url, json={"session_date": "2026-12-25"}).status_code == 422
    bench.now = OPEN + timedelta(minutes=6)
    bench.source.fail = True
    assert bench.client.post(url, json={"session_date": str(DAY)}).status_code == 502
    bench.source = None  # type: ignore[assignment]  # no Alpaca key
    assert bench.client.post(url, json={"session_date": "2026-12-29"}).status_code == 502


def test_runs_by_itself_only_with_alpaca(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SIW_MARKET_DATA_PROVIDER", raising=False)
    monkeypatch.delenv("SIW_PREMARKET_SCAN", raising=False)
    assert premarket_scan_enabled() is False
    monkeypatch.setenv("SIW_MARKET_DATA_PROVIDER", "alpaca")
    assert premarket_scan_enabled() is True
    monkeypatch.setenv("SIW_PREMARKET_SCAN", "0")
    assert premarket_scan_enabled() is False
