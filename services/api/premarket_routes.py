"""The Alpaca premarket scan: one pass a minute, and reading it (ADR 0071).

- `GET /v1/screening/premarket?session_date=` returns the stored scan of a session. It makes
  no outside call.
- `POST /v1/screening/premarket/scan` runs one pass now: today's premarket up to the newest
  closed minute, or a past session's whole premarket, marked `after_the_fact`.
- `PremarketRunner` runs a pass every minute from 04:00 to 09:30 New York.

The list is separate from `GET /v1/screening/candidates` (Kiwoom's condition record and the
symbols added by hand), so no check runs by itself on these symbols.
"""

from __future__ import annotations

import logging
import os
import threading
from collections.abc import Callable
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from services.api.journal_routes import ErrorResponse
from services.market_data.calendar import NEW_YORK, SessionWindow, UsEquityCalendar
from services.market_data.provider import MarketDataError, ProviderAuthError
from services.screening.market_cap import Shares
from services.screening.premarket_scan import (
    RULES_VERSION,
    SOURCE_ID,
    MarketBars,
    PremarketScanner,
    PremarketStore,
    store_path,
)

LOGGER = logging.getLogger(__name__)
INTERVAL_SECONDS = 60.0
FIRST_DELAY_SECONDS = 20.0
#: The newest minute is read this long after it ended.
LAG = timedelta(seconds=15)
MAX_DAYS_BACK = 10
WARNINGS = [
    "Alpaca SIP 1분봉으로 다시 계산한 목록이다. 키움 조건검색 결과가 아니다.",
    "주식 구분은 종목 이름으로 한 추정이다. 상장 목록은 스캔한 날 기준이다.",
]


class ScanRequest(BaseModel):
    session_date: date | None = None


class PremarketScans:
    """The scanner behind both the routes and the runner, opened on first use."""

    def __init__(
        self,
        *,
        data_dir: Callable[[], Path | None],
        source: Callable[[], Any],
        clock: Callable[[], datetime],
        read_shares: Callable[[str, str], Shares | None] | None = None,
    ) -> None:
        self._data_dir = data_dir
        self._source = source
        self.clock = clock
        self._read_shares = read_shares
        self._calendar = UsEquityCalendar("XNAS")
        self._lock = threading.Lock()
        self._open: tuple[PremarketStore, PremarketScanner] | None = None

    def _market(self) -> MarketBars:
        source: MarketBars | None = self._source()
        if source is None:
            raise ProviderAuthError("no enabled Alpaca key is registered")
        return source

    def _previous(self, day: date) -> date:
        for back in range(1, MAX_DAYS_BACK + 1):
            if self._calendar.window_for_date(day - timedelta(days=back)) is not None:
                return day - timedelta(days=back)
        raise MarketDataError("no US session before that date")

    def opened(self) -> tuple[PremarketStore, PremarketScanner] | None:
        root = self._data_dir()
        if root is None:
            return None
        with self._lock:
            if self._open is None:
                store = PremarketStore(store_path(root))
                scanner = PremarketScanner(
                    store, self._market, self.clock, self._previous, self._read_shares
                )
                self._open = (store, scanner)
            return self._open

    def window(self, requested: date | None) -> SessionWindow | None:
        if requested is not None:
            return self._calendar.window_for_date(requested)
        day = self.clock().astimezone(NEW_YORK).date()
        for _ in range(MAX_DAYS_BACK):
            window = self._calendar.window_for_date(day)
            if window is not None:
                return window
            day -= timedelta(days=1)
        return None


class PremarketRunner:
    def __init__(self, scans: PremarketScans) -> None:
        self._scans = scans
        self._finished: date | None = None

    def tick(self) -> dict[str, Any] | None:
        """One pass when a premarket is running, and one over its last minute after it."""
        now = self._scans.clock()
        day = now.astimezone(NEW_YORK).date()
        window = self._scans.window(day)
        if window is None or day == self._finished:
            return None
        if (
            not window.pre_open_utc + timedelta(minutes=1) + LAG
            <= now
            < (window.regular_open_utc + timedelta(minutes=30))
        ):
            return None
        opened = self._scans.opened()
        if opened is None:
            return None
        report = opened[1].scan(window)
        if report is not None and report["status"] == "ok" and now >= window.regular_open_utc + LAG:
            self._finished = day
        return report

    def start(
        self, interval: float = INTERVAL_SECONDS, first_delay: float = FIRST_DELAY_SECONDS
    ) -> threading.Event:
        """Runs `tick` on a daemon thread until the returned event is set."""
        stop = threading.Event()

        def loop() -> None:
            wait = first_delay
            while not stop.wait(wait):
                wait = interval
                try:
                    report = self.tick()
                    if report is not None and report["status"] != "ok":
                        LOGGER.warning("premarket scan %s", report)
                except Exception:  # noqa: BLE001 - a bad tick must not stop later ones
                    LOGGER.exception("premarket scan failed")

        threading.Thread(target=loop, name="premarket-scan", daemon=True).start()
        return stop


def premarket_scan_enabled() -> bool:
    """Runs by itself only where Alpaca is the chosen source; `SIW_PREMARKET_SCAN=0` stops it."""
    return (
        os.getenv("SIW_MARKET_DATA_PROVIDER", "fake").strip().lower() == "alpaca"
        and os.getenv("SIW_PREMARKET_SCAN", "1").strip() != "0"
    )


def register_premarket_routes(
    application: FastAPI, *, scans: PremarketScans, error_response: ErrorResponse
) -> None:
    def unconfigured(request: Request) -> Response:
        return error_response(
            request,
            503,
            "screening_storage_unconfigured",
            "Set SIW_DATA_DIR to keep premarket scans; nothing was read",
        )

    def document(store: PremarketStore, window: SessionWindow) -> dict[str, Any]:
        return {
            "kind": "premarket_scan",
            "session_date": window.session_date.isoformat(),
            "source_id": SOURCE_ID,
            "rules_version": RULES_VERSION,
            "warnings": WARNINGS,
            **store.read(window.session_date),
        }

    @application.get("/v1/screening/premarket", response_model=None)
    def premarket(request: Request, session_date: date | None = None) -> Response:
        opened = scans.opened()
        if opened is None:
            return unconfigured(request)
        window = scans.window(session_date)
        if window is None:
            return error_response(request, 422, "not_a_session", "that date has no US session")
        return JSONResponse(document(opened[0], window))

    @application.post("/v1/screening/premarket/scan", response_model=None)
    def scan(request: Request, body: ScanRequest) -> Response:
        opened = scans.opened()
        if opened is None:
            return unconfigured(request)
        window = scans.window(body.session_date)
        if window is None:
            return error_response(request, 422, "not_a_session", "that date has no US session")
        if scans.clock() < window.pre_open_utc + timedelta(minutes=1):
            return error_response(
                request, 422, "premarket_not_open", "that session's premarket has no closed minute"
            )
        report = opened[1].scan(window)
        if report is None:
            return error_response(request, 409, "scan_running", "a premarket scan is running")
        if report["status"] == "error":
            return error_response(request, 502, "scan_failed", str(report["error"]))
        return JSONResponse(document(opened[0], window))
