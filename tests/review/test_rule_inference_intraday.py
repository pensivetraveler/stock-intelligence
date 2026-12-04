"""ADR 0064 §4 follow-up: rule candidates from the 5-minute bar before each order."""

from __future__ import annotations

import random
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from packages.contracts.validator import validate_document
from services.backtest.indicators import Bar
from services.review.rule_inference_intraday import Block, IntradayTrade, infer_intraday
from tests.review.test_rule_inference import sessions, wrap

ZONE = "America/New_York"
INSTRUMENT = "us:synth:xnas:2026"


def session_bars(day: date, seed: int, spike_at: int | None) -> tuple[list[Bar], list[int]]:
    """78 regular-session 5-minute bars (13:30-20:00 UTC); bar `spike_at` trades 6x."""
    rng = random.Random(seed)
    price = 50.0
    bars, ends = [], []
    open_utc = datetime(day.year, day.month, day.day, 14, 30, tzinfo=timezone.utc)
    for i in range(78):
        price *= 1 + rng.uniform(-0.003, 0.003)
        start = open_utc + timedelta(minutes=5 * i)
        volume = 6000.0 if i == spike_at else 1000.0 * rng.uniform(0.8, 1.2)
        bars.append(Bar(int(start.timestamp()), price, price * 1.002, price * 0.998, price, volume))
        ends.append(int((start + timedelta(minutes=5)).timestamp()))
    return bars, ends


def scenario(count: int, spike: bool = True) -> tuple[list[IntradayTrade], dict]:
    days = sessions(count + 1, date(2026, 3, 2))
    trades, blocks = [], {}
    for n, day in enumerate(days[1:]):
        spike_at = 20 + (n % 30)
        prev_bars, prev_ends = session_bars(days[n], seed=1000 + n, spike_at=None)
        bars, ends = session_bars(day, seed=n, spike_at=spike_at if spike else None)
        # The order comes 2 minutes after the spike bar ended: that bar is the snapshot.
        ordered = datetime.fromtimestamp(ends[spike_at], timezone.utc) + timedelta(minutes=2)
        trades.append(
            IntradayTrade(
                trade_id=f"t{n}",
                instrument_id=INSTRUMENT,
                long=True,
                ordered_at=ordered,
                held_until=ordered + timedelta(minutes=20),
                return_pct=Decimal("3") if n % 2 else Decimal("-1"),
                holding_days=0,
            )
        )
        blocks[(INSTRUMENT, day)] = Block(
            INSTRUMENT, day, prev_bars + bars, prev_ends + ends, len(prev_bars), ZONE, "test"
        )
    return trades, blocks


def test_finds_the_volume_bar_before_each_order() -> None:
    trades, blocks = scenario(36)
    result = infer_intraday(trades, blocks)

    validate_document(wrap(result))
    assert (result["timeframe"], result["snapshot"]) == ("5m", "last_bar_before_order")
    assert result["entries"] == 36
    assert result["bar_sources"] == [f"{INSTRUMENT}: test"]
    best = result["candidates"][0]
    assert [c["feature"] for c in best["conditions"]] == ["m5_volume_avg20"]
    assert best["fit"]["recall"] == "1.0000"
    assert float(best["fit"]["control_rate"]) < 0.02


def test_untimed_and_premarket_orders_are_counted_not_guessed() -> None:
    trades, blocks = scenario(10)
    untimed = IntradayTrade("u", INSTRUMENT, True, None, None, None, None)
    day = sorted(blocks)[0][1]
    premarket = IntradayTrade(
        "p",
        INSTRUMENT,
        True,
        datetime(day.year, day.month, day.day, 13, 0, tzinfo=timezone.utc),
        None,
        None,
        None,
    )
    result = infer_intraday([*trades, untimed, premarket], blocks)

    left = {item["reason"]: item["count"] for item in result["left_out"]}
    assert left["no broker order time"] == 1
    assert left["outside the regular session or no bars"] == 1
    assert result["entries"] == 10
    assert result["explanatory_only"] is True


def test_the_bar_still_forming_at_the_order_is_never_used() -> None:
    trades, blocks = scenario(36)
    # Orders 2 minutes *before* the spike bar ends: the spike is not yet visible.
    early = [
        IntradayTrade(
            t.trade_id,
            t.instrument_id,
            True,
            t.ordered_at - timedelta(minutes=4) if t.ordered_at else None,
            t.held_until,
            t.return_pct,
            0,
        )
        for t in trades
    ]
    result = infer_intraday(early, blocks)

    # Without the spike, nothing separates the order moments from the rest of the day.
    for candidate in result["candidates"]:
        assert float(candidate["fit_score"]) < 0.5
