from __future__ import annotations

import asyncio
import logging
import os
import re
import threading
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Iterable
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated, Any, Literal
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import FastAPI, Query, Request, WebSocket, WebSocketDisconnect
from fastapi import Path as PathParam
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from packages.contracts.validator import validate_document
from services.agents.commentary import ask_claude
from services.agents.store import AgentStore
from services.api.agent_routes import register_agent_routes
from services.api.backtest_routes import register_backtest_routes
from services.api.credential_routes import register_credential_routes
from services.api.indicator_assistant_routes import register_indicator_assistant_routes
from services.api.indicator_routes import register_indicator_routes
from services.api.journal_routes import register_import_routes, register_journal_routes
from services.api.live_routes import register_live_routes
from services.api.paper_routes import register_paper_routes
from services.api.parent_watch import parent_pid_from_env, start_parent_watch
from services.api.premarket_routes import (
    PremarketRunner,
    PremarketScans,
    premarket_scan_enabled,
    register_premarket_routes,
)
from services.api.review_routes import register_review_routes
from services.api.screener_routes import register_screener_routes
from services.api.screening_flow_routes import register_screening_flow_routes
from services.api.screening_news_auto import NEWS_WAIT_SECONDS as NEWS_AUTO_WAIT
from services.api.screening_news_auto import NewsAutoRunner, news_auto_enabled
from services.api.screening_news_routes import NewsChecks, register_screening_news_routes
from services.api.screening_off_exchange_routes import (
    OffExchangeChecks,
    finra_review_from,
    register_screening_off_exchange_routes,
)
from services.api.screening_prefetch import CandidatePrefetch, prefetch_enabled
from services.api.screening_routes import CONDITION_NAME as SCREENING_CONDITION_NAME
from services.api.screening_routes import DilutionChecks, register_screening_routes
from services.api.screening_script_routes import register_screening_script_routes
from services.api.screening_stage4 import DILUTION_WAIT_SECONDS as STAGE4_DILUTION_WAIT
from services.api.screening_stage4 import Stage4Runner, stage4_enabled
from services.api.screening_structure_routes import (
    LazyStructure,
    register_screening_structure_routes,
)
from services.api.strategy_research_routes import register_strategy_research_routes
from services.api.technique_card_routes import register_technique_card_routes
from services.assistant.conversion import call_convert_claude
from services.assistant.indicator import call_indicator_claude
from services.backtest.data_indicators import SURGE_HOLD
from services.backtest.jobs import BacktestRunner, DataLevelsLoader
from services.backtest.store import BacktestStore
from services.backtest.strategy import StrategyError
from services.credentials.catalog import adapter_settings
from services.credentials.pool import PooledProvider
from services.credentials.store import CredentialStore, KeyringSecretBackend, SecretStorageError
from services.custom_indicators.store import CustomIndicatorStore
from services.journal.ledger import account_positions
from services.journal.store import JournalStore
from services.live_trading.store import LiveOrderStore
from services.market_data.aggregation import AggregationError
from services.market_data.alpaca_stream import AlpacaRealtimeHub
from services.market_data.bars_service import MarketBarsService
from services.market_data.broker_common import BrokerConfigError, instrument_listing
from services.market_data.calendar import CalendarError, UsEquityCalendar
from services.market_data.daily import adjusted_bars
from services.market_data.filing_splits import (
    DIFFERENCE_KINDS,
    FilingSplits,
    FilingSplitsUnavailable,
    ProviderSplit,
    difference_document,
    filing_split_document,
    read_filing_splits,
    shared_data_dir,
    split_events,
    splits_path,
)
from services.market_data.instruments import market_of, parse_instrument
from services.market_data.kiwoom_account import NEW_YORK as KIWOOM_NEW_YORK
from services.market_data.kiwoom_account import (
    KiwoomAccountSession,
)
from services.market_data.kiwoom_account import (
    real_account_session as kiwoom_real_account_session,
)
from services.market_data.kiwoom_account import sync_domestic as kiwoom_sync_domestic
from services.market_data.kiwoom_account import sync_executions as kiwoom_sync
from services.market_data.kiwoom_account import sync_fees as kiwoom_sync_fees
from services.market_data.kiwoom_conditions import ConditionNotFoundError
from services.market_data.kiwoom_conditions import Connect as KiwoomConditionConnect
from services.market_data.kiwoom_quotes import KiwoomQuoteInfo
from services.market_data.kiwoom_quotes import market_quote as kiwoom_quote
from services.market_data.locations import market_data_dir_from_env
from services.market_data.market_router import MarketRouter
from services.market_data.meritz import market_quote as meritz_quote
from services.market_data.meritz_account import SEOUL
from services.market_data.meritz_account import account_snapshot as meritz_account_snapshot
from services.market_data.meritz_account import sync_executions as meritz_sync
from services.market_data.meritz_session import MeritzCredentials, MeritzSession
from services.market_data.meritz_session import session_for as meritz_session_for
from services.market_data.meritz_stream import MeritzRealtimeHub
from services.market_data.provider import (
    BarsQuery,
    BarsResult,
    InstrumentNotFoundError,
    InvalidBarsQueryError,
    MarketDataError,
    MarketDataProvider,
    ProviderAuthError,
    ProviderDataError,
    ProviderRateLimitError,
    ProviderUnavailableError,
)
from services.market_data.selection import build_adapter, chosen_provider, provider_from_env
from services.market_data.storage import (
    CachedMarketDataProvider,
    LocalMarketDataStore,
    StorageError,
)
from services.market_data.symbol_directory import (
    MAX_QUERY_LENGTH,
    MAX_RESULTS,
    SymbolDirectory,
    SymbolDirectoryUnavailableError,
    SymbolEntry,
    search_all,
)
from services.market_data.symbol_history import (
    SymbolHistory,
    pick_share_class,
    share_class_candidates,
)
from services.market_data.symbol_history import register as register_symbol_history
from services.market_data.tick_store import TickStore
from services.market_data.toss import TossConfig, TossMarketDataProvider
from services.market_data.toss_account import (
    account_snapshot,
    sellable_quantity,
    sync_executions,
)
from services.market_data.toss_info import (
    exchange_rate,
    korean_listings,
    korean_names,
    market_calendar,
    stock_info,
)
from services.market_data.toss_quotes import market_quote
from services.market_data.toss_rankings import stock_rankings
from services.market_data.toss_research import research_table
from services.market_data.toss_session import (
    DEFAULT_BASE_URL as DEFAULT_TOSS_URL,
)
from services.market_data.toss_session import (
    TossCredentials,
    TossSession,
    session_for,
)
from services.market_data.toss_stream import Connect, RealtimeHub, default_connect
from services.paper_trading.store import PaperOrderStore
from services.public_sources.finra import FinraCredential
from services.public_sources.sources import PublicSources
from services.review.claude import ask_for_report, convert_principles
from services.review.conversation import call_claude
from services.review.period_ai import ask_period_commentary
from services.review.store import ReviewStore
from services.screening.dilution import DilutionService
from services.screening.dilution import service_url as dilution_url
from services.screening.market_cap import Shares, shares_from_stock_info
from services.screening.news_service import NewsService
from services.screening.news_service import service_url as news_url
from services.screening.store import ScreeningStore
from services.screening.surge_hold import backtest_levels
from services.technique_cards.extract import Keys as TechniqueKeys
from services.technique_cards.library import Library, LibraryConfig
from services.technique_cards.service import TechniqueCards
from services.technique_cards.store import CardStore

LOG = logging.getLogger("siw.api")
FILING_COMPARE_SECONDS = 6 * 3600
# Alpaca names no split before about 2020 for the tickers checked (2026-11-04): asked anyway.
PROVIDER_SPLITS_SINCE = date(2000, 1, 1)
APP_NAME = "stock-intelligence-workstation-api"
# US tickers start with a letter; Korean KRX codes are six characters starting with a digit.
REALTIME_SYMBOL = re.compile(r"^([A-Z][A-Z0-9.]{0,9}|[0-9][0-9A-Z]{5})$")
MAX_REALTIME_SYMBOLS = 45
MAX_TICKS_RETURNED = 5_000
APP_VERSION = "0.4.0-dev"
API_VERSION = "v1"
DEFAULT_CORS_ORIGINS = (
    "http://127.0.0.1:5173",
    "http://localhost:5173",
    "tauri://localhost",
)
# The Electron shell serves the screen from this origin (ADR 0028). It is allowed even
# when SIW_CORS_ORIGINS replaces the defaults: no web page can send a siw:// origin.
APP_SHELL_ORIGINS = ("siw://app",)
REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")
MAX_SESSION_LIST = 120


def _cors_origins() -> list[str]:
    configured = os.getenv("SIW_CORS_ORIGINS")
    origins = (
        list(DEFAULT_CORS_ORIGINS)
        if configured is None
        else [origin.strip() for origin in configured.split(",") if origin.strip()]
    )
    return origins + [origin for origin in APP_SHELL_ORIGINS if origin not in origins]


def _incoming_request_id(request: Request) -> str:
    # Echo a caller's ID only when it is short and log-safe; otherwise mint one.
    value = request.headers.get("X-Request-ID")
    if value is not None and REQUEST_ID_PATTERN.fullmatch(value):
        return value
    return str(uuid4())


def _request_id(request: Request) -> str:
    value = getattr(request.state, "request_id", None)
    return value if isinstance(value, str) else str(uuid4())


def _unexpected_error_response(request: Request, exc: BaseException) -> JSONResponse:
    """A 500 for an error nothing else handled: details go to the log, never to the client.

    The request ID ties the log line to the envelope the caller saw. Only the method and
    path are logged, not the query string or body, which can carry account details.
    """
    LOG.error(
        "unexpected error %s %s (request %s)",
        request.method,
        request.url.path,
        _request_id(request),
        exc_info=(type(exc), exc, exc.__traceback__),
    )
    return _error_response(request, 500, "internal_error", "Internal server error")


