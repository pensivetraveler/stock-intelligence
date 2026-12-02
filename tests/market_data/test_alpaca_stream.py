"""Live 1m bars from Alpaca's SIP stream (ADR 0063), with a fake connection (no network).

Frames follow Alpaca's documented stream messages; the auth and subscription replies were
also seen live on 2026-12-02 (SPY, feed sip).
"""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from packages.contracts.validator import validate_document
from services.api.main import create_app
from services.market_data import alpaca_stream
from services.market_data.alpaca_stream import AlpacaRealtimeHub
from services.market_data.fake import FakeMarketDataProvider
from services.market_data.tick_store import TickStore

SUBSCRIBED_AT = datetime(2026, 12, 2, 15, 30, 20, tzinfo=timezone.utc)
KEYS = ("stream-key-id", "test-secret-not-real")


class FakeConnection:
    """Answers `connected`, the auth and every (un)subscribe like Alpaca does."""

    def __init__(self, auth_reply: dict[str, Any] | None = None) -> None:
        self.sent: list[dict[str, Any]] = []
        self.incoming: asyncio.Queue[str] = asyncio.Queue()
        self.closed = False
        self.subscribed: set[str] = set()
        self.incoming.put_nowait(json.dumps([{"T": "success", "msg": "connected"}]))
        self._auth_reply = auth_reply or {"T": "success", "msg": "authenticated"}

    async def send(self, message: str) -> None:
        payload = json.loads(message)
        self.sent.append(payload)
        if payload["action"] == "auth":
            await self.incoming.put(json.dumps([self._auth_reply]))
            return
        if payload["action"] == "subscribe":
            self.subscribed |= set(payload["bars"])
        else:
            self.subscribed -= set(payload["bars"])
        listed = sorted(self.subscribed)
        await self.incoming.put(
            json.dumps(
                [
                    {
                        "T": "subscription",
                        "trades": listed,
                        "quotes": [],
                        "bars": listed,
                        "updatedBars": listed,
                    }
                ]
            )
        )

    async def recv(self) -> str:
        return await self.incoming.get()

    async def close(self) -> None:
        self.closed = True


def instrument_for(symbol: str, currency: str) -> str | None:
    return {"SPY": "us:spy:arcx:2026", "AAPL": "us:aapl:xnas:2026"}.get(symbol)


def trade(symbol: str, at: str, price: float, size: int) -> dict[str, Any]:
    return {"T": "t", "S": symbol, "i": 1, "x": "V", "p": price, "s": size, "c": ["@"], "t": at}


def minute_bar(kind: str, symbol: str, at: str, o: float, h: float, low: float, c: float, v: int):
    return {"T": kind, "S": symbol, "o": o, "h": h, "l": low, "c": c, "v": v, "t": at, "n": 3}


async def until(client: Any, wanted: int, kind: str = "live_bar") -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    while len([e for e in events if e["event"] == kind]) < wanted:
        events.append(await asyncio.wait_for(client.queue.get(), 2))
    return events


@pytest.fixture(autouse=True)
def fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(alpaca_stream, "FORMING_SECONDS", 0.01)


