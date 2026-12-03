"""Kiwoom usa20100 quote snapshot over a fake transport (no network, ADR 0055 #393).

The reply follows the usa20100 spec example and the live answer for SDA on 2026-11-28.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

import httpx
import pytest
from fastapi.testclient import TestClient

from packages.contracts.validator import validate_document
from services.api.main import create_app
from services.market_data.broker_common import BlockedEndpointError
from services.market_data.fake import FakeMarketDataProvider
from services.market_data.kiwoom_quotes import (
    ORDERBOOK_API_ID,
    QUOTE_PATH,
    KiwoomQuoteInfo,
    market_quote,
)
from services.market_data.provider import (
    InvalidBarsQueryError,
    ProviderAuthError,
    ProviderRateLimitError,
)

SDA = {
    "stex_tp": "ND",
    "stk_cd": "SDA",
    "stk_cnt": "102009365",
    "mac": "21014",
    "cur_prc": "+0.2060",
    "acc_trde_qty": "56119",
    "open_pric": "+0.2061",
    "high_pric": "+0.2127",
    "low_pric": "+0.2000",
    "base_close_pric": "0.1966",
    "return_code": 0,
    "return_msg": "정상적으로 처리되었습니다",
}


def client(replies: list[httpx.Response], seen: list[httpx.Request]) -> KiwoomQuoteInfo:
    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return replies.pop(0)

    tokens = iter(["first", "second"])
    return KiwoomQuoteInfo(
        lambda _refresh: next(tokens), transport=httpx.MockTransport(handle), min_interval_seconds=0
    )


def test_a_quote_is_asked_by_exchange_code_and_kept_as_sent() -> None:
    seen: list[httpx.Request] = []
    values = client([httpx.Response(200, json=SDA)], seen).info("sda", "ND")
    assert values["acc_trde_qty"] == "56119" and values["mac"] == "21014"
    assert "return_code" not in values and "return_msg" not in values
    request = seen[0]
    assert request.url.path == QUOTE_PATH and request.headers["api-id"] == "usa20100"
    assert request.headers["authorization"] == "Bearer first"
    assert json.loads(request.content) == {"stex_tp": "ND", "stk_cd": "SDA"}


def test_a_replaced_token_is_reissued_once() -> None:
    seen: list[httpx.Request] = []
    stale = httpx.Response(
        200, json={"return_code": 3, "return_msg": "[8005] Token이 유효하지 않습니다"}
    )
    values = client([stale, httpx.Response(200, json=SDA)], seen).info("SDA", "ND")
    assert values["stk_cd"] == "SDA"
    assert [item.headers["authorization"] for item in seen] == ["Bearer first", "Bearer second"]


def test_refusals_are_errors_not_empty_quotes() -> None:
    with pytest.raises(ProviderRateLimitError):
        client([httpx.Response(200, json={"return_code": 1700})], []).info("SDA", "ND")
    with pytest.raises(InvalidBarsQueryError):
        client([httpx.Response(200, json={"return_code": 20, "return_msg": "x"})], []).info(
            "SDA", "ND"
        )
    with pytest.raises(ProviderAuthError):
        client([httpx.Response(401), httpx.Response(401)], []).info("SDA", "ND")
    with pytest.raises(InvalidBarsQueryError):
        client([], []).info("SDA", "NASDAQ")


def test_only_the_quote_path_can_be_called() -> None:
    quotes = client([], [])
    with pytest.raises(BlockedEndpointError):
        quotes._http.request("POST", "/api/us/ordr")


# usa20101 (10호가), shaped like the spec example: signed prices, an empty level (sel_5bid).
NVDA_BOOK: dict[str, object] = {
    "stex_tp": "ND",
    "stk_cd": "NVDA",
    "cur_prc": "+201.4863",
    "bid_tm": "08:16",
    "dt": "20260624",
    **{f"sel_{n}bid": f"+201.{52 + n}00" for n in range(1, 11) if n != 5},
    **{f"buy_{n}bid": f"-201.{42 - n}00" for n in range(1, 11)},
    **{f"sel_{n}bid_req": str(10 * n) for n in range(1, 11)},
    **{f"buy_{n}bid_req": str(n) for n in range(1, 11)},
    "buy_10bid_req": "0",
    "return_code": 0,
    "return_msg": "정상적으로 처리되었습니다",
}
NOW = datetime(2026, 12, 3, 15, 0, 5, 250000, tzinfo=timezone.utc)


def test_the_ten_level_book_becomes_a_market_quote_without_a_last_price() -> None:
    seen: list[httpx.Request] = []
    quoter = client([httpx.Response(200, json=NVDA_BOOK)], seen)
    document = market_quote(quoter.orderbook, "us:nvda:xnas:2026", lambda: NOW)
    validate_document(document)
    assert seen[0].headers["api-id"] == ORDERBOOK_API_ID
    assert json.loads(seen[0].content) == {"stex_tp": "ND", "stk_cd": "NVDA"}
    assert document["source_id"] == "kiwoom-us" and document["symbol"] == "NVDA"
    # No trade time in the reply: no last price, no trades; the book's time is the read.
    assert document["last"] is None and document["trades"] == []
    book = document["orderbook"]
    assert book["at_utc"] == "2026-12-03T15:00:05.250Z"
    assert len(book["asks"]) == 9  # the empty fifth ask is left out
    assert book["asks"][0] == {"price": "201.5300", "volume": "10"}
    # A minus sign is direction, not a negative price; a zero-size level is left out.
    assert book["bids"][0] == {"price": "201.4100", "volume": "1"}
    assert len(book["bids"]) == 9


def test_a_book_is_refused_for_venues_kiwoom_does_not_quote() -> None:
    with pytest.raises(InvalidBarsQueryError):
        market_quote(lambda _s, _e: {}, "kr:005930:xkrx:2026", lambda: NOW)
    with pytest.raises(InvalidBarsQueryError):  # an unknown ticker answers an empty code
        market_quote(lambda _s, _e: {"stk_cd": ""}, "us:zzzz:xnas:2026", lambda: NOW)
    with pytest.raises(InvalidBarsQueryError):  # only the two quote api-ids are callable
        client([], []).ask("kt10000", "NVDA", "ND")


def test_the_quote_api_reads_kiwoom_only_when_asked(monkeypatch: pytest.MonkeyPatch) -> None:
    import services.api.main as api_main

    made: list[str] = []

    class FakeQuoter:
        def __init__(self, token: object, environment: str) -> None:
            made.append(environment)

        def orderbook(self, symbol: str, exchange: str) -> dict[str, str]:
            assert (symbol, exchange) == ("NVDA", "ND")
            return {key: str(value) for key, value in NVDA_BOOK.items()}

    class Session:
        key_ref = "abc"
        environment = "real"

        def access_token(self, refresh: bool = False) -> str:
            return "t"

    monkeypatch.setattr(api_main, "KiwoomQuoteInfo", FakeQuoter)
    app = create_app(
        FakeMarketDataProvider.from_path(),
        kiwoom_session=lambda: Session(),  # type: ignore[arg-type, return-value]
        toss_session=lambda: None,
        meritz_session=lambda: None,
        clock=lambda: NOW,
    )
    with TestClient(app) as http:
        params = {"instrument_id": "us:nvda:xnas:2026", "source": "kiwoom"}
        first = http.get("/v1/market/quote", params=params)
        assert first.status_code == 200, first.text
        assert first.json()["source_id"] == "kiwoom-us"
        assert http.get("/v1/market/quote", params=params).status_code == 200
        assert made == ["real"]  # one client per key, so one token
        korean = http.get(
            "/v1/market/quote", params={"instrument_id": "kr:005930:xkrx:2026", "source": "kiwoom"}
        )
        assert korean.status_code == 422
    missing = create_app(
        FakeMarketDataProvider.from_path(), kiwoom_session=lambda: None, clock=lambda: NOW
    )
    with TestClient(missing) as http:
        refused = http.get(
            "/v1/market/quote", params={"instrument_id": "us:nvda:xnas:2026", "source": "kiwoom"}
        )
        assert refused.status_code == 404
        assert "Kiwoom" in refused.json()["error"]["message"]
