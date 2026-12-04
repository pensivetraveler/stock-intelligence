"""ADR 0064 §4 stage 2: the rule-candidate endpoints over a real journal and review store."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from packages.contracts.validator import validate_document
from services.api.main import create_app
from services.backtest.jobs import BacktestRunner
from services.backtest.store import BacktestStore
from services.journal.store import JournalStore
from services.review.store import ReviewStore
from tests.agents.test_review_agent import broker

NOW = datetime(2026, 10, 26, 12, 0, tzinfo=timezone.utc)


def business_days(start: date, end: date) -> list[date]:
    days, day = [], start
    while day <= end:
        if day.weekday() < 5:
            days.append(day)
        day += timedelta(days=1)
    return days


ENTRY_DAYS = business_days(date(2026, 1, 5), date(2026, 10, 1))[::5][:35]
SPIKES = {business_days(d - timedelta(days=6), d - timedelta(days=1))[-1] for d in ENTRY_DAYS}


@dataclass
class Result:
    bars: list[dict[str, Any]]
    coverage: dict[str, Any]


def fake_bars(query: Any) -> Result:
    out = []
    price = 100.0
    for n, day in enumerate(business_days(query.start_utc.date(), query.end_utc.date())):
        price *= 1.001 if n % 3 else 0.999
        start = datetime(day.year, day.month, day.day, 14, 30, tzinfo=timezone.utc)
        end = start + timedelta(hours=6, minutes=30)
        if end > query.end_utc:
            break
        out.append(
            {
                "interval_start_utc": start.isoformat().replace("+00:00", "Z"),
                "interval_end_utc": end.isoformat().replace("+00:00", "Z"),
                "open": str(price),
                "high": str(price * 1.01),
                "low": str(price * 0.99),
                "close": str(price),
                "volume": "6000" if day in SPIKES else str(1000 + (n % 7) * 30),
                "is_final": True,
            }
        )
    coverage = {
        "missing_intervals": [],
        "expected_interval_count": len(out),
        "adjustment": "raw",
        "source_id": "fake",
        "source_feed_scope": "test",
        "dataset_revision": "fake-1",
    }
    return Result(out, coverage)


def round_trips(account: str, days: list[date]) -> list[dict[str, Any]]:
    documents = []
    for n, day in enumerate(days):
        sell_day = business_days(day + timedelta(days=1), day + timedelta(days=5))[1]
        documents.append(broker(f"{account}-b{n}", "buy", "100.00", f"{day}T15:00:00Z", account))
        exit_price = "106.00" if n % 3 else "98.00"
        documents.append(
            broker(f"{account}-s{n}", "sell", exit_price, f"{sell_day}T15:00:00Z", account)
        )
    return documents


@pytest.fixture
def setup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[TestClient, JournalStore, ReviewStore]]:
    monkeypatch.delenv("SIW_DATA_DIR", raising=False)
    import services.api.main as main

    original = main.MarketBarsService

    class Synthetic:
        def __init__(self, _provider: object) -> None:
            pass

        def get_bars(self, query: Any) -> Any:
            return fake_bars(query)

    main.MarketBarsService = Synthetic  # type: ignore[assignment,misc]
    journal = JournalStore(tmp_path / "journal")
    store = BacktestStore(tmp_path / "backtests.sqlite3", lambda: NOW)
    runner = BacktestRunner(store, lambda: fake_bars)  # type: ignore[arg-type,return-value]
    review = ReviewStore(tmp_path / "review.sqlite3", lambda: NOW)
    app = create_app(
        journal_store=journal, backtest_runner=runner, review_store=review, clock=lambda: NOW
    )
    try:
        with TestClient(app) as client:
            yield client, journal, review
    finally:
        main.MarketBarsService = original  # type: ignore[misc]
        runner.stop()


def test_candidates_then_save_with_provenance(
    setup: tuple[TestClient, JournalStore, ReviewStore],
) -> None:
    client, journal, review = setup
    for document in round_trips("toss-1", ENTRY_DAYS):
        journal.record_broker_execution(document)

    response = client.post("/v1/review/rule-candidates", json={"ledger": "broker"})

    assert response.status_code == 200, response.text
    document = response.json()
    validate_document(document)
    assert document["selection"]["account_ref"] == "toss-1"
    assert document["entries"] == 35
    assert document["explanatory_only"] is False
    best = document["candidates"][0]
    assert best["conditions"][0]["feature"] == "volume_avg20"
    assert best["fit"]["recall"] == "1.0000"
    assert document["exit"]["take_profit_pct"] == "6"
    assert document["exit"]["stop_loss_pct"] == "2"

    saved = client.post(
        "/v1/review/rule-candidates/save",
        json={"ledger": "broker", "candidate_index": 0, "name": "거래량 급증 다음 날"},
    )

    assert saved.status_code == 201, saved.text
    strategy = saved.json()["strategy"]
    assert strategy["definition"] == best["definition"]
    provenance = review.rule_provenance(strategy["strategy_id"])
    assert len(provenance) == 1
    assert provenance[0]["source"] == "own_trades"
    assert provenance[0]["selection"]["trade_count"] == 35
    assert provenance[0]["candidate"]["label"] == best["label"]


def test_few_entries_are_explanatory_and_cannot_be_saved(
    setup: tuple[TestClient, JournalStore, ReviewStore],
) -> None:
    client, journal, _review = setup
    for document in round_trips("toss-1", ENTRY_DAYS):
        journal.record_broker_execution(document)
    body = {"ledger": "broker", "to_date": ENTRY_DAYS[9].isoformat()}

    preview = client.post("/v1/review/rule-candidates", json=body).json()
    saved = client.post(
        "/v1/review/rule-candidates/save", json={**body, "candidate_index": 0, "name": "x"}
    )

    assert preview["entries"] == 10
    assert preview["explanatory_only"] is True
    assert (saved.status_code, saved.json()["error"]["code"]) == (422, "too_few_entries")


def test_mixed_accounts_and_empty_selections_are_refused(
    setup: tuple[TestClient, JournalStore, ReviewStore],
) -> None:
    client, journal, _review = setup
    for document in round_trips("toss-1", ENTRY_DAYS[:5]) + round_trips(
        "kiwoom-1", ENTRY_DAYS[5:10]
    ):
        journal.record_broker_execution(document)

    mixed = client.post("/v1/review/rule-candidates", json={"ledger": "broker"})
    one = client.post(
        "/v1/review/rule-candidates", json={"ledger": "broker", "account_ref": "kiwoom-1"}
    )
    empty = client.post("/v1/review/rule-candidates", json={"ledger": "manual"})

    assert (mixed.status_code, mixed.json()["error"]["code"]) == (422, "invalid_selection")
    assert "account_ref" in mixed.json()["error"]["message"]
    assert one.status_code == 200
    assert one.json()["entries"] == 5
    assert empty.status_code == 422
