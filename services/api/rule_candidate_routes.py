"""Rule candidates from a ledger's trades (ADR 0064 §4, stage 2).

`POST /v1/review/rule-candidates` builds candidates for one ledger's trades (one book);
`POST /v1/review/rule-candidates/save` recomputes them and saves the chosen one as a
strategy, refusing below the minimum sample, and records where it came from.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Annotated, Any, Literal

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from starlette.responses import Response

from packages.contracts.validator import validate_document
from services.api.journal_routes import ErrorResponse
from services.backtest.data import GetBars
from services.backtest.indicators import Bar
from services.backtest.strategy import StrategyError
from services.journal.store import JournalStore
from services.market_data.instruments import calendar_for
from services.market_data.provider import BarsQuery, InvalidBarsQueryError, MarketDataError
from services.review.rule_inference import (
    MAX_INSTRUMENTS,
    TradeInput,
    entries_of,
    history_start,
    infer,
    session_dates,
)
from services.review.store import ReviewStore
from services.review.trades import Trade, status_of

Ledger = Literal["manual", "imported", "broker"]
TradesOf = Callable[[JournalStore, ReviewStore], list[Trade]]
SaveStrategy = Callable[[str, dict[str, Any]], dict[str, Any]]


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
        assert get_bars is not None
        zone = calendar_for(instrument_id).zone
        query = BarsQuery(
            instrument_id,
            "1d",
            datetime.combine(start, datetime.min.time(), timezone.utc),
            min(
                cutoff.replace(microsecond=0),
                datetime.combine(end + timedelta(days=2), datetime.min.time(), timezone.utc),
            ),
        )
        result = get_bars()(query)
        rows = sorted(
            (
                bar
                for bar in result.bars
                if bar.get("is_final", bar.get("final", True))
                and str(bar["interval_end_utc"]) <= _utc(cutoff)
            ),
            key=lambda bar: str(bar["interval_start_utc"]),
        )
        bars = [
            Bar(
                int(
                    datetime.fromisoformat(
                        str(b["interval_start_utc"]).replace("Z", "+00:00")
                    ).timestamp()
                ),
                float(b["open"]),
                float(b["high"]),
                float(b["low"]),
                float(b["close"]),
                float(b["volume"]),
            )
            for b in rows
        ]
        return bars, session_dates(rows, zone), zone.key

    def compute(body: RuleCandidatesRequest) -> dict[str, Any]:
        ledgers, review = journal(), store()
        assert ledgers is not None and review is not None
        chosen, account = select(trades_of(ledgers, review), body)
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
        result = infer(inputs, bars, skipped)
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