def test_hub_authenticates_subscribes_visible_symbols_and_relays_forming_then_closed() -> None:
    connection = FakeConnection()
    clock = [SUBSCRIBED_AT]

    async def connect(url: str, headers: dict[str, str]) -> FakeConnection:
        assert url == "wss://stream.data.alpaca.markets/v2/sip"
        assert headers == {}  # the key goes in the auth message, never a header or URL
        return connection

    async def scenario() -> list[dict[str, Any]]:
        hub = AlpacaRealtimeHub(
            lambda: KEYS, instrument_for=instrument_for, connect=connect, now=lambda: clock[0]
        )
        client = hub.add_client(frozenset())
        await asyncio.sleep(0.01)
        assert connection.sent == []  # no symbol, no upstream stream
        hub.update_client(client, frozenset({"SPY"}))
        await until(client, 1, "status")
        while not connection.subscribed:
            await asyncio.sleep(0.005)
        await asyncio.sleep(0.01)
        # 15:30 began before the subscription (15:30:20): its trades build nothing.
        await connection.incoming.put(
            json.dumps([trade("SPY", "2026-12-02T15:30:40.1Z", 600.1, 5)])
        )
        await connection.incoming.put(
            json.dumps(
                [
                    trade("SPY", "2026-12-02T15:31:00.123456789Z", 600.25, 100),
                    trade("SPY", "2026-12-02T15:31:10Z", 600.75, 50),
                    trade("SPY", "2026-12-02T15:31:30Z", 600.05, 10),
                ]
            )
        )
        events = await until(client, 1)
        # Alpaca's own bar for 15:30 is complete, so it is relayed although 15:30 was
        # not formed here; then 15:31 closes and a late trade amends it.
        await connection.incoming.put(
            json.dumps(
                [minute_bar("b", "SPY", "2026-12-02T15:30:00Z", 600, 600.2, 599.9, 600.1, 900)]
            )
        )
        await connection.incoming.put(
            json.dumps(
                [minute_bar("b", "SPY", "2026-12-02T15:31:00Z", 600.25, 600.8, 600, 600.05, 160)]
            )
        )
        await connection.incoming.put(
            json.dumps(
                [minute_bar("u", "SPY", "2026-12-02T15:31:00Z", 600.25, 600.8, 600, 600.05, 170)]
            )
        )
        events += await until(client, 3)
        hub.remove_client(client)
        await connection.incoming.put("[]")
        await asyncio.wait_for(hub.stopped(), 2)
        return events

    events = asyncio.run(scenario())
    auth = connection.sent[0]
    assert auth == {"action": "auth", "key": "stream-key-id", "secret": "test-secret-not-real"}
    assert connection.sent[1] == {
        "action": "subscribe",
        "trades": ["SPY"],
        "bars": ["SPY"],
        "updatedBars": ["SPY"],
    }
    assert connection.closed
    bars = [e for e in events if e["event"] == "live_bar"]
    for event in events:
        validate_document(event)
        assert "test-secret-not-real" not in json.dumps(event)
    forming = bars[0]
    assert (forming["state"], forming["origin"], forming["interval_start_utc"]) == (
        "forming",
        "trades",
        "2026-12-02T15:31:00Z",
    )
    assert (forming["open"], forming["high"], forming["low"], forming["close"]) == (
        "600.25",
        "600.75",
        "600.05",
        "600.05",
    )
    assert (forming["volume"], forming["trade_count"]) == ("160", 3)
    assert forming["source_id"] == "alpaca-sip-stream"
    assert forming["instrument_id"] == "us:spy:arcx:2026"
    assert forming["stream_since_utc"] == "2026-12-02T15:30:20.000Z"
    closed = bars[1:]
    assert [(e["interval_start_utc"], e["state"], e["origin"], e["volume"]) for e in closed] == [
        ("2026-12-02T15:30:00Z", "closed", "bar", "900"),
        ("2026-12-02T15:31:00Z", "closed", "bar", "160"),
        ("2026-12-02T15:31:00Z", "closed", "updated_bar", "170"),
    ]


def test_symbols_are_capped_and_the_rest_reported_as_rejected() -> None:
    connection = FakeConnection()
    wanted = frozenset(f"S{n:02d}" for n in range(12))

    async def connect(url: str, headers: dict[str, str]) -> FakeConnection:
        return connection

    async def scenario() -> list[dict[str, Any]]:
        hub = AlpacaRealtimeHub(
            lambda: KEYS, instrument_for=instrument_for, connect=connect, now=lambda: SUBSCRIBED_AT
        )
        client = hub.add_client(wanted)
        events = []
        while not any(e["event"] == "status" and e["subscribed"] for e in events):
            events.append(await asyncio.wait_for(client.queue.get(), 2))
        hub.remove_client(client)
        await connection.incoming.put("[]")
        await asyncio.wait_for(hub.stopped(), 2)
        return events

    events = asyncio.run(scenario())
    assert connection.sent[1]["bars"] == sorted(wanted)[: alpaca_stream.MAX_SYMBOLS]
    status = next(e for e in events if e["event"] == "status" and e["subscribed"])
    assert status["rejected"] == ["S10", "S11"]


def test_failed_auth_is_not_retried_and_says_why_without_the_key() -> None:
    connections: list[FakeConnection] = []

    async def connect(url: str, headers: dict[str, str]) -> FakeConnection:
        connections.append(FakeConnection({"T": "error", "code": 402, "msg": "auth failed"}))
        return connections[-1]

    async def scenario() -> list[dict[str, Any]]:
        hub = AlpacaRealtimeHub(
            lambda: KEYS, instrument_for=instrument_for, connect=connect, now=lambda: SUBSCRIBED_AT
        )
        client = hub.add_client(frozenset({"SPY"}))
        await asyncio.wait_for(hub.stopped(), 2)
        # The UI resending its symbols does not hammer Alpaca during the cool-down.
        hub.update_client(client, frozenset({"SPY", "AAPL"}))
        await asyncio.wait_for(hub.stopped(), 2)
        return [client.queue.get_nowait() for _ in range(client.queue.qsize())]

    events = asyncio.run(scenario())
    assert len(connections) == 1
    details = [e["detail"] for e in events if e["event"] == "status" and e["detail"]]
    assert any("402" in detail for detail in details)
    assert all("test-secret-not-real" not in detail for detail in details)