def _error_response(request: Request, status_code: int, code: str, message: str) -> JSONResponse:
    request_id = _request_id(request)
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "request_id": request_id,
            }
        },
        # Server errors bypass the request-ID middleware, so set the header here too.
        headers={"X-Request-ID": request_id},
    )


def _default_market_data_provider(credentials: CredentialStore | None) -> MarketDataProvider:
    upstream = provider_from_env(credentials)
    market_dir = market_data_dir_from_env()
    if market_dir is None:
        return upstream
    return CachedMarketDataProvider(upstream, LocalMarketDataStore(market_dir), origin="api")


class _LazyCredentials:
    """Open the key registry on first use; None when no data directory is configured."""

    def __init__(self, store: CredentialStore | None) -> None:
        self._store = store
        self._lock = threading.Lock()

    def get(self) -> CredentialStore | None:
        with self._lock:
            if self._store is None:
                configured = os.getenv("SIW_DATA_DIR", "").strip()
                if configured:
                    self._store = CredentialStore(Path(configured), KeyringSecretBackend())
            return self._store


class _LazyProvider:
    """Build the default provider on first use, so importing the module has no side effects."""

    def __init__(
        self,
        provider: MarketDataProvider | None,
        credentials: Callable[[], CredentialStore | None],
        korean: Callable[[], MarketDataProvider | None],
    ) -> None:
        self._provider = provider
        self._credentials = credentials
        self._korean = korean
        self._router: MarketRouter | None = None
        self._lock = threading.Lock()

    def get(self) -> MarketRouter:
        with self._lock:
            if self._router is None:
                us = self._provider or _default_market_data_provider(self._credentials())
                self._router = MarketRouter(us, self._korean)
            return self._router

    def key_status(self) -> dict[str, dict[str, object]]:
        """Per-key runtime state when the provider is served through registered keys."""
        upstream = getattr(self.get(), "upstream", self.get())
        return upstream.status() if isinstance(upstream, PooledProvider) else {}


class _LazySymbols:
    """The symbol directory of the running provider, when it offers one and data is kept."""

    def __init__(
        self,
        directory: SymbolDirectory | None,
        provider: _LazyProvider,
        toss: Callable[[], TossSession | None],
        korean: SymbolDirectory | None = None,
    ) -> None:
        self._directory = directory
        self._provider = provider
        self._toss = toss
        self._injected_korean = korean
        self._korean_directory: SymbolDirectory | None = None
        self._lock = threading.Lock()

    def _korean_names(self) -> dict[str, str]:
        session = self._toss()
        return korean_names(session) if session is not None else {}

    def get(self) -> SymbolDirectory | None:
        with self._lock:
            if self._directory is None:
                configured = os.getenv("SIW_DATA_DIR", "").strip()
                upstream = self._provider.get()
                list_assets = getattr(upstream, "list_assets", None)
                if configured and list_assets is not None:
                    self._directory = SymbolDirectory(
                        Path(configured),
                        upstream.source_id,
                        list_assets,
                        local_names=self._korean_names,
                    )
            return self._directory

    def korean(self) -> SymbolDirectory | None:
        """Korean listings (KOSPI, KOSDAQ) from Toss, when a Toss key is registered."""
        with self._lock:
            if self._korean_directory is None and self._injected_korean is None:
                configured = os.getenv("SIW_DATA_DIR", "").strip()
                if configured and self._toss() is not None:
                    self._korean_directory = SymbolDirectory(
                        Path(configured), "toss-kr", self._korean_listings
                    )
            return self._injected_korean or self._korean_directory

    def _korean_listings(self) -> list[dict[str, str]]:
        session = self._toss()
        if session is None:
            raise SymbolDirectoryUnavailableError("no enabled real-account Toss key")
        return korean_listings(session)

    def searchable(self) -> list[SymbolDirectory]:
        return [item for item in (self.get(), self.korean()) if item is not None]

    def known(self) -> dict[str, SymbolEntry]:
        """US and Korean listings known on disk (never triggers a provider request)."""
        merged: dict[str, SymbolEntry] = {}
        for directory in (self.get(), self.korean()):
            if directory is not None:
                merged.update(directory.known())
        return merged


def _toss_credentials(credentials: CredentialStore | None) -> TossCredentials | None:
    """The first enabled real-account Toss key on the Keys screen."""
    if credentials is None:
        return None
    for record in credentials.list("toss"):
        if record.enabled and record.environment == "real":
            secrets = credentials.secrets(record)
            base_url = os.getenv("SIW_TOSS_BASE_URL", DEFAULT_TOSS_URL).strip().rstrip("/")
            return TossCredentials(secrets["client_id"], secrets["client_secret"], base_url)
    return None


class _LazyBoats:
    """Day-market bars (ADR 0030): an Alpaca adapter on the first enabled Alpaca key,
    whichever provider serves the charts. Rebuilt when that key changes."""

    def __init__(self, credentials: Callable[[], CredentialStore | None]) -> None:
        self._credentials = credentials
        self._key: tuple[str, str] | None = None
        self._adapter: Any = None
        self._lock = threading.Lock()

    def get(self) -> Any:
        store = self._credentials()
        if store is None:
            return None
        record = next((item for item in store.list("alpaca") if item.enabled), None)
        if record is None:
            return None
        secrets = store.secrets(record)
        key = (secrets["api_key_id"], secrets["api_secret_key"])
        with self._lock:
            if self._adapter is None or self._key != key:
                settings = adapter_settings(os.environ, "alpaca", secrets, record.environment)
                self._adapter = build_adapter("alpaca", settings)
                self._key = key
            return self._adapter


def _alpaca_stream_keys(credentials: CredentialStore | None) -> tuple[str, str] | None:
    """Key ID and secret of the first enabled Alpaca key, for the live-bar stream (ADR 0063)."""
    if credentials is None:
        return None
    record = next((item for item in credentials.list("alpaca") if item.enabled), None)
    if record is None:
        return None
    secrets = credentials.secrets(record)
    return secrets["api_key_id"], secrets["api_secret_key"]


def _kiwoom_session(credentials: CredentialStore | None) -> KiwoomAccountSession | None:
    """A read-only account session of the first enabled real-account Kiwoom key."""
    return None if credentials is None else kiwoom_real_account_session(credentials)


def _meritz_session(credentials: CredentialStore | None) -> MeritzSession | None:
    """The shared read-only session of the first enabled real-account Meritz key."""
    if credentials is None:
        return None
    for record in credentials.list("meritz"):
        if record.enabled and record.environment == "real":
            secrets = credentials.secrets(record)
            try:
                return meritz_session_for(
                    MeritzCredentials(
                        secrets["app_key"], secrets["app_secret"], secrets["mac_address"]
                    )
                )
            except BrokerConfigError as exc:
                raise SecretStorageError(
                    f"{exc}; enter the Meritz key {record.label!r} again"
                ) from exc
    return None


def _toss_session(credentials: CredentialStore | None) -> TossSession | None:
    """The shared session of that key (one token per key for the whole process)."""
    found = _toss_credentials(credentials)
    return session_for(found) if found is not None else None


class _LazyKoreanProvider:
    """Toss bars for Korean listings, cached like any provider when SIW_DATA_DIR is set."""

    def __init__(
        self,
        provider: MarketDataProvider | None,
        credentials: Callable[[], CredentialStore | None],
    ) -> None:
        self._provider = provider
        self._credentials = credentials
        self._key: tuple[str, str] | None = None
        self._lock = threading.Lock()

    def get(self) -> MarketDataProvider | None:
        with self._lock:
            if self._provider is not None and self._key is None:
                return self._provider  # injected
            found = _toss_credentials(self._credentials())
            if found is None:
                return None
            key = (found.client_id, found.client_secret)
            if self._provider is None or self._key != key:
                adapter = TossMarketDataProvider(
                    TossConfig(
                        client_id=found.client_id,
                        client_secret=found.client_secret,
                        base_url=found.base_url,
                        market="KR",
                    )
                )
                market_dir = market_data_dir_from_env()
                self._provider = (
                    CachedMarketDataProvider(adapter, LocalMarketDataStore(market_dir))
                    if market_dir is not None
                    else adapter
                )
                self._key = key
            return self._provider


class _LazyJournal:
    """Open the journal store on first use; None when no data directory is configured."""

    def __init__(self, store: JournalStore | None) -> None:
        self._store = store
        self._lock = threading.Lock()

    def get(self) -> JournalStore | None:
        with self._lock:
            if self._store is None:
                configured = os.getenv("SIW_DATA_DIR", "").strip()
                if configured:
                    self._store = JournalStore(Path(configured))
            return self._store


