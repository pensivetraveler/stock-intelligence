"""Rule candidates from a ledger's trades (ADR 0064 §4, stage 2).

`POST /v1/review/rule-candidates` builds candidates for one ledger's trades (one book);
`POST /v1/review/rule-candidates/save` recomputes them and saves the chosen one as a
strategy, refusing below the minimum sample, and records where it came from.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace
from typing import Annotated, Any, Literal

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from starlette.responses import Response

from packages.contracts.validator import validate_document
from services.api.journal_routes import ErrorResponse
from services.backtest.data import EngineBar, GetBars, load_instrument
from services.backtest.indicators import Bar
from services.backtest.strategy import StrategyError
from services.journal.store import JournalStore
from services.market_data.instruments import calendar_for
from services.market_data.provider import BarsQuery, InvalidBarsQueryError, MarketDataError
from services.review.report import _sessions_before, _window
from services.review.rule_inference import (
    MAX_INSTRUMENTS,
    TradeInput,
    entries_of,
    history_start,
    infer,
)
from services.review.rule_inference_intraday import Block, IntradayTrade, infer_intraday
from services.review.store import ReviewStore
from services.review.trades import Trade, status_of

Ledger = Literal["manual", "imported", "broker"]
TradesOf = Callable[[JournalStore, ReviewStore], list[Trade]]
SaveStrategy = Callable[[str, dict[str, Any]], dict[str, Any]]
#: A 5-minute run reads one request per session; more than this needs a narrower selection.
MAX_INTRADAY_REQUESTS = 300


class RuleCandidatesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ledger: Ledger
    account_ref: Annotated[str, StringConstraints(min_length=1, max_length=200)] | None = None
    from_date: date | None = None
    to_date: date | None = None
    instrument_ids: (
        Annotated[
            list[Annotated[str, StringConstraints(min_length=1, max_length=200)]],
            Field(min_length=1, max_length=MAX_INSTRUMENTS),
        ]
        | None
    ) = None
    # "1d": the previous session's daily bar; "5m": the last 5-minute bar before the
    # broker's order time (broker ledger only).
    timeframe: Literal["1d", "5m"] = "1d"
    # With "5m": read the whole extended-hours window (pre, regular, post) of each session.
    extended_hours: bool = False


class RuleCandidateSaveRequest(RuleCandidatesRequest):
    candidate_index: Annotated[int, Field(ge=0, le=20)]
    name: Annotated[str, StringConstraints(min_length=1, max_length=120)]


class SelectionError(ValueError):
    pass


def _utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def trade_input(trade: Trade) -> TradeInput:
    opens = [p for p in trade.allocations if p.role == "open"]
    closes = [p for p in trade.allocations if p.role == "close"]
    days = [p.fill.day for p in trade.allocations]
    long = bool(opens) and all(p.fill.side == "buy" for p in opens)
    closed = status_of(trade) == "closed"
    return_pct: Decimal | None = None
    holding: int | None = None
    if closed and opens and closes:
        entry_quantity = sum((p.quantity for p in opens), Decimal(0))
        exit_quantity = sum((p.quantity for p in closes), Decimal(0))
        entry = sum((p.quantity * p.fill.price for p in opens), Decimal(0)) / entry_quantity
        exit_price = sum((p.quantity * p.fill.price for p in closes), Decimal(0)) / exit_quantity
        if entry > 0:
            return_pct = (exit_price / entry - 1) * 100
        holding = (max(days) - min(days)).days
    return TradeInput(
        trade_id=trade.trade_id,
        instrument_id=trade.instrument_id,
        opened_on=min(p.fill.day for p in opens) if opens else min(days),
        last_day=max(days),
        long=long,
        return_pct=return_pct,
        holding_days=holding,
    )


def select(trades: list[Trade], body: RuleCandidatesRequest) -> tuple[list[Trade], str | None]:
    """The trades of one ledger and one book; mixed books are refused (ADR 0064 §4)."""
    chosen = []
    for trade in trades:
        if trade.ledger != body.ledger:
            continue
        account = trade.book.split(":", 1)[-1] if ":" in trade.book else None
        if body.account_ref is not None and account != body.account_ref:
            continue
        opened = min(p.fill.day for p in trade.allocations)
        if body.from_date is not None and opened < body.from_date:
            continue
        if body.to_date is not None and opened > body.to_date:
            continue
        if body.instrument_ids is not None and trade.instrument_id not in body.instrument_ids:
            continue
        chosen.append(trade)
    books = sorted({t.book for t in chosen})
    if len(books) > 1:
        names = ", ".join(b.split(":", 1)[-1] for b in books)
        raise SelectionError(
            f"the selection spans several accounts ({names}); choose one with account_ref"
        )
    if not chosen:
        raise SelectionError("no trades match the selection")
    account = books[0].split(":", 1)[-1] if ":" in books[0] else None
    return chosen, account


def register_rule_candidate_routes(
    application: FastAPI,
    *,
    journal: Callable[[], JournalStore | None],
    store: Callable[[], ReviewStore | None],
    trades_of: TradesOf,
    get_bars: Callable[[], GetBars] | None,
    save_strategy: Callable[[], SaveStrategy | None],
    now: Callable[[], datetime],
    error_response: ErrorResponse,
) -> None:
    def load(
        instrument_id: str, start: date, end: date, cutoff: datetime
    ) -> tuple[list[Bar], list[date], str]:
        """Final daily bars that had ended by `cutoff`, read like a daily backtest's: by
        the calendar's session windows, so Korean bars (which start before UTC midnight)
        fit the requested range."""
        assert get_bars is not None
        zone = calendar_for(instrument_id).zone
        last = min(end + timedelta(days=1), cutoff.astimezone(zone).date())
        loaded = load_instrument(get_bars(), instrument_id, "1d", start, last)
        limit = int(cutoff.timestamp())
        kept = [bar for bar in loaded.bars if bar.final and bar.end <= limit]
        bars = [
            Bar(
                bar.time,
                float(bar.open),
                float(bar.high),
                float(bar.low),
                float(bar.close),
                float(bar.volume),
            )
            for bar in kept
        ]
        days = [datetime.fromtimestamp(bar.time, zone).date() for bar in kept]
        return bars, days, zone.key

    def intraday_trades(ledgers: JournalStore, chosen: list[Trade]) -> list[IntradayTrade]:
        ordered = {
            str(doc["execution_id"]): doc.get("ordered_at_utc")
            for doc in ledgers.broker_executions()
        }
        out = []
        for trade in chosen:
            base = trade_input(trade)
            opens = [p for p in trade.allocations if p.role == "open"]
            times = [ordered.get(p.fill.execution_id) for p in opens]
            known = [datetime.fromisoformat(str(t).replace("Z", "+00:00")) for t in times if t]
            at = [p.fill.at for p in trade.allocations if p.fill.at is not None]
            closed = status_of(trade) == "closed"
            out.append(
                IntradayTrade(
                    trade_id=trade.trade_id,
                    instrument_id=trade.instrument_id,
                    long=base.long,
                    # Every opening order must have a time, or the decision is unknown.
                    ordered_at=min(known) if known and len(known) == len(times) else None,
                    held_until=max(at) if closed and at else None,
                    return_pct=base.return_pct,
                    holding_days=base.holding_days,
                )
            )
        return out

    def sessions_needed(trades: list[IntradayTrade]) -> list[tuple[str, date, date | None]]:
        """(instrument, entry session, previous session) for every timed long trade."""
        needed: dict[tuple[str, date], date | None] = {}
        for trade in trades:
            if not trade.long or trade.ordered_at is None:
                continue
            zone = calendar_for(trade.instrument_id).zone
            day = trade.ordered_at.astimezone(zone).date()
            if (trade.instrument_id, day) in needed:
                continue
            if _window(trade.instrument_id, day) is None:
                continue  # not a session day: counted as outside the session later
            before = _sessions_before(trade.instrument_id, day, 1)
            needed[(trade.instrument_id, day)] = (
                before[0].regular_open_utc.astimezone(zone).date() if before else None
            )
        return [(i, d, p) for (i, d), p in sorted(needed.items())]

    def request_count(needed: list[tuple[str, date, date | None]]) -> int:
        days = {(i, d) for i, d, _p in needed} | {(i, p) for i, _d, p in needed if p}
        return len(days)

    def load_extended(instrument_id: str, day: date) -> Any:
        """One session's 5-minute bars from pre-market open to after-market close."""
        assert get_bars is not None
        window = _window(instrument_id, day)
        if window is None:
            raise InvalidBarsQueryError(f"{instrument_id} has no session on {day}")
        result = get_bars()(
            BarsQuery(instrument_id, "5m", window.pre_open_utc, window.post_close_utc)
        )

        def epoch(text: object) -> int:
            return int(datetime.fromisoformat(str(text).replace("Z", "+00:00")).timestamp())

        bars = [
            EngineBar(
                time=epoch(b["interval_start_utc"]),
                end=epoch(b["interval_end_utc"]),
                open=Decimal(str(b["open"])),
                high=Decimal(str(b["high"])),
                low=Decimal(str(b["low"])),
                close=Decimal(str(b["close"])),
                volume=Decimal(str(b["volume"])),
                final=bool(b.get("is_final", True)),
            )
            for b in sorted(result.bars, key=lambda b: str(b["interval_start_utc"]))
        ]
        return SimpleNamespace(
            bars=bars,
            time_zone=calendar_for(instrument_id).zone.key,
            pin={"source_ids": [str(result.coverage.get("source_id", "unknown"))]},
        )

    def load_session(
        instrument_id: str,
        day: date,
        cutoff: datetime,
        cache: dict[tuple[str, date], Any],
        extended: bool = False,
    ) -> Any:
        key = (instrument_id, day)
        if key not in cache:
            assert get_bars is not None
            cache[key] = (
                load_extended(instrument_id, day)
                if extended
                else load_instrument(get_bars(), instrument_id, "5m", day, day, max_sessions=1)
            )
        loaded = cache[key]
        limit = int(cutoff.timestamp())
        kept = [bar for bar in loaded.bars if bar.final and bar.end <= limit]
        return loaded, kept

    def compute_intraday(
        body: RuleCandidatesRequest, ledgers: JournalStore, chosen: list[Trade]
    ) -> dict[str, Any]:
        trades = intraday_trades(ledgers, chosen)
        needed = sessions_needed(trades)
        count = request_count(needed)
        if count > MAX_INTRADAY_REQUESTS:
            raise SelectionError(
                f"this would read {count} sessions of 5-minute bars (one request each); "
                f"at most {MAX_INTRADAY_REQUESTS}: choose fewer instruments or a shorter period"
            )
        cutoff = now()
        cache: dict[tuple[str, date], Any] = {}
        blocks: dict[tuple[str, Any], Block] = {}
        failures: dict[str, list[str]] = {}
        for instrument_id, day, previous in needed:
            try:
                extended = body.extended_hours
                loaded, today = load_session(instrument_id, day, cutoff, cache, extended)
                before = (
                    load_session(instrument_id, previous, cutoff, cache, extended)[1]
                    if previous
                    else []
                )
            except (MarketDataError, InvalidBarsQueryError, LookupError, ValueError) as exc:
                failures.setdefault(instrument_id, []).append(str(exc)[:200])
                continue
            if not today:
                continue
            series = before + today
            blocks[(instrument_id, day)] = Block(
                instrument_id=instrument_id,
                session=day,
                bars=[
                    Bar(
                        b.time,
                        float(b.open),
                        float(b.high),
                        float(b.low),
                        float(b.close),
                        float(b.volume),
                    )
                    for b in series
                ],
                ends=[b.end for b in series],
                first_index=len(before),
                zone=loaded.time_zone,
                source=",".join(loaded.pin.get("source_ids", [])) or "unknown",
            )
        skipped = [
            {
                "instrument_id": instrument_id,
                "reason": f"{len(reasons)} session(s) failed: {reasons[0]}",
            }
            for instrument_id, reasons in sorted(failures.items())
        ]
        return infer_intraday(
            trades, blocks, skipped, "extended" if body.extended_hours else "regular"
        )

    def compute(body: RuleCandidatesRequest) -> dict[str, Any]:
        ledgers, review = journal(), store()
        assert ledgers is not None and review is not None
        if body.extended_hours and body.timeframe != "5m":
            raise SelectionError("extended hours apply to 5-minute snapshots only")
        chosen, account = select(trades_of(ledgers, review), body)
        if body.timeframe == "5m":
            if body.ledger != "broker":
                raise SelectionError(
                    "5-minute snapshots need the broker's order time: use the broker ledger"
                )
            instruments_5m = {t.instrument_id for t in chosen}
            if len(instruments_5m) > MAX_INSTRUMENTS:
                raise SelectionError(
                    f"the selection has {len(instruments_5m)} instruments; choose at most "
                    f"{MAX_INSTRUMENTS} (instrument_ids or a shorter period)"
                )
            return wrap(body, account, chosen, now(), compute_intraday(body, ledgers, chosen))
        inputs = [trade_input(t) for t in chosen]
        entries = entries_of(inputs)
        instruments = sorted({e.instrument_id for e in entries})
        if not instruments:
            raise SelectionError("the selection has no long entries")
        if len(instruments) > MAX_INSTRUMENTS:
            raise SelectionError(
                f"the selection has {len(instruments)} instruments; choose at most "
                f"{MAX_INSTRUMENTS} (instrument_ids or a shorter period)"
            )
        cutoff = now()
        bars: dict[str, tuple[list[Bar], list[date], str]] = {}
        skipped: list[dict[str, str]] = []
        for instrument_id in instruments:
            last = max(t.last_day for t in inputs if t.instrument_id == instrument_id)
            try:
                bars[instrument_id] = load(
                    instrument_id, history_start(entries, instrument_id), last, cutoff
                )
            except (MarketDataError, InvalidBarsQueryError, LookupError, ValueError) as exc:
                skipped.append({"instrument_id": instrument_id, "reason": str(exc)[:300]})
        return wrap(body, account, chosen, cutoff, infer(inputs, bars, skipped))

    def estimate(body: RuleCandidatesRequest) -> dict[str, Any]:
        ledgers, review = journal(), store()
        assert ledgers is not None and review is not None
        chosen, account = select(trades_of(ledgers, review), body)
        instruments = sorted({t.instrument_id for t in chosen})
        if body.timeframe == "5m":
            if body.ledger != "broker":
                raise SelectionError(
                    "5-minute snapshots need the broker's order time: use the broker ledger"
                )
            trades = intraday_trades(ledgers, chosen)
            requests = request_count(sessions_needed(trades))
            timed = sum(1 for t in trades if t.long and t.ordered_at is not None)
            untimed = sum(1 for t in trades if t.long and t.ordered_at is None)
        else:
            requests, timed, untimed = len(instruments), 0, 0
        return {
            "kind": "rule_candidates_estimate",
            "schema_version": "0.1",
            "timeframe": body.timeframe,
            "account_ref": account,
            "trade_count": len(chosen),
            "instrument_count": len(instruments),
            "bar_requests": requests,
            "max_bar_requests": MAX_INTRADAY_REQUESTS if body.timeframe == "5m" else None,
            "timed_long_trades": timed,
            "untimed_long_trades": untimed,
        }

    def wrap(
        body: RuleCandidatesRequest,
        account: str | None,
        chosen: list[Trade],
        cutoff: datetime,
        result: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            "kind": "rule_candidates_response",
            "schema_version": "0.1",
            "created_at_utc": _utc(cutoff),
            "selection": {
                "ledger": body.ledger,
                "account_ref": account,
                "from_date": None if body.from_date is None else body.from_date.isoformat(),
                "to_date": None if body.to_date is None else body.to_date.isoformat(),
                "instrument_ids": body.instrument_ids,
                "trade_count": len(chosen),
                "trade_ids": sorted(t.trade_id for t in chosen),
            },
            **result,
        }

    def ready(request: Request) -> JSONResponse | None:
        if journal() is None or store() is None:
            return error_response(
                request,
                503,
                "review_storage_unconfigured",
                "Set SIW_DATA_DIR to infer rules from trades; nothing was read or written",
            )
        if get_bars is None:
            return error_response(request, 503, "bars_unavailable", "No bar service is configured")
        return None

    @application.post("/v1/review/rule-candidates", response_model=None)
    def rule_candidates(request: Request, body: RuleCandidatesRequest) -> Response:
        blocked = ready(request)
        if blocked is not None:
            return blocked
        try:
            document = compute(body)
        except SelectionError as exc:
            return error_response(request, 422, "invalid_selection", str(exc))
        validate_document(document)
        return JSONResponse(content=document)

    @application.post("/v1/review/rule-candidates/estimate", response_model=None)
    def estimate_candidates(request: Request, body: RuleCandidatesRequest) -> Response:
        """How many bar requests a run would make; nothing is fetched."""
        blocked = ready(request)
        if blocked is not None:
            return blocked
        try:
            document = estimate(body)
        except SelectionError as exc:
            return error_response(request, 422, "invalid_selection", str(exc))
        validate_document(document)
        return JSONResponse(content=document)

    @application.post("/v1/review/rule-candidates/save", response_model=None)
    def save_candidate(request: Request, body: RuleCandidateSaveRequest) -> Response:
        blocked = ready(request)
        if blocked is not None:
            return blocked
        saver = save_strategy()
        if saver is None:
            return error_response(
                request, 503, "backtest_storage_unconfigured", "Set SIW_DATA_DIR to keep strategies"
            )
        try:
            document = compute(body)
        except SelectionError as exc:
            return error_response(request, 422, "invalid_selection", str(exc))
        if document["explanatory_only"]:
            return error_response(
                request,
                422,
                "too_few_entries",
                f"{document['entries']} entries is below the minimum of "
                f"{document['min_entries']}: the candidates are explanatory only",
            )
        if body.candidate_index >= len(document["candidates"]):
            return error_response(
                request, 422, "unknown_candidate", "the candidates changed; infer again"
            )
        candidate = document["candidates"][body.candidate_index]
        try:
            saved = saver(body.name.strip(), candidate["definition"])
        except StrategyError as exc:
            return error_response(request, 422, "invalid_strategy", str(exc))
        provenance = {
            "kind": "rule_candidate_provenance",
            "schema_version": "0.1",
            "strategy_id": saved["strategy_id"],
            "strategy_version": saved["version"],
            "saved_at_utc": _utc(now()),
            "source": "own_trades",
            "inference_version": document["inference_version"],
            "selection": document["selection"],
            "entries": document["entries"],
            "fit_until": document["fit_until"],
            "candidate": {
                "label": candidate["label"],
                "conditions": candidate["conditions"],
                "fit": candidate["fit"],
                "check": candidate["check"],
            },
        }
        validate_document(provenance)
        review = store()
        assert review is not None
        review.save_rule_provenance(provenance)
        return JSONResponse(status_code=201, content={"strategy": saved, "provenance": provenance})
