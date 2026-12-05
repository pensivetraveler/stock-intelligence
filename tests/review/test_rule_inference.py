"""ADR 0064 §4 stage 2: rule candidates from one ledger's trades."""

from __future__ import annotations

import random
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from packages.contracts.validator import validate_document
from services.backtest.indicators import Bar
from services.backtest.strategy import RuleEvaluator, validate_definition
from services.review.rule_inference import MIN_ENTRIES, TradeInput, infer

ZONE = "America/New_York"


def sessions(count: int, start: date = date(2025, 1, 2)) -> list[date]:
    days: list[date] = []
    day = start
    while len(days) < count:
        if day.weekday() < 5:
            days.append(day)
        day += timedelta(days=1)
    return days


def make_bars(
    days: list[date], spikes: set[int], seed: int = 7
) -> tuple[list[Bar], list[date], str]:
    """A random walk; the sessions in `spikes` trade five times the usual volume."""
    rng = random.Random(seed)
    price = 100.0
    bars = []
    for i, day in enumerate(days):
        price *= 1 + rng.uniform(-0.02, 0.02)
        start = int(datetime(day.year, day.month, day.day, 14, 30, tzinfo=timezone.utc).timestamp())
        volume = 5000.0 if i in spikes else 1000.0 * rng.uniform(0.8, 1.2)
        bars.append(Bar(start, price, price * 1.01, price * 0.99, price, volume))
    return bars, days, ZONE


def trades_after(days: list[date], signal_indexes: list[int]) -> list[TradeInput]:
    out = []
    for n, i in enumerate(signal_indexes):
        opened = days[i + 1]
        out.append(
            TradeInput(
                trade_id=f"t{n}",
                instrument_id="us:synth:xnas:2026",
                opened_on=opened,
                last_day=days[i + 3],
                long=True,
                return_pct=Decimal("6") if n % 3 else Decimal("-2"),
                holding_days=(days[i + 3] - opened).days,
            )
        )
    return out


def wrap(result: dict[str, object]) -> dict[str, object]:
    return {
        "kind": "rule_candidates_response",
        "schema_version": "0.1",
        "created_at_utc": "2026-12-04T00:00:00Z",
        "selection": {
            "ledger": "broker",
            "account_ref": "toss",
            "from_date": None,
            "to_date": None,
            "instrument_ids": None,
            "trade_count": 1,
            "trade_ids": ["t0"],
        },
        **result,
    }


def test_finds_the_volume_spike_before_each_entry_with_the_engine_numbers() -> None:
    days = sessions(600)
    signals = list(range(280, 580, 8))  # 38 entries, after the warm-up
    bars = make_bars(days, set(signals))
    result = infer(trades_after(days, signals), {"us:synth:xnas:2026": bars})

    validate_document(wrap(result))
    assert result["entries"] == len(signals)
    assert result["explanatory_only"] is False
    assert result["fit_until"] is not None
    best = result["candidates"][0]
    # Nothing is padded on: a condition that barely raises the score is not added.
    assert [c["feature"] for c in best["conditions"]] == ["volume_avg20"]
    assert best["fit"]["recall"] == "1.0000"
    assert float(best["fit"]["control_rate"]) < 0.05
    # The later 30% only checks the thresholds the first 70% chose.
    assert best["check"] is not None
    assert best["check"]["entries"] + best["fit"]["entries"] == len(signals)
    assert float(best["check"]["recall"]) >= 0.7
    assert best["check"]["control_fired"] == 0
    # The definition is a valid rules strategy; recomputing with the engine agrees.
    definition = validate_definition(best["definition"])
    evaluator = RuleEvaluator(definition, bars[0], ZONE)
    caught = sum(evaluator.holds(definition["entry"], i) for i in signals)
    assert caught == best["fit"]["caught"] + best["check"]["caught"]
    # Exit levels from the trades: median gain 6%, median loss 2%.
    assert (definition["take_profit_pct"], definition["stop_loss_pct"]) == ("6", "2")


def test_the_entry_days_own_bar_is_never_used() -> None:
    days = sessions(600)
    signals = list(range(280, 580, 8))
    # The spike is on the entry day itself: knowing it would be looking ahead.
    bars = make_bars(days, {i + 1 for i in signals})
    result = infer(trades_after(days, signals), {"us:synth:xnas:2026": bars})

    for candidate in result["candidates"]:
        assert (
            float(candidate["fit"]["recall"]) < 1.0 or float(candidate["fit"]["control_rate"]) > 0.2
        )


def test_below_thirty_entries_is_explanatory_only_and_has_no_holdout() -> None:
    days = sessions(500)
    signals = list(range(280, 280 + 8 * 12, 8))  # 12 entries
    result = infer(
        trades_after(days, signals), {"us:synth:xnas:2026": make_bars(days, set(signals))}
    )

    assert result["entries"] == 12 < MIN_ENTRIES
    assert result["explanatory_only"] is True
    assert result["fit_until"] is None
    assert all(c["check"] is None for c in result["candidates"])


def test_features_without_enough_history_are_excluded() -> None:
    days = sessions(200)
    signals = list(range(30, 190, 5))  # entries start before SMA(60) and RSI warm up
    result = infer(
        trades_after(days, signals), {"us:synth:xnas:2026": make_bars(days, set(signals))}
    )

    status = {f["key"]: f["status"] for f in result["features"]}
    assert status["close_sma60"] == "excluded"
    assert status["volume_avg20"] == "used"
    assert all(
        "close_sma60" not in {c["feature"] for c in item["conditions"]}
        for item in result["candidates"]
    )


def test_instruments_without_bars_are_reported_and_shorts_are_left_out() -> None:
    days = sessions(400)
    signals = list(range(280, 390, 8))
    trades = trades_after(days, signals)
    short = TradeInput("s1", "us:other:xnas:2026", days[300], days[302], False, None, None)
    result = infer(
        [*trades, short],
        {"us:synth:xnas:2026": make_bars(days, set(signals))},
        [{"instrument_id": "us:gone:xnas:2026", "reason": "no bars"}],
    )

    assert result["entries"] == len(signals)
    assert result["skipped"] == [{"instrument_id": "us:gone:xnas:2026", "reason": "no bars"}]