class _LazyBacktests:
    """Open the backtest store and start its runner on first use (needs SIW_DATA_DIR)."""

    def __init__(
        self,
        runner: BacktestRunner | None,
        provider: Callable[[], MarketDataProvider],
        clock: Callable[[], datetime],
        indicators: Callable[[], CustomIndicatorStore | None] = lambda: None,
    ) -> None:
        self._runner = runner
        self._provider = provider
        self._indicators = indicators
        self._clock = clock
        self._lock = threading.Lock()

    def get(self) -> BacktestRunner | None:
        with self._lock:
            if self._runner is None:
                configured = os.getenv("SIW_DATA_DIR", "").strip()
                if configured:
                    store = BacktestStore(Path(configured) / "backtests.sqlite3", self._clock)
                    self._runner = BacktestRunner(
                        store,
                        lambda: MarketBarsService(self._provider()).get_bars,
                        get_adjusted=lambda: getattr(
                            self._provider(), "get_adjusted_daily_bars", None
                        ),
                        indicators=self._indicators,
                        data_levels=self._data_levels(Path(configured)),
                    )
            return self._runner

    def started(self) -> BacktestRunner | None:
        return self._runner

    def _data_levels(self, data_dir: Path) -> DataLevelsLoader:
        """시세 유지선·피보나치 for backtest operands (ADR 0057), from the condition record
        and the run's own daily price adjustment."""
        calendar = UsEquityCalendar("XNAS")

        def load(
            indicator: str,
            instrument_id: str,
            first: date,
            last: date,
            adjustment: str,
            as_of: datetime | None,
        ) -> tuple[dict[str, dict[str, float]], list[str]]:
            if indicator != SURGE_HOLD:
                raise StrategyError(f"unknown data indicator {indicator!r}")
            parsed = parse_instrument(instrument_id)
            if parsed is None or not instrument_id.startswith("us:"):
                return {}, [f"{indicator}: only US listings have condition records"]
            provider = self._provider()

            def get_bars(query: BarsQuery) -> BarsResult:
                if adjustment == "raw":
                    return MarketBarsService(provider).get_bars(query)
                return adjusted_bars(provider, query, adjustment)

            return backtest_levels(
                data_dir,
                calendar,
                instrument_id.split(":")[1].upper(),
                instrument_id,
                first,
                last,
                SCREENING_CONDITION_NAME,
                get_bars,
                as_of or self._clock(),
            )

        return load


class _LazyScreening:
    """Open screening.sqlite3 on first use (needs SIW_DATA_DIR)."""

    def __init__(self, clock: Callable[[], datetime]) -> None:
        self._clock = clock
        self._store: ScreeningStore | None = None
        self._lock = threading.Lock()

    @staticmethod
    def data_dir() -> Path | None:
        configured = os.getenv("SIW_DATA_DIR", "").strip()
        return Path(configured) if configured else None

    def get(self) -> ScreeningStore | None:
        with self._lock:
            root = self.data_dir()
            if self._store is None and root is not None:
                self._store = ScreeningStore(root / "screening.sqlite3", self._clock)
            return self._store


class _LazyAgents:
    """Open the Agent analysis store on first use (needs SIW_DATA_DIR)."""

    def __init__(self, store: AgentStore | None, clock: Callable[[], datetime]) -> None:
        self._store = store
        self._clock = clock
        self._lock = threading.Lock()

    def get(self) -> AgentStore | None:
        with self._lock:
            if self._store is None:
                configured = os.getenv("SIW_DATA_DIR", "").strip()
                if configured:
                    self._store = AgentStore(Path(configured) / "agents.sqlite3", self._clock)
            return self._store


class _LazyReview:
    """Open the trade review store on first use (needs SIW_DATA_DIR; ADR 0042)."""

    def __init__(self, store: ReviewStore | None, clock: Callable[[], datetime]) -> None:
        self._store = store
        self._clock = clock
        self._lock = threading.Lock()

    def get(self) -> ReviewStore | None:
        with self._lock:
            if self._store is None:
                configured = os.getenv("SIW_DATA_DIR", "").strip()
                if configured:
                    self._store = ReviewStore(Path(configured) / "review.sqlite3", self._clock)
            return self._store


class _LazyIndicators:
    """Open the custom indicator store on first use (needs SIW_DATA_DIR)."""

    def __init__(self, store: CustomIndicatorStore | None, clock: Callable[[], datetime]) -> None:
        self._store = store
        self._clock = clock
        self._lock = threading.Lock()

    def get(self) -> CustomIndicatorStore | None:
        with self._lock:
            if self._store is None:
                configured = os.getenv("SIW_DATA_DIR", "").strip()
                if configured:
                    self._store = CustomIndicatorStore(
                        Path(configured) / "indicators.sqlite3", self._clock
                    )
            return self._store


class _LazyPublicSources:
    """Open the SEC/FINRA cache on first use (needs SIW_DATA_DIR; ADR 0024)."""

    def __init__(
        self,
        sources: PublicSources | None,
        clock: Callable[[], datetime],
        credentials: Callable[[], CredentialStore | None],
    ) -> None:
        self._sources = sources
        self._clock = clock
        self._credentials = credentials
        self._lock = threading.Lock()

    def get(self) -> PublicSources | None:
        with self._lock:
            if self._sources is None:
                configured = os.getenv("SIW_DATA_DIR", "").strip()
                if configured:
                    self._sources = PublicSources(
                        Path(configured) / "public_sources.sqlite3",
                        self._clock,
                        user_agent=lambda: os.getenv("SIW_SEC_USER_AGENT"),
                        finra_credential=lambda: _finra_credential(self._credentials()),
                    )
            return self._sources


def _finra_credential(credentials: CredentialStore | None) -> FinraCredential | None:
    """The first enabled FINRA API credential on the Keys screen."""
    if credentials is None:
        return None
    for record in credentials.list("finra"):
        if record.enabled:
            secrets = credentials.secrets(record)
            return FinraCredential(secrets["client_id"], secrets["client_secret"])
    return None


def _openrouter_key(credentials: CredentialStore | None) -> str | None:
    """The first enabled OpenRouter key on the Keys screen (technique card fallback)."""
    if credentials is None:
        return None
    for record in credentials.list("openrouter"):
        if record.enabled:
            return credentials.secrets(record)["api_key"]
    return None


class _LazyTechniqueCards:
    """Technique sources and cards (ADR 0056 L1·L2): needs SIW_DATA_DIR and the SIW_KL_* setup."""

    def __init__(self, clock: Callable[[], datetime]) -> None:
        self._clock = clock
        self._service: TechniqueCards | None = None
        self._lock = threading.Lock()

    def get(self) -> TechniqueCards | None:
        with self._lock:
            if self._service is None:
                configured = os.getenv("SIW_DATA_DIR", "").strip()
                config = LibraryConfig.from_env()
                if not configured or config is None:
                    return None
                root = Path(configured)
                store = CardStore(root / "technique_cards.sqlite3", self._clock)
                store.fail_running_jobs()
                # Third-party text stays outside the checkout (ADR 0056 §2), not under data/.
                cache = os.getenv("SIW_KL_CACHE_DIR", "").strip()
                library = Library(
                    config,
                    Path(cache) if cache else Path.home() / "Library/Caches/siw/technique_sources",
                )
                self._service = TechniqueCards(library, store)
            return self._service


