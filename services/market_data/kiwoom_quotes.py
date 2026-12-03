"""Kiwoom US quote snapshots (read-only): usa20100 (현재가 종목정보) and usa20101 (10호가).

POST /api/us/mrkcond with api-id usa20100 answers one ticker's current price, open, high,
low, previous close, cumulative volume (`acc_trde_qty`), share count and market cap
(`mac`, thousand USD) as Kiwoom sees them. The condition watch asks it the moment a
ticker enters a condition, so the values Kiwoom's condition engine worked from can be
compared with other feeds (ADR 0055, mondash #393). Values are kept as Kiwoom sent them:
the spec does not say which sessions `acc_trde_qty` counts, which is what is being found
out. Live check, 2026-11-28 (user's key, through kwcli): SDA answered every field above.

usa20101 answers ten ask and ten bid levels with their sizes; `market_quote` turns it into
the Live quote panel's `market_quote` document. The reply has no trade time (`bid_tm` is the
book's HH:mm in a zone the spec does not name), so there is no last price, no trades, and the
book's time is when this API read it.

Only the token and these two api-ids can be called: no order endpoint is reachable.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Literal

import httpx

from packages.contracts.validator import validate_document
from services.market_data.broker_common import AllowlistedClient
from services.market_data.instruments import parse_instrument
from services.market_data.kiwoom import EXCHANGE_CODES as MIC_TO_KIWOOM
from services.market_data.provider import (
    InvalidBarsQueryError,
    ProviderAuthError,
    ProviderDataError,
    ProviderRateLimitError,
    ProviderUnavailableError,
)

REAL_BASE_URL = "https://api.kiwoom.com"
DEMO_BASE_URL = "https://mockapi.kiwoom.com"
QUOTE_PATH = "/api/us/mrkcond"
API_ID = "usa20100"
ORDERBOOK_API_ID = "usa20101"
API_IDS = frozenset({API_ID, ORDERBOOK_API_ID})
SOURCE_ID = "kiwoom-us"
BOOK_LEVELS = 10
# Kiwoom's exchange codes, as condition events carry them (stexTp).
EXCHANGES = frozenset({"NA", "ND", "NY"})
RATE_LIMIT_CODES = {1700, 1701, 1702}
TOKEN_INVALID_CODE = 3
MAX_VALUE_LENGTH = 200


class KiwoomQuoteInfo:
    """Calls usa20100 / usa20101 with the REST token of an existing Kiwoom session."""

    def __init__(
        self,
        token: Callable[[bool], str],
        environment: Literal["real", "demo"] = "real",
        *,
        transport: httpx.BaseTransport | None = None,
        min_interval_seconds: float = 0.25,
    ) -> None:
        self._token = token
        self._http = AllowlistedClient(
            DEMO_BASE_URL if environment == "demo" else REAL_BASE_URL,
            [("POST", QUOTE_PATH)],
            transport=transport,
            min_interval_seconds=min_interval_seconds,
        )

    def info(self, symbol: str, kiwoom_exchange: str) -> dict[str, str]:
        """Every field of the usa20100 reply except return_code and return_msg, as text."""
        return self.ask(API_ID, symbol, kiwoom_exchange)

    def orderbook(self, symbol: str, kiwoom_exchange: str) -> dict[str, str]:
        """Every field of the usa20101 (10호가) reply except return_code and return_msg."""
        return self.ask(ORDERBOOK_API_ID, symbol, kiwoom_exchange)

    def ask(self, api_id: str, symbol: str, kiwoom_exchange: str) -> dict[str, str]:
        if api_id not in API_IDS:
            raise InvalidBarsQueryError(f"{api_id} is not a Kiwoom quote this client may call")
        exchange = kiwoom_exchange.strip().upper()
        if exchange not in EXCHANGES:
            raise InvalidBarsQueryError(f"unknown Kiwoom exchange code {kiwoom_exchange!r}")
        body = {"stex_tp": exchange, "stk_cd": symbol.strip().upper()}
        for attempt in range(2):
            headers = {
                "api-id": api_id,
                "authorization": f"Bearer {self._token(attempt > 0)}",
                "content-type": "application/json;charset=UTF-8",
            }
            response = self._http.request("POST", QUOTE_PATH, json=body, headers=headers)
            try:
                payload = response.json()
            except ValueError:
                payload = None
            if payload is None or not isinstance(payload, dict):
                if response.status_code == 401 and attempt == 0:
                    continue
                if response.status_code in (401, 403):
                    raise ProviderAuthError(f"Kiwoom rejected the request ({response.status_code})")
                if response.status_code == 429:
                    raise ProviderRateLimitError("Kiwoom request limit reached; retry later")
                if response.status_code >= 500:
                    raise ProviderUnavailableError(
                        f"Kiwoom is unavailable ({response.status_code})"
                    )
                raise ProviderDataError("Kiwoom returned a quote that is not a JSON object")
            try:
                code = int(str(payload.get("return_code", 0) or 0).strip())
            except ValueError:
                code = -1
            message = str(payload.get("return_msg", ""))
            # 8005: the token stopped working because another client issued one.
            invalid = code == TOKEN_INVALID_CODE and "8005" in message
            if (response.status_code == 401 or invalid) and attempt == 0:
                continue
            if code in RATE_LIMIT_CODES or response.status_code == 429:
                raise ProviderRateLimitError("Kiwoom request limit reached; retry later")
            if response.status_code in (401, 403):
                raise ProviderAuthError(f"Kiwoom rejected the request ({response.status_code})")
            if response.status_code >= 500:
                raise ProviderUnavailableError(f"Kiwoom is unavailable ({response.status_code})")
            if response.status_code >= 400 or code != 0:
                raise InvalidBarsQueryError(f"Kiwoom refused the query ({code}): {message[:200]}")
            return {
                str(key): str(value)[:MAX_VALUE_LENGTH]
                for key, value in payload.items()
                if key not in {"return_code", "return_msg"}
            }
        raise ProviderAuthError("Kiwoom rejected the reissued token")


def _level_number(value: str | None) -> Decimal | None:
    """A price or size as Kiwoom sends it: signed for direction ("+201.53"), "" when empty."""
    text = (value or "").strip().lstrip("+-").replace(",", "")
    if not text:
        return None
    try:
        number = Decimal(text)
    except InvalidOperation as exc:
        raise ProviderDataError(
            f"Kiwoom returned an unreadable order book value {text[:20]!r}"
        ) from exc
    return number


def _utc_ms(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def market_quote(
    orderbook: Callable[[str, str], dict[str, str]],
    instrument_id: str,
    now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
) -> dict[str, Any]:
    """The ten-level order book of a US listing, read live from Kiwoom (usa20101).

    `orderbook` is `KiwoomQuoteInfo.orderbook`. Empty levels (no price, or a zero price or
    size) are left out. Without a trade time the price is not shown as a last price.
    """
    parsed = parse_instrument(instrument_id)
    if parsed is None or parsed.market != "US" or parsed.venue not in MIC_TO_KIWOOM:
        raise InvalidBarsQueryError("not a US listing on a venue Kiwoom quotes")
    observed = now()
    reply = orderbook(parsed.symbol, MIC_TO_KIWOOM[parsed.venue])
    if not reply.get("stk_cd", "").strip():
        raise InvalidBarsQueryError(f"Kiwoom has no order book for {parsed.symbol}")

    def levels(side: str) -> list[dict[str, str]]:
        out = []
        for level in range(1, BOOK_LEVELS + 1):
            price = _level_number(reply.get(f"{side}_{level}bid"))
            volume = _level_number(reply.get(f"{side}_{level}bid_req"))
            if price is None or volume is None or price == 0 or volume == 0:
                continue
            out.append({"price": format(price, "f"), "volume": format(volume, "f")})
        return out

    asks, bids = levels("sel"), levels("buy")
    document: dict[str, Any] = {
        "kind": "market_quote",
        "schema_version": "0.1",
        "instrument_id": instrument_id,
        "symbol": parsed.symbol,
        "source_id": SOURCE_ID,
        "currency": "USD",
        "observed_at_utc": observed.astimezone(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z"),
        "last": None,
        "orderbook": {"at_utc": _utc_ms(observed), "asks": asks, "bids": bids}
        if asks or bids
        else None,
        "trades": [],
        "price_limits": None,
    }
    try:
        validate_document(document)
    except ValueError as exc:
        raise ProviderDataError(f"Kiwoom order book violates the contract: {exc}") from exc
    return document
