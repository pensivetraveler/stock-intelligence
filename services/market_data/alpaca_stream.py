"""Live 1m bars from Alpaca's SIP stream, for the last candle of the app's charts (ADR 0063).

One upstream connection for the whole app (Alpaca limits stream connections per account),
opened only while some `/v1/realtime?source=alpaca` client wants a symbol. Protocol
(docs.alpaca.markets, "Real-time stock pricing data"):

- `wss://stream.data.alpaca.markets/v2/sip`; the server first sends
  `[{"T":"success","msg":"connected"}]`, then `{"action":"auth","key":…,"secret":…}` is
  answered with `authenticated` or `{"T":"error","code":…}`;
- `{"action":"subscribe"|"unsubscribe","trades":[…],"bars":[…],"updatedBars":[…]}` is
  answered with the full `{"T":"subscription",…}` list;
- data comes in arrays: trades `t` (`S`, `p`, `s`, `t`), minute bars `b` just after each
  minute ends, and updated bars `u` when late trades amend a minute already sent.

Each relayed `live_bar` is a display aid, never a stored bar:

- `forming`: the current minute built here from trades. Every trade counts (the trade
  condition rules the official bar applies are not reproduced), so its high and low are
  approximate. A minute is only built when this subscription saw it from its first
  second, so a forming bar never silently lacks the trades before a (re)connect;
- `closed`: Alpaca's own minute bar (`b`), replaced by `u` if it comes. It is still
  provisional against REST (ADR 0012 finality).

Nothing here writes to the bar cache or the tick store: the canonical 1m bars stay the
REST bars (`/v2/stocks/bars`). Broker trades (Toss, Meritz) never enter this relay.
The key is the first enabled Alpaca key in the key store; it is sent to Alpaca only and
never logged, echoed or put in an event.
"""

from __future__ import annotations

import asyncio
import json
import logging
import random
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any

from services.market_data.toss_stream import Client, Connect, _event, default_connect

LOG = logging.getLogger(__name__)
URL = "wss://stream.data.alpaca.markets/v2/sip"
SOURCE_ID = "alpaca-sip-stream"
FEED = "sip"
# Visible charts only; a multi-chart layout shows a handful.
MAX_SYMBOLS = 10
# Forming bars are relayed at most this often per symbol (SPY alone prints ~20 trades/s).
FORMING_SECONDS = 0.5
MAX_RETRY_SECONDS = 60.0
# Errors retrying cannot fix: not authenticated, auth failed, insufficient subscription.
FATAL_CODES = frozenset({401, 402, 409})
# Connection limit exceeded: another program (e.g. `siw-collector watch-halts`) holds the
# account's stream. The app yields and tries again slowly.
CONNECTION_LIMIT = 406
FATAL_COOLDOWN_SECONDS = 600.0


class StreamError(Exception):
    def __init__(self, code: int | None, message: str) -> None:
        super().__init__(f"{code}: {message}" if code is not None else message)
        self.code = code


@dataclass
class _Bar:
    start: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    trades: int

    def add(self, price: Decimal, size: Decimal) -> None:
        self.high = max(self.high, price)
        self.low = min(self.low, price)
        self.close = price
        self.volume += size
        self.trades += 1