def _claude_key(credentials: CredentialStore | None) -> str | None:
    """The first enabled Claude (Anthropic) key on the Keys screen."""
    if credentials is None:
        return None
    for record in credentials.list("anthropic"):
        if record.enabled:
            return credentials.secrets(record)["api_key"]
    return None


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def create_app(
    market_data_provider: MarketDataProvider | None = None,
    *,
    journal_store: JournalStore | None = None,
    credential_store: CredentialStore | None = None,
    symbol_directory: SymbolDirectory | None = None,
    toss_session: Callable[[], TossSession | None] | None = None,
    kiwoom_session: Callable[[], KiwoomAccountSession | None] | None = None,
    kiwoom_conditions_connect: KiwoomConditionConnect | None = None,
    meritz_session: Callable[[], MeritzSession | None] | None = None,
    overnight_source: Callable[[], Any] | None = None,
    symbol_history: SymbolHistory | None = None,
    tick_store: TickStore | None = None,
    korean_provider: MarketDataProvider | None = None,
    korean_directory: SymbolDirectory | None = None,
    realtime_connect: Connect | None = None,
    alpaca_stream_keys: Callable[[], tuple[str, str] | None] | None = None,
    backtest_runner: BacktestRunner | None = None,
    agent_store: AgentStore | None = None,
    review_store: ReviewStore | None = None,
    agent_ask: Callable[..., dict[str, Any]] = ask_claude,
    review_ask: Callable[..., dict[str, Any]] = ask_for_report,
    review_converse: Callable[..., dict[str, Any]] = call_claude,
    review_convert: Callable[..., dict[str, Any]] = convert_principles,
    review_period_ask: Callable[..., dict[str, Any]] = ask_period_commentary,
    indicator_converse: Callable[..., dict[str, Any]] = call_indicator_claude,
    strategy_converse: Callable[..., dict[str, Any]] = call_indicator_claude,
    strategy_convert: Callable[..., dict[str, Any]] = call_convert_claude,
    indicator_store: CustomIndicatorStore | None = None,
    public_sources: PublicSources | None = None,
    clock: Callable[[], datetime] = _utc_now,
) -> FastAPI:
    credentials = _LazyCredentials(credential_store)
    korean = _LazyKoreanProvider(korean_provider, credentials.get)
    provider = _LazyProvider(market_data_provider, credentials.get, korean.get)
    toss = toss_session or (lambda: _toss_session(credentials.get()))
    kiwoom = kiwoom_session or (lambda: _kiwoom_session(credentials.get()))
    meritz = meritz_session or (lambda: _meritz_session(credentials.get()))
    boats = overnight_source or _LazyBoats(credentials.get).get
    symbols = _LazySymbols(symbol_directory, provider, toss, korean_directory)
    ticks_holder: list[TickStore | None] = [tick_store]

    def ticks() -> TickStore | None:
        if ticks_holder[0] is None:
            market_dir = market_data_dir_from_env()
            if market_dir is not None:
                ticks_holder[0] = TickStore(market_dir)
        return ticks_holder[0]

    # Ticker changes and delistings (ADR 0033), from the Alpaca key when there is one.
    history_holder: list[SymbolHistory | None] = [symbol_history]
    register_symbol_history(symbol_history)

    def history() -> SymbolHistory | None:
        if history_holder[0] is None:
            configured = os.getenv("SIW_DATA_DIR", "").strip()
            try:
                adapter = boats()
            except SecretStorageError:
                return None
            if configured and adapter is not None and hasattr(adapter, "symbol_history"):
                history_holder[0] = SymbolHistory(
                    Path(configured), "alpaca", adapter.symbol_history
                )
                register_symbol_history(history_holder[0])
        return history_holder[0]

    listed_cache: dict[str, Any] = {"at": -1e9}

    def listed() -> tuple[dict[str, tuple[str, str]], dict[str, str]]:
        """US ticker -> (instrument ID, venue) and Korean code -> ID, refreshed each
        minute (a sync resolves tens of thousands of trades)."""
        if time.monotonic() - listed_cache["at"] > 60:
            us: dict[str, tuple[str, str]] = {}
            kr: dict[str, str] = {}
            for instrument_id, entry in symbols.known().items():
                if entry.korean:
                    kr.setdefault(entry.symbol, instrument_id)
                else:
                    us.setdefault(entry.symbol, (instrument_id, entry.venue))
            for item in provider.get().instruments():  # configured instruments first
                ref = item["instrument"]
                us[str(ref["symbol"]).upper()] = (str(ref["instrument_id"]), str(ref["venue"]))
            listed_cache.update(at=time.monotonic(), us=us, kr=kr)
        return listed_cache["us"], listed_cache["kr"]

    def traded_on(ticker: str, on: date) -> bool:
        """Whether SIP has a daily bar (exchange trades) for `ticker` on `on`."""
        try:
            adapter = boats()
        except SecretStorageError:
            return False
        if adapter is None:
            return False
        start = datetime(on.year, on.month, on.day, tzinfo=timezone.utc)
        query = BarsQuery(f"us:{ticker.lower()}:xnas:2026", "1d", start, start + timedelta(days=1))
        try:
            return bool(adapter.get_daily_bars(query).bars)
        except (MarketDataError, ValueError):
            return False

    def instrument_for(symbol: str, currency: str = "USD", on: date | None = None) -> str | None:
        """Instrument ID of a US ticker (USD) or Korean code (KRW).

        US: configured instruments first, then the directory. With the trade date `on`,
        ticker changes and delistings are followed (ADR 0033).
        """
        us, kr = listed()
        if currency == "KRW":
            return kr.get(symbol)
        candidates = share_class_candidates(symbol)
        if candidates:
            # Kiwoom's SI-A: Alpaca's SI.PRA (preferred) or SI.A (class); never guessed.
            chosen = pick_share_class(
                candidates,
                lambda ticker: ticker in us,
                None if on is None else (lambda ticker: traded_on(ticker, on)),
            )
            if chosen is None:
                return None
            symbol = chosen
        found = history() if on is not None else None
        if found is None or on is None:
            return us[symbol][0] if symbol in us else None
        try:
            resolved = found.resolve(
                symbol, on, lambda ticker: us[ticker][1] if ticker in us else None
            )
        except (MarketDataError, OSError, ValueError):
            return us[symbol][0] if symbol in us else None
        if resolved.kind != "delisted":
            return us[resolved.symbol][0]
        candidate = f"us:{resolved.symbol.lower()}:{resolved.venue.lower()}:2026"
        return candidate if parse_instrument(candidate) is not None else None

    def toss_history_instrument(symbol: str, on: date) -> str | None:
        """A Toss US symbol missing from the directory: today's ticker (often OTC after a
        delisting), traced back to the ticker traded on `on` and resolved (ADR 0033)."""
        found = history()
        if found is None:
            return None
        try:
            traded = found.traded_as(symbol, on)
        except (MarketDataError, OSError, ValueError):
            return None
        return instrument_for(traded, "USD", on)

    def listing_for(symbol: str) -> dict[str, Any] | None:
        """The listing of a broker's US ticker, as search shows it; None when the app's
        own lookup does not know it (a condition row is then not chartable)."""
        instrument_id = instrument_for(symbol)
        if instrument_id is None:
            return None
        for item in provider.get().instruments():
            if item["instrument"]["instrument_id"] == instrument_id:
                return dict(item)
        directory = symbols.get()
        entry = directory.lookup(instrument_id) if directory is not None else None
        return directory.listing(entry) if directory is not None and entry is not None else None

    def company_name_for(instrument_id: str) -> str | None:
        """The company name the symbol directory keeps (the listing has none); None when
        the directory is not loaded or does not know the instrument. Never fetches."""
        directory = symbols.get()
        entry = directory.lookup(instrument_id) if directory is not None else None
        name = " ".join(entry.name.split()) if entry is not None else ""
        return name or None

    def sync_recent(since: str) -> dict[str, object] | None:
        session, store = toss(), journal.get()
        if session is None or store is None:
            return None
        return sync_executions(
            session, store, instrument_for, clock, since, toss_history_instrument
        )

    hub = RealtimeHub(
        toss,
        ticks=ticks,
        instrument_for=instrument_for,
        sync_ledger=sync_recent,
        connect=realtime_connect or default_connect,
        now=clock,
    )
    alpaca_hub = AlpacaRealtimeHub(
        alpaca_stream_keys or (lambda: _alpaca_stream_keys(credentials.get())),
        instrument_for=instrument_for,
        connect=realtime_connect or default_connect,
        now=clock,
    )
    meritz_hub = MeritzRealtimeHub(
        meritz,
        ticks=ticks,
        instrument_for=instrument_for,
        connect=realtime_connect or default_connect,
        now=clock,
    )
    journal = _LazyJournal(journal_store)
    custom_indicators = _LazyIndicators(indicator_store, clock)
    backtests = _LazyBacktests(backtest_runner, provider.get, clock, custom_indicators.get)
    agents = _LazyAgents(agent_store, clock)
    review = _LazyReview(review_store, clock)
    sources = _LazyPublicSources(public_sources, clock, credentials.get)

    @asynccontextmanager
    async def lifespan(_application: FastAPI) -> AsyncIterator[None]:
        # Under a server, open the fixture and cache at startup so misconfiguration fails
        # fast; clients that skip lifespan events still get the provider on first request.
        provider.get()
        parent_pid = parent_pid_from_env()
        parent_watch = start_parent_watch(parent_pid) if parent_pid is not None else None
        # After the close, read the day's candidates' closed sessions ahead (ADR 0052 §5).
        prefetch = (
            CandidatePrefetch(
                store=screening.get,
                structure=structure.get,
                data_dir=screening.data_dir,
                trades=boats,
                clock=clock,
                condition_name=SCREENING_CONDITION_NAME,
            ).start()
            if prefetch_enabled()
            else None
        )
        # Stage 4 (ADR 0057 §4): dilution (rules only) and check D once stage 2 passed.
        stage4 = (
            Stage4Runner(
                store=screening.get,
                data_dir=screening.data_dir,
                listing_for=listing_for,
                dilution=DilutionChecks(
                    clock=clock,
                    dilution_service=lambda: DilutionService(dilution_url()),
                    wait_seconds=STAGE4_DILUTION_WAIT,
                ),
                off_exchange=OffExchangeChecks(finra_review=finra_review, clock=clock),
                structure=structure.get,
                trades=boats,
                clock=clock,
                condition_name=SCREENING_CONDITION_NAME,
            ).start()
            if stage4_enabled()
            else None
        )
        # Stage 2 (ADR 0057, 2026-11-23 decision 184): a news check once a session for
        # every candidate, before the user opens it in the panel.
        news_auto = (
            NewsAutoRunner(
                store=screening.get,
                data_dir=screening.data_dir,
                listing_for=listing_for,
                news=NewsChecks(
                    clock=clock,
                    news_service=lambda: NewsService(news_url()),
                    wait_seconds=NEWS_AUTO_WAIT,
                    read_shares=lambda symbol, instrument_id: toss_shares(symbol, instrument_id),
                    get_bars=lambda: MarketBarsService(provider.get()).get_bars,
                    company_name=company_name_for,
                ),
                clock=clock,
                condition_name=SCREENING_CONDITION_NAME,
            ).start()
            if news_auto_enabled()
            else None
        )
        # Premarket movers from Alpaca SIP, while Kiwoom's premarket list is empty (ADR 0071).
        premarket = PremarketRunner(premarket_scans).start() if premarket_scan_enabled() else None
        yield
        if premarket is not None:
            premarket.set()
        if news_auto is not None:
            news_auto.set()
        if stage4 is not None:
            stage4.set()
        if prefetch is not None:
            prefetch.set()
        if parent_watch is not None:
            parent_watch.set()
        store = ticks_holder[0]
        if store is not None:
            store.flush()  # ticks still in memory when the server stops
        runner = backtests.started()
        if runner is not None:
            runner.stop()  # a run in progress is cancelled, not left half-written

    application = FastAPI(title=APP_NAME, version=APP_VERSION, lifespan=lifespan)

    async def unexpected_errors_inside_cors(
        request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Exception handlers for `Exception` run outside every middleware, so their
        # response lacks CORS headers and a browser reports only a network failure.
        # Converting the error here, inside CORSMiddleware, keeps the envelope readable.
        try:
            return await call_next(request)
        except Exception as exc:
            return _unexpected_error_response(request, exc)

    application.add_middleware(BaseHTTPMiddleware, dispatch=unexpected_errors_inside_cors)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Accept", "Content-Type", "X-Request-ID"],
    )

    @application.middleware("http")
    async def add_request_id(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request_id = _incoming_request_id(request)
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    @application.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = "not_found" if exc.status_code == 404 else "http_error"
        message = "Resource not found" if exc.status_code == 404 else "Request failed"
        return _error_response(request, exc.status_code, code, message)

    @application.exception_handler(RequestValidationError)
    async def validation_error(request: Request, _exc: RequestValidationError) -> JSONResponse:
        return _error_response(request, 422, "validation_error", "Request validation failed")

    @application.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        return _unexpected_error_response(request, exc)

    @application.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.get("/version")
    async def version() -> dict[str, str]:
        return {
            "name": APP_NAME,
            "api_version": API_VERSION,
            "app_version": APP_VERSION,
        }

    @application.get("/v1/market/instruments", response_model=None)
    def market_instruments() -> Response:
        document = {
            "kind": "market_instruments_response",
            "schema_version": "0.1",
            "instruments": provider.get().instruments(),
        }
        validate_document(document)
        return JSONResponse(content=document)

    provider_split_cache: dict[str, tuple[float, list[ProviderSplit]]] = {}

    def provider_splits(ticker: str) -> list[ProviderSplit] | None:
        """Alpaca's splits of a ticker, or None without an answer (kept for 6 hours)."""
        cached = provider_split_cache.get(ticker)
        if cached is not None and time.monotonic() - cached[0] < FILING_COMPARE_SECONDS:
            return cached[1]
        try:
            adapter = boats()
            if adapter is None or not hasattr(adapter, "split_actions"):
                return None
            today = datetime.now(ZoneInfo("America/New_York")).date()
            actions: list[ProviderSplit] = adapter.split_actions(
                ticker, PROVIDER_SPLITS_SINCE, today
            )
        except (MarketDataError, SecretStorageError):
            return None
        provider_split_cache[ticker] = (time.monotonic(), actions)
        return actions

    @application.get("/v1/market/filing-splits", response_model=None)
    def market_filing_splits(
        instrument_id: Annotated[str, Query(min_length=1, max_length=64)],
    ) -> Response:
        """Splits of a US listing: Alpaca's, and the dilution analyzer's filing readings
        next to them (ADR 0046).

        A difference names neither side wrong. Only Alpaca's splits are used for a price:
        the chart scales a dilution price by those after its filing date, as its candles are.
        """
        parts = instrument_id.split(":")
        ticker = parts[1].upper() if len(parts) == 4 and parts[0] == "us" else None
        root = shared_data_dir()
        document: dict[str, Any] = {
            "kind": "filing_splits_response",
            "schema_version": "0.1",
            "instrument_id": instrument_id,
            "status": "not_checked" if ticker else "unavailable",
            "filings_from": None,
            "as_of": None,
            "rows": [],
            "compared_with": None,
            "differences": [],
            "events": [],
        }
        if ticker is None:
            validate_document(document)
            return JSONResponse(content=document)
        filing: FilingSplits | None = None
        if root is None:
            document["status"] = "unavailable"
        else:
            try:
                filing = read_filing_splits(splits_path(root), ticker)
            except FilingSplitsUnavailable as exc:
                LOG.warning("filing splits unavailable: %s", exc)
                document["status"] = "unavailable"
            else:
                document.update(
                    status=filing.status,
                    filings_from=filing.filings_from.isoformat() if filing.filings_from else None,
                    as_of=filing.as_of.isoformat() if filing.as_of else None,
                    rows=[filing_split_document(row) for row in filing.rows],
                )
        actions = provider_splits(ticker)
        if actions is not None:
            document["compared_with"] = "alpaca-corporate-actions"
        events = split_events(filing, actions or [])
        if actions is None:
            events = [event for event in events if event.provider is None]
        document["events"] = [difference_document(event) for event in events]
        if filing is not None and filing.status == "found" and actions is not None:
            document["differences"] = [
                difference_document(event) for event in events if event.kind in DIFFERENCE_KINDS
            ]
        validate_document(document)
        return JSONResponse(content=document)

    @application.get("/v1/market/symbols", response_model=None)
    def market_symbols(
        request: Request,
        q: Annotated[str, Query(max_length=MAX_QUERY_LENGTH)] = "",
        limit: Annotated[int, Query(ge=1, le=MAX_RESULTS)] = 20,
    ) -> Response:
        """US and Korean listings whose ticker, code or company name matches `q`."""
        directories = symbols.searchable()
        if not directories:
            return _error_response(
                request,
                404,
                "symbol_search_unavailable",
                "the current data provider offers no symbol list, or SIW_DATA_DIR is not set",
            )
        try:
            found, fetched_at, stale = search_all(directories, q, limit)
        except SymbolDirectoryUnavailableError as exc:
            return _error_response(request, 503, "symbol_directory_unavailable", str(exc))
        document = {
            "kind": "symbol_search_response",
            "schema_version": "0.1",
            "query": q,
            "source_id": directories[0].source_id,
            "fetched_at_utc": fetched_at,
            "stale": stale,
            "results": [
                {
                    "listing": directory.listing(entry),
                    "name": entry.name,
                    "local_name": entry.local_name,
                }
                for directory, entry in found
            ]
            + history_results(q, directories, {entry.instrument_id for _d, entry in found}),
        }
        validate_document(document)
        return JSONResponse(content=document)

    def history_results(
        query: str, directories: list[Any], shown: set[str]
    ) -> list[dict[str, Any]]:
        """ADR 0033: the ticker an old ticker was renamed to, and delisted instruments
        seen in trades. Only stored files are read here, never the provider."""
        wanted = query.strip().upper()
        found = history() if wanted else None  # builds the object; fetches nothing
        if found is None or not wanted:
            return []
        results: list[dict[str, Any]] = []
        renamed = found.renamed_to(wanted)
        us, _kr = listed()
        if renamed is not None and renamed in us and us[renamed][0] not in shown:
            entry = directories[0].lookup(us[renamed][0])
            if entry is not None:
                results.append(
                    {
                        "listing": directories[0].listing(entry),
                        "name": entry.name,
                        "local_name": entry.local_name,
                        "former_symbol": wanted,
                    }
                )
        for item in found.delisted_instruments():
            if not item.symbol.startswith(wanted) or item.instrument_id in shown:
                continue
            listing = instrument_listing(
                item.symbol, item.venue, "symbol-history", "symbol-history-r1", "symbol-history"
            )
            results.append(
                {
                    "listing": listing,
                    "name": item.name or item.symbol,
                    "local_name": None,
                    "status": "delisted",
                    "last_trade_date": item.asof.isoformat(),
                    "moved_to": item.moved_to,
                }
            )
            if len(results) >= 10:
                break
        return results

    def toss_read(request: Request, read: Callable[[TossSession], dict[str, object]]) -> Response:
        """Run one on-demand Toss read and map its failures to the API's error envelope."""
        return broker_read(request, toss, "Toss", read)

    def broker_read(
        request: Request,
        open_session: Callable[[], Any],
        broker: str,
        read: Callable[[Any], dict[str, object]],
    ) -> Response:
        try:
            session = open_session()
        except SecretStorageError as exc:
            return _error_response(request, 502, "provider_auth_failed", str(exc))
        if session is None:
            return _error_response(
                request,
                404,
                "quote_source_unavailable",
                f"register an enabled real-account {broker} key on the Keys screen for live data",
            )
        try:
            document = read(session)
        except ConditionNotFoundError as exc:
            return _error_response(request, 404, "condition_not_found", str(exc))
        except InstrumentNotFoundError as exc:
            return _error_response(request, 404, "instrument_not_found", str(exc))
        except InvalidBarsQueryError as exc:
            return _error_response(request, 422, "invalid_market_data_query", str(exc))
        except ProviderAuthError as exc:
            return _error_response(request, 502, "provider_auth_failed", str(exc))
        except ProviderRateLimitError as exc:
            return _error_response(request, 503, "provider_rate_limited", str(exc))
        except ProviderUnavailableError as exc:
            return _error_response(request, 503, "provider_unavailable", str(exc))
        except ProviderDataError as exc:
            return _error_response(request, 502, "provider_data_invalid", str(exc))
        return JSONResponse(content=document, headers={"Cache-Control": "no-store"})

    kiwoom_quoters: dict[str, KiwoomQuoteInfo] = {}

    def kiwoom_quoter(session: KiwoomAccountSession) -> KiwoomQuoteInfo:
        """One quote client per key, reusing that key's token (a new token replaces the
        one another client holds, ADR 0029)."""
        quoter = kiwoom_quoters.get(session.key_ref)
        if quoter is None:
            quoter = KiwoomQuoteInfo(
                session.access_token, "demo" if session.environment == "demo" else "real"
            )
            kiwoom_quoters[session.key_ref] = quoter
        return quoter

    def symbol_of(instrument_id: str) -> str | None:
        parsed = parse_instrument(instrument_id)
        if parsed is not None:
            return parsed.symbol
        return next(
            (
                item["instrument"]["symbol"]
                for item in provider.get().instruments()
                if item["instrument"]["instrument_id"] == instrument_id
            ),
            None,
        )

    @application.get("/v1/market/stock-info", response_model=None)
    def stock_info_endpoint(
        request: Request,
        instrument_id: Annotated[str, Query(min_length=1, max_length=200)],
    ) -> Response:
        """Toss's reference data and active buying warnings for one stock."""
        symbol = symbol_of(instrument_id)
        if symbol is None:
            return _error_response(
                request, 404, "instrument_not_found", "instrument is not a listed equity ID"
            )
        source = "toss-kr" if market_of(instrument_id) == "KR" else "toss-us"
        return toss_read(
            request,
            lambda session: stock_info(session, instrument_id, symbol, clock, source),
        )

    @application.get("/v1/market/exchange-rate", response_model=None)
    def exchange_rate_endpoint(
        request: Request,
        base: Annotated[Literal["USD", "KRW"], Query()] = "USD",
        quote: Annotated[Literal["USD", "KRW"], Query()] = "KRW",
    ) -> Response:
        """Toss's reference USD/KRW rate (display only; trades may use another rate)."""
        return toss_read(request, lambda session: exchange_rate(session, base, quote, clock))

    @application.get("/v1/market/broker-calendar", response_model=None)
    def broker_calendar_endpoint(
        request: Request,
        market: Annotated[Literal["US", "KR"], Query()] = "US",
        day: Annotated[date | None, Query(alias="date")] = None,
    ) -> Response:
        """Toss's market hours around `date`, compared with the local US calendar."""
        local = UsEquityCalendar("XNAS")
        return toss_read(
            request, lambda session: market_calendar(session, market, day, local, clock)
        )

    @application.websocket("/v1/realtime")
    async def realtime(websocket: WebSocket) -> None:
        """Relay of the broker's realtime stream. The client sends {"symbols": [...]}.

        `?source=meritz` relays Meritz US quotes instead of Toss (ADR 0043), and
        `?source=alpaca` relays live 1m bars from Alpaca's SIP stream for the charts
        (ADR 0063); sources are never mixed in one connection.

        Browsers do not apply CORS to WebSockets, so the Origin is checked here: another
        site open in the same browser must not read the user's order events.
        """
        origin = websocket.headers.get("origin")
        if origin is not None and origin not in _cors_origins():
            LOG.warning("refused a realtime connection from origin %r", origin[:200])
            await websocket.close(code=1008)
            return
        await websocket.accept()
        source = websocket.query_params.get("source")
        relay: RealtimeHub | MeritzRealtimeHub | AlpacaRealtimeHub = (
            meritz_hub if source == "meritz" else alpaca_hub if source == "alpaca" else hub
        )
        client = relay.add_client(frozenset())

        async def pump() -> None:
            while True:
                await websocket.send_json(await client.queue.get())

        sender = asyncio.create_task(pump())
        try:
            while True:
                try:
                    message = await websocket.receive_json()
                except (ValueError, KeyError):
                    continue
                wanted = message.get("symbols") if isinstance(message, dict) else None
                if isinstance(wanted, list):
                    relay.update_client(
                        client,
                        frozenset(
                            str(item).upper()
                            for item in wanted[:MAX_REALTIME_SYMBOLS]
                            if isinstance(item, str) and REALTIME_SYMBOL.fullmatch(item.upper())
                        ),
                    )
        except WebSocketDisconnect:
            pass
        finally:
            sender.cancel()
            relay.remove_client(client)

    @application.get("/v1/market/ticks", response_model=None)
    def ticks_endpoint(
        request: Request,
        instrument_id: Annotated[str, Query(min_length=1, max_length=200)],
        session_date: date,
    ) -> Response:
        """Trade ticks received from the broker stream for one stock and New York date."""
        symbol = symbol_of(instrument_id)
        store = ticks()
        if symbol is None or store is None:
            return _error_response(
                request, 404, "ticks_unavailable", "no tick store or unknown instrument"
            )
        source = "toss-kr" if market_of(instrument_id) == "KR" else "toss-us"
        rows = store.read(source, symbol, session_date.isoformat())
        latest = rows[-MAX_TICKS_RETURNED:]
        document = {
            "kind": "tick_list_response",
            "schema_version": "0.1",
            "source_id": source,
            "symbol": symbol,
            "session_date": session_date.isoformat(),
            "completeness": "lossy_stream",
            "count": len(rows),
            "truncated": len(rows) > len(latest),
            "ticks": [
                {
                    key: row[key]
                    for key in (
                        "price",
                        "volume",
                        "currency",
                        "exchange_time_utc",
                        "received_at_utc",
                    )
                }
                for row in latest
            ],
        }
        validate_document(document)
        return JSONResponse(content=document)

    @application.get("/v1/brokers/toss/account", response_model=None)
    def toss_account_endpoint(request: Request) -> Response:
        """Holdings, buying power, commission rates and open orders of every Toss account."""
        return toss_read(request, lambda session: account_snapshot(session, clock))

    @application.get("/v1/brokers/toss/sellable", response_model=None)
    def toss_sellable_endpoint(
        request: Request,
        account_seq: Annotated[int, Query(ge=1, le=1000)],
        symbol: Annotated[str, Query(pattern=r"^[A-Za-z0-9.\-]{1,32}$")],
    ) -> Response:
        return toss_read(
            request,
            lambda session: sellable_quantity(session, account_seq, symbol.upper(), clock),
        )

    @application.post("/v1/brokers/toss/sync", response_model=None)
    def toss_sync_endpoint(request: Request) -> Response:
        """Store the executions of closed, filled US orders in the broker ledger."""
        store = journal.get()
        if store is None:
            return _error_response(
                request,
                503,
                "journal_storage_unconfigured",
                "set SIW_DATA_DIR to keep the broker ledger",
            )
        return toss_read(
            request,
            lambda session: sync_executions(
                session, store, instrument_for, clock, history_instrument=toss_history_instrument
            ),
        )

    @application.post("/v1/brokers/kiwoom/sync", response_model=None)
    def kiwoom_sync_endpoint(
        request: Request,
        since: Annotated[date | None, Query()] = None,
        until: Annotated[date | None, Query()] = None,
    ) -> Response:
        """Store the Kiwoom account's filled US orders from `since` (default: a year ago)
        to `until` (default: today); at most 400 days per call."""
        store = journal.get()
        if store is None:
            return _error_response(
                request,
                503,
                "journal_storage_unconfigured",
                "set SIW_DATA_DIR to keep the broker ledger",
            )
        start = since or (
            (until or clock().astimezone(KIWOOM_NEW_YORK).date()) - timedelta(days=365)
        )
        refused = live_holds_kiwoom(request)
        if refused is not None:
            return refused
        return broker_read(
            request,
            kiwoom,
            "Kiwoom",
            lambda session: kiwoom_sync(session, store, instrument_for, clock, start, until),
        )

    @application.post("/v1/brokers/kiwoom/sync-fees", response_model=None)
    def kiwoom_sync_fees_endpoint(
        request: Request,
        since: Annotated[date | None, Query()] = None,
        until: Annotated[date | None, Query()] = None,
    ) -> Response:
        """Store the commission and tax of Kiwoom US settlement lines (no order numbers)
        from `since` (default: 90 days ago) to `until`; at most 400 days per call."""
        store = journal.get()
        if store is None:
            return _error_response(
                request,
                503,
                "journal_storage_unconfigured",
                "set SIW_DATA_DIR to keep the broker ledger",
            )
        last = until or clock().astimezone(KIWOOM_NEW_YORK).date()
        start = since or (last - timedelta(days=90))
        refused = live_holds_kiwoom(request)
        if refused is not None:
            return refused
        return broker_read(
            request,
            kiwoom,
            "Kiwoom",
            lambda session: kiwoom_sync_fees(session, store, instrument_for, clock, start, until),
        )

    @application.post("/v1/brokers/kiwoom/sync-domestic", response_model=None)
    def kiwoom_sync_domestic_endpoint(
        request: Request,
        since: Annotated[date | None, Query()] = None,
        until: Annotated[date | None, Query()] = None,
    ) -> Response:
        """Store the Kiwoom account's Korean stock trades (settlement lines, no fill
        times) from `since` (default: a year ago) to `until`; at most 365 days per call."""
        store = journal.get()
        if store is None:
            return _error_response(
                request,
                503,
                "journal_storage_unconfigured",
                "set SIW_DATA_DIR to keep the broker ledger",
            )
        last = until or clock().astimezone(KIWOOM_NEW_YORK).date()
        start = since or (last - timedelta(days=364))
        refused = live_holds_kiwoom(request)
        if refused is not None:
            return refused
        return broker_read(
            request,
            kiwoom,
            "Kiwoom",
            lambda session: kiwoom_sync_domestic(
                session, store, instrument_for, clock, start, until
            ),
        )

    @application.get("/v1/brokers/meritz/account", response_model=None)
    def meritz_account_endpoint(request: Request) -> Response:
        """Holdings, cash and today's open US orders of the Meritz key's account."""
        return broker_read(
            request, meritz, "Meritz", lambda session: meritz_account_snapshot(session, clock)
        )

    @application.post("/v1/brokers/meritz/sync", response_model=None)
    def meritz_sync_endpoint(
        request: Request,
        since: Annotated[date | None, Query()] = None,
        until: Annotated[date | None, Query()] = None,
    ) -> Response:
        """Store the Meritz account's filled US orders with an order date (Korean) from
        `since` (default: a year ago) to `until` (default: today)."""
        store = journal.get()
        if store is None:
            return _error_response(
                request,
                503,
                "journal_storage_unconfigured",
                "set SIW_DATA_DIR to keep the broker ledger",
            )
        start = since or ((until or clock().astimezone(SEOUL).date()) - timedelta(days=365))
        return broker_read(
            request,
            meritz,
            "Meritz",
            lambda session: meritz_sync(session, store, instrument_for, clock, start, until),
        )

    @application.get("/v1/trades/broker", response_model=None)
    def broker_ledger(
        request: Request,
        instrument_id: Annotated[str | None, Query(max_length=200)] = None,
        limit: Annotated[int | None, Query(ge=1, le=5000)] = None,
    ) -> Response:
        """The broker API ledger. With `limit`, only the newest executions are listed;
        positions and `execution_count` always cover all of them."""
        store = journal.get()
        if store is None:
            return _error_response(
                request,
                503,
                "journal_storage_unconfigured",
                "set SIW_DATA_DIR to keep the broker ledger",
            )
        if limit is None:
            executions = store.broker_executions(instrument_id)
            shown, count, fields = executions, len(executions), executions
        else:
            # Positions need a few fields of every execution, not whole documents.
            shown, count = store.latest_broker_executions(limit, instrument_id)
            fields = store.broker_position_fields(instrument_id)
        document = {
            "kind": "broker_ledger_response",
            "schema_version": "0.1",
            "ledger": "broker_api",
            "executions": shown,
            "execution_count": count,
            "positions": account_positions(fields, store.broker_fee_amounts(instrument_id)),
        }
        validate_document(document)
        return JSONResponse(content=document)

    @application.get("/v1/research/{dataset}", response_model=None)
    def research_endpoint(
        request: Request,
        dataset: Annotated[str, PathParam(pattern=r"^[a-z_]{1,40}$")],
        key: Annotated[str | None, Query(max_length=64)] = None,
    ) -> Response:
        """A Toss research table; any other query parameters are passed to Toss as given."""
        params = {name: value for name, value in request.query_params.items() if name != "key"}
        return toss_read(
            request, lambda session: research_table(session, dataset, key, params, clock)
        )

    def ranking_listings(
        market: Literal["US", "KR"], wanted: Iterable[str]
    ) -> dict[str, dict[str, Any]]:
        """The listings of ranked symbols, from configured instruments and the symbol lists
        known on disk (never triggers a provider request)."""
        wanted_symbols = {symbol.upper() for symbol in wanted}
        prefix = "kr:" if market == "KR" else "us:"
        found: dict[str, dict[str, Any]] = {}
        directory = symbols.korean() if market == "KR" else symbols.get()
        if directory is not None:
            for entry in directory.known().values():
                symbol = entry.symbol.upper()
                if symbol in wanted_symbols and symbol not in found:
                    found[symbol] = {
                        "listing": directory.listing(entry),
                        "name": entry.name,
                        "local_name": entry.local_name,
                    }
        for item in provider.get().instruments():
            instrument = item["instrument"]
            symbol = instrument["symbol"].upper()
            if symbol in wanted_symbols and instrument["instrument_id"].startswith(prefix):
                found.setdefault(symbol, {"listing": item, "name": None, "local_name": None})
        return found

    @application.get("/v1/rankings", response_model=None)
    def rankings_endpoint(
        request: Request,
        ranking: Annotated[
            Literal[
                "MARKET_TRADING_AMOUNT",
                "MARKET_TRADING_VOLUME",
                "TOP_GAINERS",
                "TOP_LOSERS",
                "TOSS_SECURITIES_TRADING_AMOUNT",
                "TOSS_SECURITIES_TRADING_VOLUME",
                "NET_BUY",
                "NET_SELL",
            ],
            Query(alias="type"),
        ],
        market: Literal["US", "KR"] = "US",
        duration: Literal["realtime", "1d", "1w", "1mo", "3mo", "6mo", "1y"] | None = None,
        investor: Literal["foreigner", "institution", "individual"] | None = None,
        exclude_caution: bool = False,
        count: Annotated[int, Query(ge=1, le=100)] = 100,
    ) -> Response:
        """A Toss stock ranking (ADR 0049), each row with the listing to open on a chart."""
        return toss_read(
            request,
            lambda session: stock_rankings(
                session,
                ranking,
                market,
                duration=duration,
                investor=investor,
                exclude_caution=exclude_caution,
                count=count,
                listings=ranking_listings,
                now=clock,
            ),
        )

    @application.get("/v1/market/quote", response_model=None)
    def market_quote_endpoint(
        request: Request,
        instrument_id: Annotated[str, Query(min_length=1, max_length=200)],
        quote_source: Annotated[
            Literal["toss", "meritz", "kiwoom"] | None, Query(alias="source")
        ] = None,
    ) -> Response:
        """Last price, order book, recent trades and price limits, read live from Toss, or
        from Meritz (US listings) when asked or when no Toss key is registered. Kiwoom (US
        listings, only when asked) gives the ten-level book alone (ADR 0013)."""
        symbol = symbol_of(instrument_id)
        if symbol is None:
            return _error_response(
                request, 404, "instrument_not_found", "instrument is not a listed equity ID"
            )
        if quote_source == "kiwoom":
            if market_of(instrument_id) != "US":
                return _error_response(
                    request, 422, "invalid_market_data_query", "Kiwoom quotes US listings only"
                )
            return broker_read(
                request,
                kiwoom,
                "Kiwoom",
                lambda found: kiwoom_quote(kiwoom_quoter(found).orderbook, instrument_id, clock),
            )
        try:
            session = toss() if quote_source != "meritz" else None
        except SecretStorageError as exc:
            return _error_response(request, 502, "provider_auth_failed", str(exc))
        if session is None and quote_source != "toss" and market_of(instrument_id) == "US":
            return broker_read(
                request, meritz, "Meritz", lambda found: meritz_quote(found, instrument_id, clock)
            )
        if session is None:
            return _error_response(
                request,
                404,
                "quote_source_unavailable",
                "register an enabled real-account Toss key on the Keys screen for live quotes",
            )
        try:
            source = "toss-kr" if market_of(instrument_id) == "KR" else "toss-us"
            document = market_quote(session, instrument_id, symbol, clock, source)
        except InvalidBarsQueryError as exc:
            return _error_response(request, 422, "invalid_market_data_query", str(exc))
        except ProviderAuthError as exc:
            return _error_response(request, 502, "provider_auth_failed", str(exc))
        except ProviderRateLimitError as exc:
            return _error_response(request, 503, "provider_rate_limited", str(exc))
        except ProviderUnavailableError as exc:
            return _error_response(request, 503, "provider_unavailable", str(exc))
        except ProviderDataError as exc:
            return _error_response(request, 502, "provider_data_invalid", str(exc))
        return JSONResponse(content=document, headers={"Cache-Control": "no-store"})

    @application.get("/v1/market/sessions", response_model=None)
    def market_sessions(
        request: Request,
        end_date: date,
        count: Annotated[int, Query(ge=1, le=MAX_SESSION_LIST)] = 1,
        calendar_id: Annotated[Literal["XNAS", "XNYS", "XKRX", "XKOS"], Query()] = "XNAS",
    ) -> Response:
        """The latest `count` trading sessions up to and including `end_date`, oldest first."""
        calendar = UsEquityCalendar(calendar_id)
        sessions: list[dict[str, object]] = []
        day = end_date
        # Holidays and weekends: about 1.5 calendar days per session is enough slack.
        for _ in range(count * 2 + 10):
            if len(sessions) == count:
                break
            try:
                document = calendar.session_window_document(day)
            except CalendarError as exc:
                if sessions:
                    break  # Reached the start of the calendar's range.
                return _error_response(request, 422, "invalid_market_data_query", str(exc))
            if document["is_trading_day"]:
                sessions.append(document)
            day -= timedelta(days=1)
        document = {
            "kind": "session_list_response",
            "schema_version": "0.1",
            "calendar_id": calendar_id,
            "end_date": end_date.isoformat(),
            "sessions": list(reversed(sessions)),
        }
        validate_document(document)
        return JSONResponse(content=document)

    @application.get("/v1/market/sessions/{session_date}", response_model=None)
    def market_session(
        request: Request,
        session_date: date,
        calendar_id: Annotated[Literal["XNAS", "XNYS", "XKRX", "XKOS"], Query()] = "XNAS",
    ) -> Response:
        try:
            document = UsEquityCalendar(calendar_id).session_window_document(session_date)
        except CalendarError as exc:
            return _error_response(request, 422, "invalid_market_data_query", str(exc))
        validate_document(document)
        return JSONResponse(content=document)

    register_journal_routes(
        application,
        journal=journal.get,
        # Configured instruments plus every listed stock the symbol directory knows.
        known_instruments=lambda: (
            {item["instrument"]["instrument_id"] for item in provider.get().instruments()}
            | set(symbols.known())
        ),
        now=clock,
        error_response=_error_response,
    )
    register_credential_routes(
        application,
        credentials=credentials.get,
        active_provider=chosen_provider,
        key_status=provider.key_status,
        allowed_origins=_cors_origins(),
        error_response=_error_response,
    )
    register_import_routes(
        application,
        journal=journal.get,
        symbols=lambda: {
            **{entry.symbol: instrument_id for instrument_id, entry in symbols.known().items()},
            **{
                item["instrument"]["symbol"].upper(): item["instrument"]["instrument_id"]
                for item in provider.get().instruments()
            },
        },
        now=clock,
        error_response=_error_response,
    )

    register_backtest_routes(application, runner=backtests.get, error_response=_error_response)
    paper_holder: list[PaperOrderStore | None] = [None]
    # The first requests of a screen arrive together; one of them applies the migrations.
    order_store_lock = threading.Lock()

    def paper_store() -> PaperOrderStore | None:
        with order_store_lock:
            if paper_holder[0] is None:
                configured = os.getenv("SIW_DATA_DIR", "").strip()
                if configured:
                    paper_holder[0] = PaperOrderStore(Path(configured))
        return paper_holder[0]

    def strategy_lookup() -> Callable[[str, int], dict[str, Any]] | None:
        jobs = backtests.get()
        return None if jobs is None else jobs.store.strategy

    register_paper_routes(
        application,
        store=paper_store,
        credentials=credentials.get,
        strategies=strategy_lookup,
        now=clock,
        error_response=_error_response,
    )
    live_holder: list[LiveOrderStore | None] = [None]

    def live_store() -> LiveOrderStore | None:
        with order_store_lock:
            if live_holder[0] is None:
                configured = os.getenv("SIW_DATA_DIR", "").strip()
                if configured:
                    live_holder[0] = LiveOrderStore(Path(configured))
        return live_holder[0]

    def live_holds_kiwoom(request: Request) -> JSONResponse | None:
        """The armed live runner owns its Kiwoom key's token (ADR 0047 §5)."""
        live = live_store()
        status = None if live is None else live.status()
        if (
            status is None
            or status["approval_id"] is None
            or not (status["armed"] or status["halted"])
        ):
            return None
        approval = live.approval(status["approval_id"]) if live is not None else None
        try:
            session = kiwoom()
        except SecretStorageError:
            return None
        if approval is None or session is None:
            return None
        if approval["broker_account_ref"] != f"kiwoom-{session.key_ref}-real":
            return None
        return _error_response(
            request,
            409,
            "kiwoom_key_in_live_use",
            "The live order runner uses this Kiwoom key; disarm it before syncing",
        )

    register_live_routes(
        application,
        store=live_store,
        credentials=credentials.get,
        strategies=strategy_lookup,
        now=clock,
        error_response=_error_response,
    )
    register_indicator_routes(
        application, store=custom_indicators.get, error_response=_error_response
    )

    def resolve_us_symbol(symbol: str) -> str | None:
        """A US ticker's instrument id from the listings known on disk (no request)."""
        wanted = symbol.upper()
        for instrument_id, entry in symbols.known().items():
            if entry.symbol.upper() == wanted and instrument_id.startswith("us:"):
                return instrument_id
        return None

    def strategy_list() -> list[dict[str, Any]] | None:
        jobs = backtests.get()
        return None if jobs is None else jobs.store.strategies()

    def strategy_saver() -> Callable[[str, dict[str, Any]], dict[str, Any]] | None:
        jobs = backtests.get()
        return None if jobs is None else jobs.save_strategy

    register_review_routes(
        application,
        journal=journal.get,
        store=review.get,
        strategies=strategy_list,
        error_response=_error_response,
        get_bars=lambda: MarketBarsService(provider.get()).get_bars,
        api_key=lambda: _claude_key(credentials.get()),
        now=clock,
        ask=review_ask,
        converse=review_converse,
        convert=review_convert,
        period_ask=review_period_ask,
        resolve_symbol=resolve_us_symbol,
        save_strategy=strategy_saver,
    )
    register_indicator_assistant_routes(
        application,
        store=review.get,
        error_response=_error_response,
        api_key=lambda: _claude_key(credentials.get()),
        now=clock,
        converse=indicator_converse,
    )
    register_strategy_research_routes(
        application,
        store=review.get,
        error_response=_error_response,
        api_key=lambda: _claude_key(credentials.get()),
        now=clock,
        converse=strategy_converse,
        convert=strategy_convert,
        backtests=backtests.get,
    )
    register_agent_routes(
        application,
        store=agents.get,
        get_bars=lambda: MarketBarsService(provider.get()).get_bars,
        journal=journal.get,
        backtests=backtests.get,
        api_key=lambda: _claude_key(credentials.get()),
        now=clock,
        public_sources=sources.get,
        error_response=_error_response,
        ask=agent_ask,
    )
    register_screener_routes(
        application,
        kiwoom_session=kiwoom,
        listing_for=listing_for,
        broker_read=broker_read,
        error_response=_error_response,
        clock=clock,
        connect=kiwoom_conditions_connect,
    )
    screening = _LazyScreening(clock)
    structure = LazyStructure(boats, clock)
    finra_review = finra_review_from(
        sources.get, lambda: MarketBarsService(provider.get()).get_bars
    )
    register_screening_routes(
        application,
        store=screening.get,
        data_dir=screening.data_dir,
        listing_for=listing_for,
        get_bars=lambda: MarketBarsService(provider.get()).get_bars,
        error_response=_error_response,
        clock=clock,
        dilution_service=lambda: DilutionService(dilution_url()),
        get_daily_bars=lambda: lambda query: adjusted_bars(provider.get(), query, "split_adjusted"),
    )
    # Stage 3 realtime flow (ADR 0057 §3): every candidate's state at the newest closed minute.
    register_screening_flow_routes(
        application,
        store=screening.get,
        data_dir=screening.data_dir,
        listing_for=listing_for,
        get_bars=lambda: MarketBarsService(provider.get()).get_bars,
        error_response=_error_response,
        clock=clock,
        overnight=boats,
        chart_source=lambda: provider.get().source_id,
    )
    # Stage 5 price levels and stage 6 scripts (ADR 0057 §5·§6): plans for the stage 7 runner.
    register_screening_script_routes(
        application,
        store=screening.get,
        data_dir=screening.data_dir,
        listing_for=listing_for,
        get_bars=lambda: MarketBarsService(provider.get()).get_bars,
        error_response=_error_response,
        clock=clock,
        overnight=boats,
        chart_source=lambda: provider.get().source_id,
    )
    # One session cache and one background reader for check D and the structure check.
    register_screening_off_exchange_routes(
        application,
        store=screening.get,
        structure=structure.get,
        trades=boats,
        listing_for=listing_for,
        finra_review=finra_review,
        error_response=_error_response,
        clock=clock,
    )
    register_screening_structure_routes(
        application,
        store=screening.get,
        structure=structure.get,
        trades=boats,
        listing_for=listing_for,
        error_response=_error_response,
        clock=clock,
    )

    def toss_shares(symbol: str, instrument_id: str) -> Shares | None:
        """Toss's share count for the news check's cutoff market cap; None without a key."""
        session = toss()
        if session is None:
            return None
        return shares_from_stock_info(stock_info(session, instrument_id, symbol, clock))

    premarket_scans = PremarketScans(
        data_dir=screening.data_dir,
        source=boats,
        clock=clock,
        read_shares=toss_shares,
    )
    register_premarket_routes(application, scans=premarket_scans, error_response=_error_response)
    register_technique_card_routes(
        application,
        cards=_LazyTechniqueCards(clock).get,
        keys=lambda: TechniqueKeys(
            anthropic=_claude_key(credentials.get()),
            openrouter=_openrouter_key(credentials.get()),
        ),
        error_response=_error_response,
        strategies=lambda: runner.store if (runner := backtests.get()) else None,
    )
    register_screening_news_routes(
        application,
        store=screening.get,
        listing_for=listing_for,
        news_service=lambda: NewsService(news_url()),
        error_response=_error_response,
        clock=clock,
        read_shares=toss_shares,
        get_bars=lambda: MarketBarsService(provider.get()).get_bars,
        company_name=company_name_for,
    )

    # Provider and cache I/O are blocking; a sync endpoint runs in FastAPI's threadpool
    # instead of stalling the event loop.
    @application.get("/v1/market/overnight-bars", response_model=None)
    def overnight_bars(
        request: Request,
        instrument_id: Annotated[str, Query(min_length=1, max_length=200)],
        from_date: Annotated[date, Query()],
        to_date: Annotated[date, Query()],
        timeframe: Annotated[str, Query(pattern=r"^[1-9][0-9]{0,2}m$")] = "1m",
        as_of_utc: Annotated[datetime | None, Query()] = None,
    ) -> Response:
        """US day-market (overnight session) bars from Alpaca's BOATS feed, ADR 0030.

        Never merged into /v1/market/bars: a separate stream with its own source label.
        """
        if market_of(instrument_id) != "US":
            return _error_response(
                request, 422, "invalid_market_data_query", "the day market is for US listings"
            )
        if as_of_utc is not None and as_of_utc.utcoffset() is None:
            return _error_response(
                request, 422, "invalid_market_data_query", "as_of_utc must carry a UTC offset"
            )
        return broker_read(
            request,
            boats,
            "Alpaca",
            lambda source: source.get_overnight_bars(
                instrument_id,
                timeframe,
                from_date,
                to_date,
                None if as_of_utc is None else as_of_utc.astimezone(timezone.utc),
            ).to_document(),
        )

    @application.get("/v1/market/bars", response_model=None)
    def market_bars(
        request: Request,
        instrument_id: Annotated[str, Query(min_length=1, max_length=200)],
        start_utc: Annotated[datetime, Query()],
        end_utc: Annotated[datetime, Query()],
        timeframe: Annotated[str, Query(pattern=r"^([1-9][0-9]{0,2}m|1d|1w)$")] = "1m",
        as_of_utc: Annotated[datetime | None, Query()] = None,
        adjustment: Annotated[Literal["raw", "split_adjusted", "fully_adjusted"], Query()] = "raw",
    ) -> Response:
        try:
            query = BarsQuery(
                instrument_id=instrument_id,
                timeframe=timeframe,
                start_utc=start_utc,
                end_utc=end_utc,
                as_of_utc=as_of_utc,
            )
            result = (
                MarketBarsService(provider.get()).get_bars(query)
                if adjustment == "raw"
                else adjusted_bars(provider.get(), query, adjustment)
            )
        except InstrumentNotFoundError:
            return _error_response(
                request,
                404,
                "instrument_not_found",
                "Instrument is not available from the configured provider",
            )
        except InvalidBarsQueryError as exc:
            return _error_response(request, 422, "invalid_market_data_query", str(exc))
        except ProviderAuthError as exc:
            return _error_response(request, 502, "provider_auth_failed", str(exc))
        except ProviderRateLimitError as exc:
            return _error_response(request, 503, "provider_rate_limited", str(exc))
        except ProviderUnavailableError as exc:
            return _error_response(request, 503, "provider_unavailable", str(exc))
        except ProviderDataError as exc:
            return _error_response(request, 502, "provider_data_invalid", str(exc))
        except AggregationError:
            return _error_response(
                request,
                500,
                "market_data_integrity_error",
                "Source bars could not be aggregated under one lineage",
            )
        except StorageError:
            return _error_response(
                request,
                500,
                "market_data_storage_error",
                "Local market data cache could not serve the request",
            )
        return JSONResponse(content=result.to_document())

    return application


app = create_app()
