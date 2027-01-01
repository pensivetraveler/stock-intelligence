"""Alpaca Market Data API v2 adapter (prototype, read-only).

Only `GET /v2/stocks/bars` and, for the off-exchange screening check (ADR 0052),
`GET /v2/stocks/{symbol}/trades` are called; no trading endpoint is ever used. Day-market
(overnight) bars come from the same endpoint with `feed=boats` and are kept apart from the
SIP/IEX bars (ADR 0030). The stage 3 flow watch also reads the overnight minutes of the
configured feed (SIP), labelled as that feed (ADR 0057 §3). Credentials
come from the environment and are never logged, stored or echoed in errors.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from fractions import Fraction
from typing import Any, Literal, cast

import httpx

from packages.contracts.validator import validate_document
from services.market_data import bar_receipts
from services.market_data.broker_common import listed_symbol
from services.market_data.calendar import NEW_YORK, CalendarError, UsEquityCalendar
from services.market_data.daily import (
    DailySource,
    RawDay,
    build_daily_result,
    session_date_of,
    sessions_in_range,
    validate_daily_query,
)
from services.market_data.filing_splits import ProviderSplit
from services.market_data.overnight import OVERNIGHT_POLICY_VERSION, overnight_window
from services.market_data.provider import (
    BarsQuery,
    BarsResult,
    InstrumentNotFoundError,
    InvalidBarsQueryError,
    ProviderAuthError,
    ProviderDataError,
    ProviderRateLimitError,
    ProviderUnavailableError,
    validate_bars_query,
)
from services.market_data.symbol_history import asof_for, ticker_for

Feed = Literal["sip", "iex"]
DEFAULT_DATA_URL = "https://data.alpaca.markets"
DEFAULT_SYMBOLS = "SPY:ARCX,AAPL:XNAS,MSFT:XNAS"
MAX_QUERY_MINUTES = 1_440
# Daily pages: 40 years of sessions even at a 1,000-bar page size.
DAILY_PAGES = 12
SYMBOL_PATTERN = re.compile(r"^[A-Z][A-Z0-9.]{0,9}$")
# Alpaca asset exchanges and their MICs. OTC and crypto assets are left out: the exchange
# calendar used here covers US equity venues only.
ASSET_EXCHANGE_MICS = {
    "NASDAQ": "XNAS",
    "NYSE": "XNYS",
    "ARCA": "ARCX",
    "AMEX": "XASE",
    "BATS": "BATS",
}
# The asset list lives on the trading API. Live and paper keys work on different hosts, so
# both are tried; only GET /v2/assets is ever called there (never orders or accounts).
TRADING_URLS = ("https://api.alpaca.markets", "https://paper-api.alpaca.markets")
ASSETS_PATH = "/v2/assets"

VENUE_PATTERN = re.compile(r"^[A-Z]{4}$")
PAGE_LIMIT = 10_000
CORPORATE_ACTIONS_PATH = "/v1/corporate-actions"
HISTORY_SINCE = date(2016, 1, 1)
HISTORY_PAGES = 200
# Delisting-like corporate actions and the field naming the security that went away.
DELISTING_FIELDS = {
    "worthless_removals": "symbol",
    "cash_mergers": "acquiree_symbol",
    "stock_mergers": "acquiree_symbol",
    "redemptions": "symbol",
}
BOATS_FEED = "boats"
BOATS_REVISION = "alpaca-boats-raw-r1"
MAX_OVERNIGHT_DATES = 14
OVERNIGHT_PAGES = 50
# A whole premarket of one batch of tickers is a few pages (ADR 0071).
MARKET_PAGES = 100
# Checked live on 2026-10-22 with the user's plan: the newest BOATS bar was one minute old.
BOATS_PUBLICATION_DELAY_MINUTES = 0


#: Contract adjustment label -> Alpaca's `adjustment` parameter.
ALPACA_ADJUSTMENTS = {"split_adjusted": "split", "fully_adjusted": "all"}


class AlpacaConfigError(ValueError):
    """The environment does not describe a usable Alpaca configuration."""


def _utc_text(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _parse_utc(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


@dataclass(frozen=True)
class AlpacaConfig:
    key_id: str
    secret_key: str
    feed: Feed = "sip"
    data_url: str = DEFAULT_DATA_URL
    symbols: tuple[tuple[str, str], ...] = (("SPY", "ARCX"), ("AAPL", "XNAS"), ("MSFT", "XNAS"))
    # Minutes after a bar's end before it is published to this account. On the free plan
    # SIP history excludes the latest 15 minutes; IEX is real time.
    publication_delay_minutes: int = 15
    # Minutes after a bar's end before it is treated as final (late trades can amend bars).
    finality_minutes: int = 15
    # Rows per page; smaller values only exercise pagination (the API maximum is 10,000).
    page_limit: int = PAGE_LIMIT

    def __repr__(self) -> str:  # never print secrets, even by accident
        return (
            f"AlpacaConfig(feed={self.feed!r}, data_url={self.data_url!r}, "
            f"symbols={self.symbols!r})"
        )

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> AlpacaConfig:
        values = os.environ if env is None else env
        key_id = values.get("APCA_API_KEY_ID", "").strip()
        secret = values.get("APCA_API_SECRET_KEY", "").strip()
        if not key_id or not secret:
            raise AlpacaConfigError(
                "set APCA_API_KEY_ID and APCA_API_SECRET_KEY to use SIW_MARKET_DATA_PROVIDER=alpaca"
            )
        feed = values.get("SIW_ALPACA_FEED", "sip").strip().lower()
        if feed not in ("sip", "iex"):
            raise AlpacaConfigError("SIW_ALPACA_FEED must be sip or iex")
        symbols: list[tuple[str, str]] = []
        for item in values.get("SIW_ALPACA_SYMBOLS", DEFAULT_SYMBOLS).split(","):
            symbol, _, venue = item.strip().upper().partition(":")
            venue = venue or "XNAS"
            if not SYMBOL_PATTERN.fullmatch(symbol) or not VENUE_PATTERN.fullmatch(venue):
                raise AlpacaConfigError(
                    f"SIW_ALPACA_SYMBOLS entries look like SYMBOL:MIC (e.g. SPY:ARCX): {item!r}"
                )
            symbols.append((symbol, venue))
        default_delay = "15" if feed == "sip" else "0"
        try:
            delay = int(values.get("SIW_ALPACA_DELAY_MINUTES", default_delay))
            finality = int(values.get("SIW_ALPACA_FINALITY_MINUTES", "15"))
            page_limit = int(values.get("SIW_ALPACA_PAGE_LIMIT", str(PAGE_LIMIT)))
        except ValueError as exc:
            raise AlpacaConfigError("Alpaca numeric settings must be whole numbers") from exc
        if not 0 <= delay <= 1_440 or not 0 <= finality <= 1_440:
            raise AlpacaConfigError("Alpaca delay and finality must be 0-1440 minutes")
        if not 1 <= page_limit <= PAGE_LIMIT:
            raise AlpacaConfigError(f"SIW_ALPACA_PAGE_LIMIT must be 1-{PAGE_LIMIT}")
        return cls(
            key_id=key_id,
            secret_key=secret,
            feed=cast(Feed, feed),
            data_url=values.get("SIW_ALPACA_DATA_URL", DEFAULT_DATA_URL).rstrip("/"),
            symbols=tuple(symbols),
            publication_delay_minutes=delay,
            finality_minutes=finality,
            page_limit=page_limit,
        )


class AlpacaMarketDataProvider:
    """Canonical 1m bars from Alpaca, with explicit coverage for every expected minute."""

    def __init__(
        self,
        config: AlpacaConfig,
        *,
        transport: httpx.BaseTransport | None = None,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self.config = config
        self._now = now or (lambda: datetime.now(timezone.utc))
        self._calendar = UsEquityCalendar("XNAS")
        self._client = httpx.Client(
            base_url=config.data_url,
            headers={
                "APCA-API-KEY-ID": config.key_id,
                "APCA-API-SECRET-KEY": config.secret_key,
                "Accept": "application/json",
            },
            timeout=httpx.Timeout(10.0, connect=5.0),
            transport=transport,
        )
        self._instruments = {
            symbol: f"us:{symbol.lower()}:{venue.lower()}:2026" for symbol, venue in config.symbols
        }
        self._symbols = {
            instrument_id: symbol for symbol, instrument_id in self._instruments.items()
        }
        self._venues = dict(config.symbols)

    @property
    def source_id(self) -> str:
        return f"alpaca-{self.config.feed}"

    @property
    def dataset_revision(self) -> str:
        # Alpaca exposes no data revisions. Final bars are cached and not refetched, and
        # disagreeing overlaps fail loudly in the cache, so one revision per feed holds.
        return f"alpaca-{self.config.feed}-raw-r1"

    @property
    def daily_dataset_revision(self) -> str:
        # r2 (2026-10-24): zero-volume days (filled in after a delisting) are no bars.
        # Daily years cached under the earlier revision are fetched again.
        return f"{self.dataset_revision}:1d-r2"

    def capabilities(self) -> dict[str, Any]:
        return {
            "kind": "source_capabilities",
            "schema_version": "0.1",
            "source_id": self.source_id,
            "source_type": "paid_market",
            # A live account check succeeded on 2026-10-17 (SPY, sip, 30/30 minutes; ADR 0012).
            # Plan entitlement still varies by feed and range, so it stays unknown.
            "verification_status": "integration_tested",
            "entitlement_status": "unknown",
            "license_status": "unknown",
            "feeds": [self.config.feed],
            "rights_local_retention": "unknown",
            "observed_at_utc": _utc_text(self._now()),
        }

    def symbol_for(self, instrument_id: str) -> str | None:
        """Alpaca symbol of a configured instrument or of any listed US equity ID; a
        delisted instrument (ADR 0033) maps to the ticker it traded under."""
        configured = self._symbols.get(instrument_id)
        if configured is not None:
            return configured
        listed = listed_symbol(instrument_id)
        return None if listed is None else ticker_for(listed)

    @staticmethod
    def _asof(instrument_id: str) -> date | None:
        """Alpaca `asof` for a delisted instrument: read as the company it was."""
        listed = listed_symbol(instrument_id)
        return None if listed is None else asof_for(listed)

    def list_assets(self, status: str = "active") -> list[dict[str, str]]:
        """US-listed stocks and ETFs (active, or `inactive`: delisted): symbol, company
        name and venue MIC."""
        response: httpx.Response | None = None
        for base in TRADING_URLS:
            try:
                response = self._client.get(
                    f"{base}{ASSETS_PATH}",
                    params={"status": status, "asset_class": "us_equity"},
                    timeout=httpx.Timeout(30.0, connect=5.0),
                )
            except httpx.HTTPError as exc:
                raise ProviderUnavailableError(
                    f"could not reach Alpaca: {type(exc).__name__}"
                ) from exc
            if response.status_code not in (401, 403):
                break  # a live key is refused by the paper host and the other way round
        assert response is not None
        self._raise_for_status(response)
        try:
            payload = response.json()
        except ValueError as exc:
            raise ProviderDataError("Alpaca returned an asset list that is not JSON") from exc
        if not isinstance(payload, list):
            raise ProviderDataError("Alpaca returned an asset list that is not a list")
        assets: list[dict[str, str]] = []
        for item in payload:
            if not isinstance(item, dict):
                continue
            symbol = str(item.get("symbol", "")).upper()
            venue = ASSET_EXCHANGE_MICS.get(str(item.get("exchange", "")))
            if venue is None or not SYMBOL_PATTERN.fullmatch(symbol):
                continue
            name = " ".join(str(item.get("name") or "").split())[:200]
            assets.append({"symbol": symbol, "name": name, "venue": venue})
        return assets

    def split_actions(self, symbol: str, since: date, until: date) -> list[ProviderSplit]:
        """Splits and reverse splits of one ticker, for comparing with filings (ADR 0046)."""
        params: dict[str, str | int] = {
            "symbols": symbol,
            "types": "forward_split,reverse_split,unit_split",
            "start": since.isoformat(),
            "end": until.isoformat(),
            "limit": 1000,
            "sort": "asc",
        }
        found: list[ProviderSplit] = []
        for _page in range(HISTORY_PAGES):
            try:
                response = self._client.get(CORPORATE_ACTIONS_PATH, params=params)
            except httpx.HTTPError as exc:
                raise ProviderUnavailableError(
                    f"could not reach Alpaca: {type(exc).__name__}"
                ) from exc
            self._raise_for_status(response)
            payload = response.json()
            for items in (payload.get("corporate_actions") or {}).values():
                for item in items or []:
                    when, new, old = item.get("ex_date"), item.get("new_rate"), item.get("old_rate")
                    if when and new and old:
                        found.append(
                            ProviderSplit(
                                date.fromisoformat(when), Fraction(str(new)) / Fraction(str(old))
                            )
                        )
            token = payload.get("next_page_token")
            if not token:
                return sorted(found, key=lambda action: action.on)
            params["page_token"] = token
        raise ProviderDataError("Alpaca corporate actions did not finish paging")

    def symbol_history(self, since: date = HISTORY_SINCE) -> dict[str, Any]:
        """Ticker changes and delistings for `SymbolHistory` (ADR 0033): name changes and
        delisting-like corporate actions since `since`, and the inactive asset list."""
        actions: dict[str, list[dict[str, Any]]] = {}
        params: dict[str, str | int] = {
            "types": "name_change,worthless_removal,cash_merger,stock_merger,redemption",
            "start": since.isoformat(),
            "end": self._now().date().isoformat(),
            "limit": 1000,
            "sort": "asc",
        }
        for _page in range(HISTORY_PAGES):
            try:
                response = self._client.get(CORPORATE_ACTIONS_PATH, params=params)
            except httpx.HTTPError as exc:
                raise ProviderUnavailableError(
                    f"could not reach Alpaca: {type(exc).__name__}"
                ) from exc
            self._raise_for_status(response)
            payload = response.json()
            for kind, items in (payload.get("corporate_actions") or {}).items():
                actions.setdefault(kind, []).extend(items or [])
            token = payload.get("next_page_token")
            if not token:
                break
            params["page_token"] = token
        else:
            raise ProviderDataError("Alpaca corporate actions did not finish paging")
        renames = [
            {"old": item["old_symbol"], "new": item["new_symbol"], "on": item["process_date"]}
            for item in actions.get("name_changes", [])
            if item.get("old_symbol")
            and item.get("new_symbol")
            and item.get("process_date")
            and item["old_symbol"] != item["new_symbol"]
        ]
        ended: dict[str, tuple[str, str]] = {}
        for kind, field_name in DELISTING_FIELDS.items():
            for item in actions.get(kind, []):
                symbol, when = item.get(field_name), item.get("process_date")
                if symbol and when and (symbol not in ended or when > ended[symbol][0]):
                    ended[symbol] = (when, kind.rstrip("s"))
        active = {item["symbol"] for item in self.list_assets("active")}
        delisted = [
            {
                "symbol": item["symbol"],
                "name": item["name"],
                "venue": item["venue"],
                "on": ended.get(item["symbol"], (None, ""))[0],
                "reason": ended.get(item["symbol"], ("", "inactive"))[1],
            }
            for item in self.list_assets("inactive")
            if item["symbol"] not in active
        ]
        return {"renames": renames, "delisted": delisted}

    def instruments(self) -> list[dict[str, Any]]:
        return [
            {
                "instrument": {
                    "kind": "instrument_ref",
                    "schema_version": "0.1",
                    "instrument_id": instrument_id,
                    "symbol": symbol,
                    "venue": self._venues[symbol],
                    "asset_class": "us_equity",
                    "currency": "USD",
                    "identity_as_of": "2026-01-01T00:00:00Z",
                    "identity_source": "alpaca-config",
                },
                "source_id": self.source_id,
                "dataset_revision": self.dataset_revision,
                "session_dates": [],
            }
            for symbol, instrument_id in self._instruments.items()
        ]

    def get_bars(self, query: BarsQuery) -> BarsResult:
        self._validate(query)
        symbol = self.symbol_for(query.instrument_id)
        if symbol is None:
            raise InstrumentNotFoundError("instrument is not a listed US equity ID")
        now = self._now()
        try:
            expected = [
                start for start, _ in self._calendar.trading_minutes(query.start_utc, query.end_utc)
            ]
        except CalendarError as exc:
            raise InvalidBarsQueryError(str(exc)) from exc
        published_until = now - timedelta(minutes=self.config.publication_delay_minutes)
        request_end = min(query.end_utc, published_until.replace(second=0, microsecond=0))
        raw = (
            self._fetch(symbol, query.start_utc, request_end, self._asof(query.instrument_id))
            if request_end > query.start_utc
            else []
        )

        final_before = now - timedelta(minutes=self.config.finality_minutes)
        bars_by_start: dict[datetime, dict[str, Any]] = {}
        for item in raw:
            bar = self._canonical(query.instrument_id, item, final_before)
            if bar is None:
                continue
            start = _parse_utc(bar["interval_start_utc"])
            if start in bars_by_start:
                raise ProviderDataError("the provider returned two bars for the same minute")
            bars_by_start[start] = bar

        visible: list[dict[str, Any]] = []
        missing: list[dict[str, str]] = []
        for start in expected:
            end = start + timedelta(minutes=1)
            bar = bars_by_start.get(start)
            if bar is not None and (
                query.as_of_utc is None or _parse_utc(bar["available_at_utc"]) <= query.as_of_utc
            ):
                visible.append(bar)
                continue
            if bar is not None:
                reason = "not_available_as_of_cutoff"
            elif end > request_end:
                reason = "outside_entitlement"
            elif end > final_before:
                reason = "not_yet_final"
            elif query.as_of_utc is not None and (
                end + timedelta(minutes=self.config.publication_delay_minutes) > query.as_of_utc
            ):
                reason = "not_available_as_of_cutoff"
            else:
                reason = "provider_no_bar"
            missing.append(
                {"start_utc": _utc_text(start), "end_utc": _utc_text(end), "reason": reason}
            )

        coverage = {
            "kind": "coverage_manifest",
            "schema_version": "0.1",
            "instrument_id": query.instrument_id,
            "timeframe": "1m",
            "requested_start_utc": _utc_text(query.start_utc),
            "requested_end_utc": _utc_text(query.end_utc),
            "coverage_status": (
                "complete" if visible and not missing else ("partial" if visible else "empty")
            ),
            "verification_status": "unverified",
            "observed_interval_count": len(visible),
            "expected_interval_count": len(expected),
            "missing_intervals": missing,
            "source_id": self.source_id,
            "source_feed_scope": f"alpaca-{self.config.feed}",
            "adjustment": "raw",
            "dataset_revision": self.dataset_revision,
            "point_in_time_cutoff_utc": (
                _utc_text(query.as_of_utc) if query.as_of_utc is not None else None
            ),
        }
        result = BarsResult(tuple(visible), coverage)
        try:
            validate_document(result.to_document())
        except ValueError as exc:
            raise ProviderDataError(f"provider data violates the contract: {exc}") from exc
        return result

    def stock_bars(
        self,
        symbol: str,
        timeframe: Literal["1Min", "1Day"],
        start: datetime,
        end: datetime,
        adjustment: Literal["raw", "split"],
        max_pages: int,
    ) -> list[dict[str, Any]]:
        """Alpaca bars of one ticker as sent (prices as Decimal), for the quote command.

        No canonical bars or coverage: callers that show charts use `get_bars`.
        """
        if not SYMBOL_PATTERN.fullmatch(symbol):
            raise InvalidBarsQueryError("a ticker is 1-10 letters, digits or dots")
        return self._fetch_pages(symbol, timeframe, start, end, max_pages, adjustment)

    def market_bars(
        self,
        symbols: Sequence[str],
        timeframe: Literal["1Min", "1Day"],
        start: datetime,
        end: datetime,
        adjustment: Literal["raw", "split"] = "raw",
    ) -> dict[str, list[dict[str, Any]]]:
        """Alpaca bars of many tickers in one paged query, as sent (prices as Decimal).

        For a scan of the whole market (ADR 0071). `end` is the last bar start to include.
        A ticker without bars is absent; no canonical bars or coverage.
        """
        if not symbols or not all(SYMBOL_PATTERN.fullmatch(symbol) for symbol in symbols):
            raise InvalidBarsQueryError("a ticker is 1-10 letters, digits or dots")
        params: dict[str, str | int] = {
            "symbols": ",".join(symbols),
            "timeframe": timeframe,
            "start": _utc_text(start),
            "end": _utc_text(end),
            "limit": self.config.page_limit,
            "adjustment": adjustment,
            "feed": self.config.feed,
            "sort": "asc",
        }
        found: dict[str, list[dict[str, Any]]] = {}
        for _page in range(MARKET_PAGES):
            payload = self._bars_page(params)
            for symbol, rows in (payload.get("bars") or {}).items():
                found.setdefault(str(symbol), []).extend(rows or [])
            token = payload.get("next_page_token")
            if not token:
                return found
            params["page_token"] = token
        raise ProviderDataError("Alpaca pagination did not finish")

    def _bars_page(self, params: dict[str, str | int]) -> dict[str, Any]:
        try:
            response = self._client.get("/v2/stocks/bars", params=params)
        except httpx.TimeoutException as exc:
            raise ProviderUnavailableError("Alpaca did not answer in time") from exc
        except httpx.HTTPError as exc:
            raise ProviderUnavailableError(f"could not reach Alpaca: {type(exc).__name__}") from exc
        self._raise_for_status(response)
        try:
            payload = json.loads(response.text, parse_float=Decimal)
        except ValueError as exc:
            raise ProviderDataError("Alpaca returned a response that is not JSON") from exc
        if not isinstance(payload, dict):
            raise ProviderDataError("Alpaca returned bars in an unknown shape")
        return payload

    def trade_pages(
        self, symbol: str, start: datetime, end: datetime, sort: Literal["asc", "desc"] = "asc"
    ) -> Iterator[list[dict[str, Any]]]:
        """SIP trades of one ticker, one page at a time (prices as Decimal), ADR 0052 §5.

        `GET /v2/stocks/{symbol}/trades` only. Pages are yielded as they arrive so the
        caller can stop between pages; nothing is kept here. `desc` reads newest first.
        """
        if not SYMBOL_PATTERN.fullmatch(symbol):
            raise InvalidBarsQueryError("a ticker is 1-10 letters, digits or dots")
        params: dict[str, str | int] = {
            "start": start.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
            "end": end.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
            "limit": self.config.page_limit,
            "feed": "sip",
            "sort": sort,
        }
        while True:
            try:
                response = self._client.get(
                    f"/v2/stocks/{symbol}/trades",
                    params=params,
                    timeout=httpx.Timeout(60.0, connect=5.0),
                )
            except httpx.TimeoutException as exc:
                raise ProviderUnavailableError("Alpaca did not answer in time") from exc
            except httpx.HTTPError as exc:
                raise ProviderUnavailableError(
                    f"could not reach Alpaca: {type(exc).__name__}"
                ) from exc
            self._raise_for_status(response)
            try:
                payload = json.loads(response.text, parse_float=Decimal)
            except ValueError as exc:
                raise ProviderDataError("Alpaca returned a response that is not JSON") from exc
            trades = payload.get("trades") or []
            if not isinstance(trades, list):
                raise ProviderDataError("Alpaca returned trades that are not a list")
            yield trades
            token = payload.get("next_page_token")
            if not token:
                return
            params["page_token"] = token

    def get_adjusted_daily_bars(self, query: BarsQuery, adjustment: str) -> BarsResult:
        """Alpaca "1Day" bars adjusted for splits or for splits and dividends.

        Never cached: the revision names the fetch date, since adjusted history changes
        when Alpaca applies a new corporate action.
        """
        if adjustment not in ALPACA_ADJUSTMENTS:
            raise InvalidBarsQueryError("adjustment must be split_adjusted or fully_adjusted")
        return self.get_daily_bars(query, adjustment)

    def get_daily_bars(self, query: BarsQuery, adjustment: str = "raw") -> BarsResult:
        """Daily bars (Alpaca "1Day", unadjusted unless asked) for sessions opening in range."""
        now = self._now()
        validate_daily_query(query, "1d", now)
        symbol = self.symbol_for(query.instrument_id)
        if symbol is None:
            raise InstrumentNotFoundError("instrument is not a listed US equity ID")
        try:
            sessions = sessions_in_range(self._calendar, query.start_utc, query.end_utc)
        except CalendarError as exc:
            raise InvalidBarsQueryError(str(exc)) from exc
        raw: dict[date, RawDay] = {}
        published_until = now - timedelta(minutes=self.config.publication_delay_minutes)
        if sessions and sessions[0].regular_open_utc < published_until:
            start = datetime.combine(sessions[0].session_date, time(0, 0), NEW_YORK)
            end = min(sessions[-1].regular_close_utc, published_until.replace(microsecond=0))
            for item in self._fetch_pages(
                symbol,
                "1Day",
                start,
                end,
                DAILY_PAGES,
                ALPACA_ADJUSTMENTS.get(adjustment, "raw"),
                asof=self._asof(query.instrument_id),
            ):
                try:
                    day = session_date_of(str(item["t"]))
                    values = {key: Decimal(str(item[key])) for key in ("o", "h", "l", "c", "v")}
                except (KeyError, ValueError, ArithmeticError) as exc:
                    raise ProviderDataError("Alpaca returned a malformed daily bar") from exc
                if values["v"] == 0:
                    # Alpaca fills days after a delisting with flat, zero-volume bars
                    # (ADR 0033). No trade happened: the day has no bar.
                    continue
                if day in raw:
                    raise ProviderDataError("Alpaca returned two daily bars for one session")
                raw[day] = RawDay(
                    day, values["o"], values["h"], values["l"], values["c"], values["v"]
                )
        source = DailySource(
            source_id=self.source_id,
            feed_scope=f"alpaca-{self.config.feed}",
            dataset_revision=self.daily_dataset_revision
            if adjustment == "raw"
            else f"{self.dataset_revision}:1d:{ALPACA_ADJUSTMENTS[adjustment]}:asof-{now.date()}",
            adjustment=adjustment,
            publication_delay_minutes=self.config.publication_delay_minutes,
            finality_minutes=self.config.finality_minutes,
        )
        return build_daily_result(query, raw, source, self._calendar, now)

    def get_overnight_bars(
        self,
        instrument_id: str,
        timeframe: str,
        from_date: date,
        to_date: date,
        as_of_utc: datetime | None = None,
        feed: str = BOATS_FEED,
    ) -> BarsResult:
        """Day-market bars (Alpaca `feed=boats`) of the overnight sessions belonging to the
        trading days from `from_date` to `to_date`, as 1m bars or Nm buckets counted from
        each session's 20:00 New York start (ADR 0030).

        `feed` may instead be the adapter's own feed (SIP): the overnight prints every
        venue reported to the SIP, not only Blue Ocean's. Checked 2026-12-31 against
        Kiwoom's daily volume (ADR 0057 §3): SIP overnight + 04:00-20:00 matched within 2%
        on 48 of 50 candidate days, while BOATS held 1-4% of the SIP overnight volume.
        Those bars carry the feed's own source labels, with `session: overnight`."""
        if feed not in (BOATS_FEED, self.config.feed):
            raise InvalidBarsQueryError(f"overnight bars come from boats or {self.config.feed}")
        labels = self._overnight_labels(feed)
        symbol = self.symbol_for(instrument_id)
        if symbol is None:
            raise InstrumentNotFoundError("instrument is not a listed US equity ID")
        minutes = 1 if timeframe == "1m" else _bucket_minutes(timeframe)
        if to_date < from_date:
            raise InvalidBarsQueryError("to_date must not be before from_date")
        if (to_date - from_date).days >= MAX_OVERNIGHT_DATES:
            raise InvalidBarsQueryError(f"one request covers at most {MAX_OVERNIGHT_DATES} dates")
        now = self._now()
        if as_of_utc is not None and as_of_utc > now:
            raise InvalidBarsQueryError("as_of_utc cannot be in the future")
        # Without a trading day in range, coverage still names the dates asked for.
        asked_start = datetime.combine(
            from_date - timedelta(days=1), time(20, 0), NEW_YORK
        ).astimezone(timezone.utc)
        asked_end = datetime.combine(to_date, time(4, 0), NEW_YORK).astimezone(timezone.utc)
        windows: list[tuple[datetime, datetime]] = []
        day = from_date
        try:
            while day <= to_date:
                window = overnight_window(self._calendar, day)
                if window is not None:
                    windows.append(window)
                day += timedelta(days=1)
        except CalendarError as exc:
            raise InvalidBarsQueryError(str(exc)) from exc
        published_until = (now - timedelta(minutes=labels["delay"])).replace(
            second=0, microsecond=0
        )
        final_before = now - timedelta(minutes=self.config.finality_minutes)
        raw: list[dict[str, Any]] = []
        if windows and windows[0][0] < published_until:
            raw = self._fetch_pages(
                symbol,
                "1Min",
                windows[0][0],
                min(windows[-1][1], published_until),
                OVERNIGHT_PAGES,
                feed=feed,
                asof=self._asof(instrument_id),
            )
        by_start: dict[datetime, dict[str, Any]] = {}
        for item in raw:
            try:
                start = _parse_utc(str(item["t"]))
                values = {key: Decimal(str(item[key])) for key in ("o", "h", "l", "c", "v")}
            except (KeyError, ValueError, ArithmeticError) as exc:
                raise ProviderDataError("Alpaca returned a malformed bar") from exc
            if not any(lo <= start < hi for lo, hi in windows):
                continue  # outside the overnight policy (e.g. a pre-market print)
            if start in by_start:
                raise ProviderDataError("the provider returned two bars for the same minute")
            by_start[start] = values

        visible: list[dict[str, Any]] = []
        missing: list[dict[str, str]] = []
        expected = 0
        for window_start, window_end in windows:
            bucket_start = window_start
            while bucket_start < window_end:
                bucket_end = min(bucket_start + timedelta(minutes=minutes), window_end)
                expected += 1
                bar = self._overnight_bar(
                    instrument_id,
                    timeframe,
                    bucket_start,
                    bucket_end,
                    by_start,
                    final_before,
                    labels,
                )
                available = bar is not None and (
                    as_of_utc is None or _parse_utc(bar["available_at_utc"]) <= as_of_utc
                )
                if bar is not None and available:
                    visible.append(bar)
                else:
                    if bar is not None:
                        reason = "not_available_as_of_cutoff"
                    elif bucket_end > published_until:
                        reason = "outside_entitlement"
                    elif bucket_end > final_before:
                        reason = "not_yet_final"
                    elif as_of_utc is not None and bucket_end > as_of_utc:
                        reason = "not_available_as_of_cutoff"
                    else:
                        reason = "provider_no_bar"
                    missing.append(
                        {
                            "start_utc": _utc_text(bucket_start),
                            "end_utc": _utc_text(bucket_end),
                            "reason": reason,
                        }
                    )
                bucket_start = bucket_end
        coverage = {
            "kind": "coverage_manifest",
            "schema_version": "0.1",
            "instrument_id": instrument_id,
            "timeframe": timeframe,
            "requested_start_utc": _utc_text(windows[0][0] if windows else asked_start),
            "requested_end_utc": _utc_text(windows[-1][1] if windows else asked_end),
            "coverage_status": (
                "complete" if visible and not missing else ("partial" if visible else "empty")
            ),
            "verification_status": "unverified",
            "observed_interval_count": len(visible),
            "expected_interval_count": expected,
            "missing_intervals": missing,
            "source_id": labels["source_id"],
            "source_feed_scope": labels["source_id"],
            "adjustment": "raw",
            "dataset_revision": labels["revision"],
            "point_in_time_cutoff_utc": _utc_text(as_of_utc) if as_of_utc is not None else None,
        }
        result = BarsResult(tuple(visible), coverage)
        try:
            validate_document(result.to_document())
        except ValueError as exc:
            raise ProviderDataError(f"provider data violates the contract: {exc}") from exc
        return result

    def _overnight_bar(
        self,
        instrument_id: str,
        timeframe: str,
        start: datetime,
        end: datetime,
        minutes: dict[datetime, dict[str, Decimal]],
        final_before: datetime,
        labels: dict[str, Any],
    ) -> dict[str, Any] | None:
        span = [
            start + timedelta(minutes=i) for i in range(int((end - start).total_seconds() // 60))
        ]
        found = [(moment, minutes[moment]) for moment in span if moment in minutes]
        if not found:
            return None
        # As in the session aggregator: a final minute without a print had no trades, so
        # it is not an expected source bar.
        settled_empty = sum(
            1
            for moment in span
            if moment not in minutes and moment + timedelta(minutes=1) <= final_before
        )
        expected = len(span) - settled_empty
        final = end <= final_before
        aggregated = timeframe != "1m"
        return {
            "kind": "price_bar",
            "schema_version": "0.1",
            "instrument_id": instrument_id,
            "timeframe": timeframe,
            "interval_start_utc": _utc_text(start),
            "interval_end_utc": _utc_text(end),
            "open": format(found[0][1]["o"], "f"),
            "high": format(max(item["h"] for _, item in found), "f"),
            "low": format(min(item["l"] for _, item in found), "f"),
            "close": format(found[-1][1]["c"], "f"),
            "volume": format(sum((item["v"] for _, item in found), Decimal(0)), "f"),
            "volume_unit": "shares",
            "session": "overnight",
            "is_final": final,
            # Minutes without a print are normal in the thin day market, not gaps.
            "quality": "complete" if final else ("partial" if aggregated else "provisional"),
            "lineage": {
                "kind": "aggregated_1m" if aggregated else "provider",
                "source_timeframe": "1m",
                "expected_source_bar_count": expected,
                "observed_source_bar_count": len(found),
                "source_dataset_revision": labels["revision"] if aggregated else None,
                "calendar_id": "XNAS",
                "calendar_version": f"{self._calendar.calendar_version}+{OVERNIGHT_POLICY_VERSION}",
            },
            "adjustment": "raw",
            "source_id": labels["source_id"],
            "source_feed_scope": labels["source_id"],
            "dataset_revision": labels["revision"],
            "available_at_utc": _utc_text(end + timedelta(minutes=labels["delay"])),
        }

    def _overnight_labels(self, feed: str) -> dict[str, Any]:
        """Source id, dataset revision and publication delay of an overnight feed."""
        if feed == BOATS_FEED:
            return {
                "source_id": "alpaca-boats",
                "revision": BOATS_REVISION,
                "delay": BOATS_PUBLICATION_DELAY_MINUTES,
            }
        return {
            "source_id": self.source_id,
            "revision": self.dataset_revision,
            "delay": self.config.publication_delay_minutes,
        }

    def _validate(self, query: BarsQuery) -> None:
        if query.timeframe != "1m":
            raise InvalidBarsQueryError("the Alpaca adapter serves canonical 1m bars")
        validate_bars_query(query)
        for name, value in (("start_utc", query.start_utc), ("end_utc", query.end_utc)):
            if value.second:
                raise InvalidBarsQueryError(f"{name} must align to a minute boundary")
        if query.end_utc - query.start_utc > timedelta(minutes=MAX_QUERY_MINUTES):
            raise InvalidBarsQueryError(f"range cannot exceed {MAX_QUERY_MINUTES} minutes")
        if query.as_of_utc is not None and query.as_of_utc > self._now():
            raise InvalidBarsQueryError("as_of_utc cannot be in the future")

    def _fetch(
        self, symbol: str, start: datetime, end: datetime, asof: date | None = None
    ) -> list[dict[str, Any]]:
        # Enough pages for a full 1,440-minute range even at small test page sizes.
        return self._fetch_pages(
            symbol, "1Min", start, end, MAX_QUERY_MINUTES // self.config.page_limit + 2, asof=asof
        )

    def _fetch_pages(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
        max_pages: int,
        adjustment: str = "raw",
        feed: str | None = None,
        asof: date | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, str | int] = {
            "symbols": symbol,
            "timeframe": timeframe,
            "start": _utc_text(start),
            "end": _utc_text(end),
            "limit": self.config.page_limit,
            "adjustment": adjustment,
            "feed": feed or self.config.feed,
            "sort": "asc",
        }
        # A delisted instrument is read as the company it was (ADR 0033): Alpaca's `asof`.
        if asof is not None:
            params["asof"] = asof.isoformat()
        bars: list[dict[str, Any]] = []
        for _page in range(max_pages):
            sent = bar_receipts.read_clock()
            try:
                # Returns once the whole body has been read.
                response = self._client.get("/v2/stocks/bars", params=params)
            except httpx.HTTPError as exc:
                bar_receipts.note_response(params, sent, error=exc)
                if isinstance(exc, httpx.TimeoutException):
                    raise ProviderUnavailableError("Alpaca did not answer in time") from exc
                raise ProviderUnavailableError(
                    f"could not reach Alpaca: {type(exc).__name__}"
                ) from exc
            bar_receipts.note_response(
                params, sent, status=response.status_code, body=response.content
            )
            self._raise_for_status(response)
            try:
                payload = json.loads(response.text, parse_float=Decimal)
            except ValueError as exc:
                raise ProviderDataError("Alpaca returned a response that is not JSON") from exc
            bars.extend(payload.get("bars", {}).get(symbol, []) or [])
            token = payload.get("next_page_token")
            if not token:
                return bars
            params["page_token"] = token
        raise ProviderDataError("Alpaca pagination did not finish")

    @staticmethod
    def _raise_for_status(response: httpx.Response) -> None:
        if response.status_code < 400:
            return
        try:
            detail = str(json.loads(response.text).get("message", ""))[:200]
        except (ValueError, AttributeError):
            detail = ""
        suffix = f": {detail}" if detail else ""
        if response.status_code in (401, 403):
            raise ProviderAuthError(
                f"Alpaca rejected the request ({response.status_code}){suffix}. "
                "Check the API keys and that the plan covers this feed and range."
            )
        if response.status_code == 429:
            raise ProviderRateLimitError("Alpaca rate limit reached; retry later")
        if response.status_code >= 500:
            raise ProviderUnavailableError(f"Alpaca is unavailable ({response.status_code})")
        raise InvalidBarsQueryError(f"Alpaca refused the query ({response.status_code}){suffix}")

    def _canonical(
        self, instrument_id: str, item: dict[str, Any], final_before: datetime
    ) -> dict[str, Any] | None:
        try:
            start = _parse_utc(str(item["t"]))
            values = {key: Decimal(str(item[key])) for key in ("o", "h", "l", "c", "v")}
        except (KeyError, ValueError, ArithmeticError) as exc:
            raise ProviderDataError("Alpaca returned a malformed bar") from exc
        if values["v"] == 0:
            return None  # a filled-in bar without trades, never a real one
        end = start + timedelta(minutes=1)
        session = self._calendar.classify_interval(start, end)
        if session not in ("pre", "regular", "post"):
            return None  # outside the versioned extended-hours policy (04:00-20:00 ET)
        final = end <= final_before
        return {
            "kind": "price_bar",
            "schema_version": "0.1",
            "instrument_id": instrument_id,
            "timeframe": "1m",
            "interval_start_utc": _utc_text(start),
            "interval_end_utc": _utc_text(end),
            "open": format(values["o"], "f"),
            "high": format(values["h"], "f"),
            "low": format(values["l"], "f"),
            "close": format(values["c"], "f"),
            "volume": format(values["v"], "f"),
            "volume_unit": "shares",
            "session": session,
            "is_final": final,
            "quality": "complete" if final else "provisional",
            "lineage": {
                "kind": "provider",
                "source_timeframe": "1m",
                "expected_source_bar_count": 1,
                "observed_source_bar_count": 1,
                "source_dataset_revision": None,
                "calendar_id": "XNAS",
                "calendar_version": self._calendar.calendar_version,
            },
            "adjustment": "raw",
            "source_id": self.source_id,
            "source_feed_scope": f"alpaca-{self.config.feed}",
            "dataset_revision": self.dataset_revision,
            # Estimated: the bar's end plus this account's publication delay.
            "available_at_utc": _utc_text(
                end + timedelta(minutes=self.config.publication_delay_minutes)
            ),
        }


def _bucket_minutes(timeframe: str) -> int:
    match = re.fullmatch(r"([1-9][0-9]{0,2})m", timeframe)
    if match is None or not 2 <= int(match.group(1)) <= 480:
        raise InvalidBarsQueryError("day-market bars come as 1m or 2m to 480m")
    return int(match.group(1))


def _check(argv: list[str]) -> int:
    """Live smoke test with the user's own keys: one small request, no secrets printed."""
    parser = argparse.ArgumentParser(prog="python -m services.market_data.alpaca check")
    parser.add_argument("--symbol", default=None)
    parser.add_argument("--date", type=date.fromisoformat, default=None)
    parser.add_argument("--label", default=None, help="use only the registered key with this label")
    args = parser.parse_args(argv)
    # Keys come from the Keys screen (labels in SIW_DATA_DIR, secrets in the OS keychain).
    from services.market_data.selection import (
        ProviderConfigError,
        default_credential_store,
        pooled_provider,
    )

    try:
        provider = pooled_provider(
            "alpaca",
            default_credential_store(),
            only=(lambda record: record.label == args.label) if args.label else None,
        )
    except ProviderConfigError as exc:
        print(json.dumps({"status": "error", "error": str(exc)}))
        return 2
    listings = {
        item["instrument"]["symbol"]: item["instrument"]["instrument_id"]
        for item in provider.instruments()
    }
    symbol = (args.symbol or next(iter(listings))).upper()
    instrument_id = listings.get(symbol)
    if instrument_id is None:
        print(json.dumps({"status": "error", "error": f"{symbol} is not in SIW_ALPACA_SYMBOLS"}))
        return 2
    day = args.date or (datetime.now(timezone.utc) - timedelta(days=1)).date()
    calendar = UsEquityCalendar("XNAS")
    window = calendar.window_for_date(day)
    while window is None:
        day -= timedelta(days=1)
        window = calendar.window_for_date(day)
    start = window.regular_open_utc
    query = BarsQuery(instrument_id, "1m", start, start + timedelta(minutes=30))
    try:
        result = provider.get_bars(query)
    except (
        ProviderAuthError,
        ProviderRateLimitError,
        ProviderUnavailableError,
        ProviderDataError,
        InvalidBarsQueryError,
    ) as exc:
        print(json.dumps({"status": "error", "error_type": type(exc).__name__, "error": str(exc)}))
        return 1
    coverage = result.coverage
    print(
        json.dumps(
            {
                "status": "ok",
                "source_id": coverage["source_id"],
                "symbol": symbol,
                "session_date": day.isoformat(),
                "range_utc": [coverage["requested_start_utc"], coverage["requested_end_utc"]],
                "bars": len(result.bars),
                "expected_minutes": coverage["expected_interval_count"],
                "missing_reasons": sorted({gap["reason"] for gap in coverage["missing_intervals"]}),
                "first_bar": result.bars[0] if result.bars else None,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] != ["check"]:
        print(
            "usage: python -m services.market_data.alpaca check [--symbol SPY] [--date YYYY-MM-DD]"
        )
        raise SystemExit(2)
    raise SystemExit(_check(sys.argv[2:]))
