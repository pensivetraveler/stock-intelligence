"""Stage 5 price levels and stage 6 scripts over a session's candidates (ADR 0057 §5·§6).

- `GET /v1/screening/levels?symbol=…[&session_date=…][&as_of=…]`: one candidate's stage 5
  price levels at the newest closed minute (or `as_of`), from its session 1m bars, its
  stage 4 checks and its stage 2 strategy. Read only; nothing is stored.
- `GET /v1/screening/script?session_date=…[&symbol=…]`: each candidate's newest script
  revision. While the session runs, the script is rebuilt at the newest closed minute from
  the stage 5 levels and the stage 3 state; when the part the runner acts on changed
  (`fingerprint`), a new revision is added to `screening.sqlite3` pointing at the previous
  one. Nothing is overwritten. After the session only the stored revisions are returned.
- `GET /v1/screening/script/revisions?session_date=…&symbol=…`: every stored revision of
  one symbol, oldest first, so the runner can trace which revision an order came from.

Plans only: no order is placed, changed or cancelled here (stage 7 runner, dashboard 373).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Query, Request, Response
from fastapi.responses import JSONResponse

from packages.contracts.validator import validate_document
from services.api.journal_routes import ErrorResponse
from services.api.screening_flow_routes import CONDITION_NAME, GetHalts, GetStage2
from services.backtest.data import GetBars
from services.credentials.store import SecretStorageError
from services.market_data.calendar import NEW_YORK, SessionWindow, UsEquityCalendar
from services.market_data.provider import BarsQuery, InvalidBarsQueryError, MarketDataError
from services.screening.candidates import read_condition, utc_text
from services.screening.flow_bars import OvernightMemo, SettledBarsMemo
from services.screening.flow_watch import ReadOvernight, flow_check, last_closed_minute
from services.screening.halts import recorded_halts_in
from services.screening.material import flow_stage2, stage2_by_symbol, stage2_verdict
from services.screening.price_levels import price_levels
from services.screening.stage4 import stage4_by_symbol
from services.screening.stage6_script import script_from_levels
from services.screening.store import ScreeningStore

MAX_DAYS_BACK = 10
WORKERS = 4
SYMBOL_PATTERN = r"^[A-Z][A-Z0-9.]{0,9}$"


def _seconds(moment: datetime) -> str:
    """UTC to the second, as the levels and scripts write their `as_of_utc`."""
    return moment.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


class _Skip(Exception):
    """A candidate without levels: `status` and the reason."""

    def __init__(self, status: str, reason: str) -> None:
        super().__init__(reason)
        self.status = status
        self.reason = reason


def register_screening_script_routes(
    application: FastAPI,
    *,
    store: Callable[[], ScreeningStore | None],
    data_dir: Callable[[], Path | None],
    listing_for: Callable[[str], dict[str, Any] | None],
    get_bars: Callable[[], GetBars],
    error_response: ErrorResponse,
    clock: Callable[[], datetime],
    halts: GetHalts | None = None,
    stage2: GetStage2 = stage2_by_symbol,
    overnight: Callable[[], Any] | None = None,
    chart_source: Callable[[], str | None] | None = None,
) -> None:
    """`overnight` and `chart_source` as in the flow routes: stage 3's overnight minutes."""
    calendar = UsEquityCalendar("XNAS")
    memo = SettledBarsMemo()
    night = OvernightMemo()

    def overnight_reader() -> ReadOvernight | None:
        if overnight is None or chart_source is None:
            return None
        try:
            return night.reader(overnight(), chart_source())
        except (SecretStorageError, MarketDataError):
            return None

    def session_window(requested: date | None) -> SessionWindow | None:
        if requested is not None:
            return calendar.window_for_date(requested)
        day = clock().astimezone(NEW_YORK).date()
        for _ in range(MAX_DAYS_BACK):
            window = calendar.window_for_date(day)
            if window is not None:
                return window
            day -= timedelta(days=1)
        return None

    def unavailable(request: Request) -> JSONResponse:
        return error_response(
            request,
            503,
            "screening_storage_unconfigured",
            "Set SIW_DATA_DIR to read the candidates; nothing was made",
        )

    def bad_date(request: Request) -> JSONResponse:
        return error_response(request, 422, "not_a_session", "that date has no US session")

    def respond(document: dict[str, Any]) -> JSONResponse:
        validate_document(document)
        return JSONResponse(content=document)

    def candidates(screening: ScreeningStore, root: Path, window: SessionWindow) -> list[str]:
        now = clock()
        watched, _source = read_condition(
            root, window, min(now, window.post_close_utc), CONDITION_NAME, now=now
        )
        symbols = [item.symbol for item in watched.symbols]
        return symbols + [s for s, _ in screening.manual(window.session_date) if s not in symbols]

    class _Inputs:
        """What one candidate's levels and script read, all known by `as_of`."""

        def __init__(
            self,
            screening: ScreeningStore,
            window: SessionWindow,
            as_of: datetime,
            symbols: list[str],
        ) -> None:
            self.window = window
            self.as_of = as_of
            self.verdicts = stage2(screening, window.session_date)
            self.stage4 = stage4_by_symbol(
                screening, window.session_date, self.verdicts, symbols, as_of
            )
            memo.use_session(window.pre_open_utc)
            self.bars = memo.bars(get_bars())
            self.read_overnight = overnight_reader()

        def verdict(self, symbol: str) -> dict[str, Any]:
            return dict(self.verdicts.get(symbol) or stage2_verdict(None))

        def levels(self, symbol: str) -> tuple[str, dict[str, Any]]:
            """(instrument_id, stage 5 levels), or `_Skip`."""
            listing = listing_for(symbol)
            if listing is None:
                raise _Skip("unsupported", f"{symbol} is not in the app's symbol list")
            instrument_id = str(listing["instrument"]["instrument_id"])
            verdict = self.verdict(symbol)
            if flow_stage2(verdict) == "failed":
                raise _Skip("stage2_excluded", "excluded for the day at stage 2")
            strategy = verdict.get("strategy")
            if strategy not in ("normal", "conservative"):
                raise _Skip("no_strategy", "stage 2 gave no strategy (normal or conservative)")
            bars: list[dict[str, Any]] = []
            if self.as_of > self.window.pre_open_utc:
                try:
                    found = self.bars(
                        BarsQuery(instrument_id, "1m", self.window.pre_open_utc, self.as_of)
                    )
                except (InvalidBarsQueryError, MarketDataError) as exc:
                    raise _Skip("error", f"1m bars: {str(exc)[:200]}") from exc
                bars = [dict(bar) for bar in found.bars]
            information = self.stage4.get(symbol) or {}
            made = price_levels(
                strategy=strategy,
                session_date=self.window.session_date,
                as_of=self.as_of,
                bars=bars,
                dilution=information.get("dilution"),
                off_exchange=information.get("off_exchange"),
            )
            return instrument_id, made

        def stage3(self, symbol: str, instrument_id: str) -> dict[str, Any] | None:
            read_halts = halts or recorded_halts_in(root_dir())
            verdict = self.verdict(symbol)
            try:
                outcome = flow_check(
                    instrument_id,
                    self.window,
                    clock(),
                    self.bars,
                    read_halts(symbol, self.window, clock()),
                    flow_stage2(verdict),
                    stage2_detail=verdict,
                    read_overnight=self.read_overnight,
                )
            except MarketDataError:
                return None
            if outcome.get("status") == "error":
                return None
            return dict(outcome.get("result") or {})

    def root_dir() -> Path:
        root = data_dir()
        assert root is not None
        return root

    def as_of_now(window: SessionWindow) -> datetime:
        return min(last_closed_minute(clock()), window.post_close_utc)

    def stage4_ids(information: Mapping[str, Any]) -> dict[str, Any]:
        dilution = information.get("dilution") or {}
        off_exchange = information.get("off_exchange") or {}
        return {
            "state": information.get("state"),
            "dilution_check_id": dilution.get("check_id"),
            "off_exchange_check_id": off_exchange.get("check_id"),
        }

    @application.get("/v1/screening/levels", response_model=None)
    def levels(
        request: Request,
        symbol: str = Query(..., pattern=SYMBOL_PATTERN),
        session_date: date | None = None,
        as_of: datetime | None = None,
    ) -> Response:
        """One candidate's stage 5 price levels at the newest closed minute or `as_of`."""
        screening = store()
        if screening is None or data_dir() is None:
            return unavailable(request)
        if as_of is not None and as_of.utcoffset() is None:
            return error_response(
                request, 422, "invalid_as_of", "as_of needs a time zone, such as ...Z"
            )
        window = session_window(session_date)
        if window is None:
            return bad_date(request)
        cut = as_of_now(window) if as_of is None else min(as_of, as_of_now(window))
        inputs = _Inputs(screening, window, cut, [symbol])
        verdict = inputs.verdict(symbol)
        document: dict[str, Any] = {
            "kind": "screening_levels",
            "schema_version": "0.1",
            "symbol": symbol,
            "instrument_id": None,
            "session_date": window.session_date.isoformat(),
            "as_of_utc": _seconds(cut),
            "created_at_utc": utc_text(clock()),
            "status": "ok",
            "reason": None,
            "stage2": {
                "outcome": verdict.get("outcome"),
                "material": verdict.get("material"),
                "strategy": verdict.get("strategy"),
            },
            "stage4": stage4_ids(inputs.stage4.get(symbol) or {}),
            "levels": None,
        }
        try:
            instrument_id, made = inputs.levels(symbol)
        except _Skip as skip:
            document.update(status=skip.status, reason=skip.reason)
            return respond(document)
        document.update(instrument_id=instrument_id, levels=made)
        return respond(document)

    def refresh(
        screening: ScreeningStore, window: SessionWindow, symbols: list[str]
    ) -> list[dict[str, Any]]:
        """New revisions for the candidates whose script changed; the skipped ones."""
        cut = as_of_now(window)
        inputs = _Inputs(screening, window, cut, symbols)
        stored = screening.latest_scripts(window.session_date)

        def one(symbol: str) -> dict[str, Any] | None:
            try:
                instrument_id, made = inputs.levels(symbol)
            except _Skip as skip:
                return {"symbol": symbol, "status": skip.status, "reason": skip.reason}
            previous = stored.get(symbol)
            if (
                previous is not None
                and datetime.fromisoformat(previous["as_of_utc"].replace("Z", "+00:00")) > cut
            ):
                return None
            script = script_from_levels(
                symbol=symbol,
                levels=made,
                stage3=inputs.stage3(symbol, instrument_id),
                as_of=cut,
                created_at=clock(),
                instrument_id=instrument_id,
                previous=previous,
            )
            if previous is None or script["script_id"] != previous["script_id"]:
                validate_document(script)
                screening.add_script(script)
            return None

        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            return [row for row in pool.map(one, symbols) if row is not None]

    @application.get("/v1/screening/script", response_model=None)
    def scripts(
        request: Request,
        session_date: date | None = None,
        symbol: str | None = Query(None, pattern=SYMBOL_PATTERN),
    ) -> Response:
        """Each candidate's newest script revision; during the session, rebuilt first."""
        screening, root = store(), data_dir()
        if screening is None or root is None:
            return unavailable(request)
        window = session_window(session_date)
        if window is None:
            return bad_date(request)
        now = clock()
        live = window.pre_open_utc < now <= window.post_close_utc + timedelta(minutes=1)
        symbols = candidates(screening, root, window)
        if symbol is not None:
            symbols = [s for s in symbols if s == symbol]
        skipped = refresh(screening, window, symbols) if live and symbols else []
        latest = screening.latest_scripts(window.session_date)
        chosen = sorted(s for s in latest if symbol is None or s == symbol)
        return respond(
            {
                "kind": "screening_scripts",
                "schema_version": "0.1",
                "session_date": window.session_date.isoformat(),
                "created_at_utc": utc_text(now),
                "refreshed": live,
                "symbol": symbol,
                "scripts": [latest[s] for s in chosen],
                "skipped": skipped,
            }
        )

    @application.get("/v1/screening/script/revisions", response_model=None)
    def revisions(
        request: Request,
        session_date: date,
        symbol: str = Query(..., pattern=SYMBOL_PATTERN),
    ) -> Response:
        """Every stored revision of one symbol's script, oldest first. Nothing is rebuilt."""
        screening = store()
        if screening is None:
            return unavailable(request)
        window = session_window(session_date)
        if window is None:
            return bad_date(request)
        return respond(
            {
                "kind": "screening_scripts",
                "schema_version": "0.1",
                "session_date": window.session_date.isoformat(),
                "created_at_utc": utc_text(clock()),
                "refreshed": False,
                "symbol": symbol,
                "scripts": screening.script_revisions(window.session_date, symbol),
                "skipped": [],
            }
        )
