"""Stage 5 levels and stage 6 script routes (ADR 0057 §5·§6)."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from packages.contracts.validator import validate_document
from services.api.main import _error_response
from services.api.screening_flow_routes import no_halts
from services.api.screening_script_routes import register_screening_script_routes
from services.market_data.broker_common import instrument_listing
from services.market_data.provider import BarsQuery, BarsResult
from services.screening.store import ScreeningStore
from tests.screening.test_screening import WINDOW


def _utc(moment: datetime) -> str:
    return moment.isoformat().replace("+00:00", "Z")


def _get_bars(query: BarsQuery) -> BarsResult:
    """Busy $5 minutes swinging 2%: liquid and volatile, so stage 3 is eligible."""
    bars: list[dict[str, Any]] = []
    minute = query.start_utc
    while minute + timedelta(minutes=1) <= query.end_utc:
        index = len(bars)
        up = index % 2 == 0
        bars.append(
            {
                "interval_start_utc": _utc(minute),
                "open": "5.00" if up else "5.10",
                "high": "5.12" if index < 30 else "5.20",
                "low": "4.98",
                "close": "5.10" if up else "5.00",
                "volume": "5000",
                "volume_unit": "shares",
                "is_final": True,
            }
        )
        minute += timedelta(minutes=1)
    return BarsResult(tuple(bars), {"source_id": "fixture", "missing_intervals": []})


class Clock:
    def __init__(self, now: datetime) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now


def _off_exchange(screening: ScreeningStore, created: datetime, *bins: tuple[str, str]) -> None:
    screening.add_check(
        {
            "session_date": WINDOW.session_date.isoformat(),
            "symbol": "MINE",
            "check": "off_exchange",
            "status": "ok",
            "cutoff_utc": _utc(created),
            "created_at_utc": _utc(created),
            "result": {
                "data_until_utc": _utc(created),
                "levels": [
                    {"price_low": low, "price_high": high, "share_pct": "10"} for low, high in bins
                ],
            },
        }
    )


@pytest.fixture
def setup(tmp_path: Path) -> Iterator[tuple[TestClient, ScreeningStore, Clock]]:
    clock = Clock(WINDOW.pre_open_utc + timedelta(minutes=45, seconds=30))
    screening = ScreeningStore(tmp_path / "screening.sqlite3", clock)
    screening.add_manual(WINDOW.session_date, "MINE")
    screening.add_manual(WINDOW.session_date, "NOPE")
    app = FastAPI()
    register_screening_script_routes(
        app,
        store=lambda: screening,
        data_dir=lambda: tmp_path,
        listing_for=lambda symbol: (
            None if symbol == "NOPE" else instrument_listing(symbol, "XNAS", "test", "r1", "test")
        ),
        get_bars=lambda: _get_bars,
        error_response=_error_response,
        clock=clock,
        halts=no_halts,
    )
    with TestClient(app) as client:
        yield client, screening, clock
    screening.close()


DAY = WINDOW.session_date.isoformat()


def test_levels_of_one_candidate(setup: tuple[TestClient, ScreeningStore, Clock]) -> None:
    client, screening, clock = setup
    _off_exchange(screening, WINDOW.pre_open_utc + timedelta(minutes=5), ("4.80", "4.90"))
    response = client.get("/v1/screening/levels", params={"symbol": "MINE", "session_date": DAY})
    assert response.status_code == 200, response.text
    document = response.json()
    validate_document(document)
    assert document["status"] == "ok"
    # No news check: stage 2 passes as unconfirmed with the conservative strategy.
    assert document["stage2"]["strategy"] == "conservative"
    assert document["stage4"]["off_exchange_check_id"] is not None
    levels = document["levels"]
    assert levels["as_of_utc"] == document["as_of_utc"]
    assert levels["frames"]["pullback"]["buy"]["price"] == "4.87"
    assert levels["frames"]["breakout"]["state"] == "set"
    unsupported = client.get("/v1/screening/levels", params={"symbol": "NOPE"}).json()
    validate_document(unsupported)
    assert unsupported["status"] == "unsupported" and unsupported["levels"] is None


def test_levels_leave_out_what_came_after_as_of(
    setup: tuple[TestClient, ScreeningStore, Clock],
) -> None:
    client, screening, _clock = setup
    _off_exchange(screening, WINDOW.pre_open_utc + timedelta(minutes=40), ("4.80", "4.90"))
    as_of = WINDOW.pre_open_utc + timedelta(minutes=20)
    document = client.get(
        "/v1/screening/levels",
        params={"symbol": "MINE", "session_date": DAY, "as_of": _utc(as_of)},
    ).json()
    validate_document(document)
    levels = document["levels"]
    assert document["as_of_utc"] == _utc(as_of)
    assert document["stage4"]["off_exchange_check_id"] is None  # made after as_of
    assert levels["frames"]["pullback"]["state"] == "none"
    assert levels["market"]["bars_used"] == 20
    naive = client.get(
        "/v1/screening/levels", params={"symbol": "MINE", "as_of": "2026-11-09T10:00:00"}
    )
    assert naive.status_code == 422


def test_scripts_are_stored_as_revisions(
    setup: tuple[TestClient, ScreeningStore, Clock],
) -> None:
    client, screening, clock = setup
    _off_exchange(screening, WINDOW.pre_open_utc + timedelta(minutes=5), ("4.80", "4.90"))
    first = client.get("/v1/screening/script", params={"session_date": DAY}).json()
    validate_document(first)
    assert first["refreshed"] is True
    assert [s["symbol"] for s in first["scripts"]] == ["MINE"]
    assert first["skipped"] == [
        {
            "symbol": "NOPE",
            "status": "unsupported",
            "reason": "NOPE is not in the app's symbol list",
        }
    ]
    script = first["scripts"][0]
    assert script["revision"] == 1 and script["new_buys"]["allowed"] is True
    assert script["entries"]["pullback"]["limit_price"] == "4.87"
    # A minute later nothing the runner acts on changed: no new revision.
    clock.now += timedelta(minutes=1)
    again = client.get("/v1/screening/script", params={"session_date": DAY}).json()
    assert again["scripts"][0]["script_id"] == script["script_id"]
    # A new check D moves the pullback: revision 2 points at revision 1.
    _off_exchange(screening, clock.now, ("4.60", "4.70"))
    clock.now += timedelta(minutes=1)
    moved = client.get(
        "/v1/screening/script", params={"session_date": DAY, "symbol": "MINE"}
    ).json()
    validate_document(moved)
    latest = moved["scripts"][0]
    assert latest["revision"] == 2
    assert latest["previous_script_id"] == script["script_id"]
    assert latest["entries"]["pullback"]["limit_price"] == "4.67"
    assert latest["entries"]["pullback"]["entry_id"] == script["entries"]["pullback"]["entry_id"]
    history = client.get(
        "/v1/screening/script/revisions", params={"session_date": DAY, "symbol": "MINE"}
    ).json()
    validate_document(history)
    assert [s["revision"] for s in history["scripts"]] == [1, 2]
    assert history["scripts"][0]["entries"]["pullback"]["limit_price"] == "4.87"
    # After the session only the stored revisions are returned.
    clock.now = WINDOW.post_close_utc + timedelta(hours=2)
    _off_exchange(screening, clock.now, ("4.40", "4.50"))
    late = client.get("/v1/screening/script", params={"session_date": DAY}).json()
    validate_document(late)
    assert late["refreshed"] is False and late["scripts"][0]["revision"] == 2


def test_storage_is_unset(tmp_path: Path) -> None:
    app = FastAPI()
    register_screening_script_routes(
        app,
        store=lambda: None,
        data_dir=lambda: None,
        listing_for=lambda symbol: None,
        get_bars=lambda: _get_bars,
        error_response=_error_response,
        clock=lambda: WINDOW.pre_open_utc,
    )
    with TestClient(app) as client:
        assert client.get("/v1/screening/script").status_code == 503
        assert client.get("/v1/screening/levels", params={"symbol": "MINE"}).status_code == 503