def test_connection_limit_yields_and_retries_slowly(monkeypatch: pytest.MonkeyPatch) -> None:
    slept: list[float] = []
    connections: list[FakeConnection] = []

    async def connect(url: str, headers: dict[str, str]) -> FakeConnection:
        reply = {"T": "error", "code": 406, "msg": "connection limit exceeded"}
        connections.append(FakeConnection(reply if not connections else None))
        return connections[-1]

    real_sleep = asyncio.sleep

    async def fake_sleep(seconds: float) -> None:
        if seconds >= 1:
            slept.append(seconds)
            seconds = 0
        await real_sleep(seconds)

    monkeypatch.setattr(alpaca_stream.asyncio, "sleep", fake_sleep)

    async def scenario() -> list[dict[str, Any]]:
        hub = AlpacaRealtimeHub(
            lambda: KEYS, instrument_for=instrument_for, connect=connect, now=lambda: SUBSCRIBED_AT
        )
        client = hub.add_client(frozenset({"SPY"}))
        events = []
        while not any(e["event"] == "status" and e["subscribed"] for e in events):
            events.append(await asyncio.wait_for(client.queue.get(), 2))
        hub.remove_client(client)
        await connections[-1].incoming.put("[]")
        await asyncio.wait_for(hub.stopped(), 2)
        return events

    events = asyncio.run(scenario())
    assert slept == [alpaca_stream.MAX_RETRY_SECONDS]
    assert any(
        e["event"] == "status" and e["detail"] and "connection limit" in e["detail"] for e in events
    )


def test_a_reconnect_drops_the_forming_minute_and_restarts_stream_since() -> None:
    connections: list[FakeConnection] = []
    clock = [SUBSCRIBED_AT]

    async def connect(url: str, headers: dict[str, str]) -> FakeConnection:
        connections.append(FakeConnection())
        return connections[-1]

    async def scenario() -> list[dict[str, Any]]:
        hub = AlpacaRealtimeHub(
            lambda: KEYS, instrument_for=instrument_for, connect=connect, now=lambda: clock[0]
        )
        client = hub.add_client(frozenset({"SPY"}))
        while not (connections and connections[0].subscribed):
            await asyncio.sleep(0.005)
        await asyncio.sleep(0.01)
        await connections[0].incoming.put(
            json.dumps([trade("SPY", "2026-12-02T15:31:05Z", 600, 1)])
        )
        events = await until(client, 1)

        async def broken() -> str:
            raise ConnectionError("dropped")

        clock[0] = SUBSCRIBED_AT + timedelta(minutes=1, seconds=10)  # 15:31:30
        connections[0].recv = broken  # type: ignore[method-assign]
        await connections[0].incoming.put("[]")
        while len(connections) < 2 or not connections[1].subscribed:
            await asyncio.sleep(0.005)
        await asyncio.sleep(0.01)
        # 15:31 was cut by the reconnect: its trades build nothing on the new connection.
        await connections[1].incoming.put(
            json.dumps([trade("SPY", "2026-12-02T15:31:40Z", 601, 1)])
        )
        await connections[1].incoming.put(
            json.dumps([trade("SPY", "2026-12-02T15:32:01Z", 602, 2)])
        )
        events += await until(client, 1)
        hub.remove_client(client)
        await connections[1].incoming.put("[]")
        await asyncio.wait_for(hub.stopped(), 5)
        return events

    events = asyncio.run(scenario())
    bars = [e for e in events if e["event"] == "live_bar"]
    assert [(e["interval_start_utc"], e["close"]) for e in bars] == [
        ("2026-12-02T15:31:00Z", "600"),
        ("2026-12-02T15:32:00Z", "602"),
    ]
    assert bars[1]["stream_since_utc"] == "2026-12-02T15:31:30.000Z"
    assert any(e["event"] == "status" and not e["connected"] for e in events)


def test_endpoint_relays_alpaca_bars_apart_and_stores_nothing(tmp_path: Path) -> None:
    connection = FakeConnection()
    ticks = TickStore(tmp_path)

    async def connect(url: str, headers: dict[str, str]) -> FakeConnection:
        return connection if url.endswith("/v2/sip") else FakeConnection()

    app = create_app(
        FakeMarketDataProvider.from_path(),
        tick_store=ticks,
        realtime_connect=connect,
        alpaca_stream_keys=lambda: KEYS,
        toss_session=lambda: None,
        meritz_session=lambda: None,
    )
    with (
        TestClient(app) as client,
        client.websocket_connect("/v1/realtime?source=alpaca") as socket,
    ):
        first = socket.receive_json()
        assert first["event"] == "status"
        socket.send_json({"symbols": ["SPY"]})
        status = socket.receive_json()
        while not status.get("subscribed"):
            status = socket.receive_json()
        assert status["subscribed"] == ["SPY"]
        connection.incoming.put_nowait(
            json.dumps([minute_bar("b", "SPY", "2026-12-02T15:31:00Z", 600, 601, 599, 600.5, 1000)])
        )
        event = socket.receive_json()
        while event["event"] != "live_bar":
            event = socket.receive_json()
        validate_document(event)
        assert (event["source_id"], event["state"], event["close"]) == (
            "alpaca-sip-stream",
            "closed",
            "600.5",
        )
    # Display only: not a tick and not a stored bar.
    assert ticks.flush() == 0
    assert list(tmp_path.rglob("*")) == []