def _utc_text(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _received_text(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _parse_time(value: object) -> datetime | None:
    """Alpaca's RFC 3339 timestamps carry nanoseconds; seconds are enough here."""
    text = str(value or "").strip()
    if not text.endswith("Z") or "T" not in text:
        return None
    base, _, fraction = text[:-1].partition(".")
    try:
        moment = datetime.fromisoformat(base).replace(tzinfo=timezone.utc)
    except ValueError:
        return None
    if fraction and fraction.isdigit():
        moment += timedelta(microseconds=int(fraction[:6].ljust(6, "0")))
    return moment


def _minute(moment: datetime) -> datetime:
    return moment.replace(second=0, microsecond=0)


def _decimal(value: object) -> Decimal | None:
    try:
        number = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return number if number.is_finite() and number >= 0 else None


def _text(value: Decimal) -> str:
    return format(value.normalize() if value == value.to_integral() else value, "f")


class AlpacaRealtimeHub:
    """The client interface of the Toss and Meritz hubs, for `/v1/realtime?source=alpaca`."""

    def __init__(
        self,
        keys: Callable[[], tuple[str, str] | None],
        *,
        instrument_for: Callable[[str, str], str | None],
        connect: Connect = default_connect,
        now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
        url: str = URL,
        monotonic: Callable[[], float] | None = None,
    ) -> None:
        self._keys = keys
        self._instrument_for = instrument_for
        self._connect = connect
        self._now = now
        self._url = url
        self._monotonic = monotonic or (lambda: asyncio.get_running_loop().time())
        self._clients: set[Client] = set()
        self._task: asyncio.Task[None] | None = None
        self._resubscribe = asyncio.Event()
        self._fatal_until = 0.0
        self.connected = False
        # Per connection: when each symbol's subscription was confirmed, the minute being
        # formed from trades, and which forming bars changed since the last relay.
        self._since: dict[str, datetime] = {}
        self._forming: dict[str, _Bar] = {}
        self._dirty: set[str] = set()

    # --- clients -------------------------------------------------------------------

    def add_client(self, symbols: frozenset[str]) -> Client:
        client = Client(symbols)
        self._clients.add(client)
        client.put(self._status(self.connected, None))
        self._wake()
        return client

    def update_client(self, client: Client, symbols: frozenset[str]) -> None:
        client.symbols = symbols
        self._wake()

    def remove_client(self, client: Client) -> None:
        self._clients.discard(client)
        self._resubscribe.set()

    async def stopped(self) -> None:
        if self._task is not None:
            await self._task

    def _wanted(self) -> list[str]:
        merged = sorted({symbol for client in self._clients for symbol in client.symbols})
        return merged[:MAX_SYMBOLS]

    def _wake(self) -> None:
        """Runs only while some client wants a symbol, so an idle app holds no stream."""
        self._resubscribe.set()
        if self._wanted() and (self._task is None or self._task.done()):
            self._task = asyncio.create_task(self._run())

    def _broadcast(self, event: dict[str, Any], symbol: str | None = None) -> None:
        for client in list(self._clients):
            if symbol is None or symbol in client.symbols:
                client.put(event)

    def _status(self, connected: bool, detail: str | None, **extra: Any) -> dict[str, Any]:
        return _event(
            "status",
            connected=connected,
            detail=detail,
            subscribed=extra.get("subscribed", []),
            rejected=extra.get("rejected", []),
        )

    # --- connection loop -------------------------------------------------------------

    async def _run(self) -> None:
        attempt = 0
        while self._wanted():
            if self._monotonic() < self._fatal_until:
                self._broadcast(self._status(False, "alpaca stream refused this key; retry later"))
                return
            try:
                keys = self._keys()
            except Exception as exc:  # the keychain entry is missing or unreadable
                self._broadcast(self._status(False, f"Alpaca key: {type(exc).__name__}"))
                return
            if keys is None:
                self._broadcast(self._status(False, "no enabled Alpaca key"))
                return
            delay: float | None = None
            try:
                await self._serve(*keys)
                attempt = 0
            except asyncio.CancelledError:
                raise
            except StreamError as exc:
                LOG.info("Alpaca stream refused: %s", exc.code)
                if exc.code in FATAL_CODES:
                    self._fatal_until = self._monotonic() + FATAL_COOLDOWN_SECONDS
                    self._reset(False, f"alpaca {exc}"[:160])
                    return
                if exc.code == CONNECTION_LIMIT:
                    delay = MAX_RETRY_SECONDS
                    self._reset(
                        False, "alpaca connection limit: another program uses this account's stream"
                    )
                else:
                    self._reset(False, f"alpaca {exc}"[:160])
            except Exception as exc:  # network or protocol: retry with backoff
                LOG.info("Alpaca stream connection ended: %s", type(exc).__name__)
                self._reset(False, f"{type(exc).__name__}: {str(exc)[:160]}")
            else:
                self._reset(False, None)
            if not self._wanted():
                break
            if delay is None:
                delay = min(MAX_RETRY_SECONDS, 2.0**attempt) * (0.5 + random.random() / 2)
                attempt += 1
            await asyncio.sleep(delay)

    def _reset(self, connected: bool, detail: str | None) -> None:
        """After a connection ends nothing formed in it is trusted: a minute is built again
        only from the first full minute of the next subscription."""
        self.connected = connected
        self._since.clear()
        self._forming.clear()
        self._dirty.clear()
        if detail is not None:
            self._broadcast(self._status(connected, detail))

    async def _serve(self, key_id: str, secret_key: str) -> None:
        connection = await self._connect(self._url, {})
        try:
            await self._expect(connection, "connected")
            await connection.send(
                json.dumps({"action": "auth", "key": key_id, "secret": secret_key})
            )
            await self._expect(connection, "authenticated")
            self.connected = True
            tasks = [
                asyncio.create_task(self._subscribe_loop(connection)),
                asyncio.create_task(self._forming_loop()),
            ]
            try:
                while self._wanted():
                    self._dispatch(await connection.recv())
            finally:
                for task in tasks:
                    task.cancel()
        finally:
            await connection.close()

    async def _expect(self, connection: Any, message: str) -> None:
        reply = await asyncio.wait_for(connection.recv(), timeout=20)
        for item in self._items(reply):
            if item.get("T") == "error":
                code = item.get("code")
                raise StreamError(
                    int(code) if isinstance(code, int) else None, str(item.get("msg"))
                )
            if item.get("T") == "success" and item.get("msg") == message:
                return
        raise StreamError(None, f"expected {message}")

    async def _subscribe_loop(self, connection: Any) -> None:
        active: set[str] = set()
        self._resubscribe.set()
        while True:
            await self._resubscribe.wait()
            self._resubscribe.clear()
            wanted = set(self._wanted())
            removed, added = sorted(active - wanted), sorted(wanted - active)
            if removed:
                await connection.send(self._message("unsubscribe", removed))
                for symbol in removed:
                    self._since.pop(symbol, None)
                    self._forming.pop(symbol, None)
            if added:
                await connection.send(self._message("subscribe", added))
            active = wanted
            if not removed and not added:
                self._broadcast(self._status(True, None, subscribed=sorted(active)))

    @staticmethod
    def _message(action: str, symbols: list[str]) -> str:
        return json.dumps(
            {"action": action, "trades": symbols, "bars": symbols, "updatedBars": symbols}
        )

    async def _forming_loop(self) -> None:
        while True:
            await asyncio.sleep(FORMING_SECONDS)
            for symbol in sorted(self._dirty):
                bar = self._forming.get(symbol)
                if bar is not None:
                    self._relay(symbol, bar, "forming", "trades")
            self._dirty.clear()

    # --- frames -------------------------------------------------------------------

    @staticmethod
    def _items(message: str) -> list[dict[str, Any]]:
        try:
            frame = json.loads(message, parse_float=Decimal)
        except ValueError:
            return []
        items = frame if isinstance(frame, list) else [frame]
        return [item for item in items if isinstance(item, dict)]

    def _dispatch(self, message: str) -> None:
        for item in self._items(message):
            kind = item.get("T")
            if kind == "t":
                self._trade(item)
            elif kind in ("b", "u"):
                self._minute_bar(item, "bar" if kind == "b" else "updated_bar")
            elif kind == "subscription":
                self._subscribed(item)
            elif kind == "error":
                code = item.get("code")
                self._broadcast(
                    self._status(self.connected, f"alpaca {code}: {item.get('msg')}"[:160])
                )

    def _subscribed(self, item: dict[str, Any]) -> None:
        listed = item.get("bars")
        confirmed = {str(s).upper() for s in listed} if isinstance(listed, list) else set()
        now = self._now()
        for symbol in confirmed:
            # Trades start arriving only now: the current minute is incomplete.
            self._since.setdefault(symbol, now)
        for symbol in list(self._since):
            if symbol not in confirmed:
                self._since.pop(symbol)
        # Asked for but not streamed: over MAX_SYMBOLS, or refused by Alpaca.
        asked = {symbol for client in self._clients for symbol in client.symbols}
        self._broadcast(
            self._status(
                True,
                None,
                subscribed=sorted(confirmed),
                rejected=sorted(asked - confirmed)[:100],
            )
        )

    def _trade(self, item: dict[str, Any]) -> None:
        symbol = str(item.get("S") or "").upper()
        since = self._since.get(symbol)
        at = _parse_time(item.get("t"))
        price, size = _decimal(item.get("p")), _decimal(item.get("s"))
        if since is None or at is None or price is None or size is None or price == 0:
            return
        minute = _minute(at)
        if minute < since:
            return  # this minute began before the subscription saw it
        current = self._forming.get(symbol)
        if current is None or minute > current.start:
            self._forming[symbol] = _Bar(minute, price, price, price, price, size, 1)
        elif minute == current.start:
            current.add(price, size)
        else:
            return  # a late trade for a closed minute: Alpaca's `u` bar carries it
        self._dirty.add(symbol)

    def _minute_bar(self, item: dict[str, Any], origin: str) -> None:
        symbol = str(item.get("S") or "").upper()
        start = _parse_time(item.get("t"))
        values = [_decimal(item.get(name)) for name in ("o", "h", "l", "c", "v")]
        if symbol not in self._since or start is None or any(v is None for v in values):
            return
        o, h, low, c, v = (value for value in values if value is not None)
        if not (low <= min(o, c) and h >= max(o, c)):
            return  # never relay a bar that breaks the OHLC contract
        trades = item.get("n")
        bar = _Bar(start, o, h, low, c, v, trades if isinstance(trades, int) else 0)
        forming = self._forming.get(symbol)
        if forming is not None and forming.start <= start:
            self._forming.pop(symbol)
            self._dirty.discard(symbol)
        self._relay(symbol, bar, "closed", origin)

    def _relay(self, symbol: str, bar: _Bar, state: str, origin: str) -> None:
        since = self._since.get(symbol)
        if since is None:
            return
        self._broadcast(
            _event(
                "live_bar",
                source_id=SOURCE_ID,
                feed=FEED,
                symbol=symbol,
                instrument_id=self._instrument_for(symbol, "USD"),
                timeframe="1m",
                interval_start_utc=_utc_text(bar.start),
                interval_end_utc=_utc_text(bar.start + timedelta(minutes=1)),
                open=_text(bar.open),
                high=_text(bar.high),
                low=_text(bar.low),
                close=_text(bar.close),
                volume=_text(bar.volume),
                trade_count=bar.trades,
                state=state,
                origin=origin,
                stream_since_utc=_received_text(since),
                received_at_utc=_received_text(self._now()),
            ),
            symbol,
        )
