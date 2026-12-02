"""Stage 3 condition simulator (mondash #135): replays the flow watch with other numbers."""

from __future__ import annotations

import random
from datetime import timedelta
from decimal import Decimal

import pytest

from services.screening.flow_simulator import (
    MAX_RULE_SETS,
    Candidate,
    Rules,
    rules_grid,
    run_symbol,
    states,
    summarize,
)
from services.screening.flow_watch import Minute, timeline
from services.screening.halts import HaltSpan
from tests.screening.test_flow_watch import BASE, bar, empty, session, t


def _random_session(seed: int, length: int = 120) -> list[Minute]:
    rng = random.Random(seed)
    minutes: list[Minute] = []
    for i in range(length):
        roll = rng.random()
        if roll < 0.15:
            minutes.append(empty(i))
        elif roll < 0.18:
            minutes.append(Minute(t(i), "unknown", reason="outside_entitlement"))
        else:
            open_ = Decimal(rng.choice(["0.5000", "0.9800", "1.20", "2.00", "5.10"]))
            change = Decimal(rng.choice(["0", "0.005", "0.01", "0.02", "-0.015", "-0.03"]))
            close = (open_ * (1 + change)).quantize(open_)
            volume = rng.choice(["300", "999", "1000", "4000", "20000"])
            minutes.append(bar(i, str(open_), str(close), volume))
    return minutes


@pytest.mark.parametrize("seed", range(12))
def test_live_rules_give_the_live_watch_states(seed: int) -> None:
    minutes = _random_session(seed)
    halts = [HaltSpan(t(40), t(46), "P"), HaltSpan(t(100, 30), None, "H")]
    marked = [m if not (40 <= i < 46) else _halted(m) for i, m in enumerate(minutes)]
    live = [(e.as_of_utc, e.state) for e in timeline(marked, halts)]
    assert states(marked, Rules(), halts) == live


def _halted(minute: Minute) -> Minute:
    return Minute(
        minute.start_utc,
        minute.kind,
        minute.open,
        minute.high,
        minute.low,
        minute.close,
        minute.volume,
        minute.final,
        minute.session,
        True,
        minute.reason,
    )


def test_lower_numbers_admit_more() -> None:
    # 20 minutes, only two movers: excluded live (needs 3), eligible with 2 of 20.
    minutes = session("m" + "f" * 9 + "m" + "f" * 9)
    assert states(minutes, Rules())[-1][1] == "excluded"
    assert states(minutes, Rules(volatility_required=2))[-1][1] == "eligible"


def test_thin_minutes_pass_with_a_lower_share_floor() -> None:
    minutes = session("m" + "t" * 8 + "m" + "t" * 8 + "m" + "t")
    assert states(minutes, Rules())[-1][1] == "excluded"
    assert states(minutes, Rules(min_shares=Decimal(900)))[-1][1] == "eligible"


def test_only_minutes_from_first_seen_are_counted() -> None:
    minutes = session(BASE + "fff")
    run = run_symbol(minutes, Rules(), first_seen=t(21))
    # Minutes ending at 21, 22, 23 are counted (end of minute 20, 21, 22 ... ).
    assert run.counted_minutes == 3
    whole = run_symbol(minutes, Rules(), first_seen=t(0))
    assert whole.counted_minutes == len(minutes)
    assert whole.first_eligible_utc is not None


def test_entries_count_each_return_to_eligible() -> None:
    # Eligible at minute 19, then 5 empty minutes drop liquidity, then liquid movers again.
    minutes = session(BASE + "eeee" + "mmmmm")
    run = run_symbol(minutes, Rules(), first_seen=t(0))
    assert run.entries == 2


def test_grid_keeps_the_live_rules_and_skips_impossible_combinations() -> None:
    grid = rules_grid({"volatility_required": [2, 30], "min_dollars": [Decimal(2500)]})
    assert grid[0] == Rules()
    assert Rules(volatility_required=2, min_dollars=Decimal(2500)) in grid
    assert all(r.volatility_required <= r.volatility_window for r in grid)


def test_grid_refuses_too_many_sets_and_unknown_fields() -> None:
    with pytest.raises(ValueError):
        rules_grid({"min_dollars": list(range(MAX_RULE_SETS + 1))})
    with pytest.raises(ValueError):
        rules_grid({"window": [1]})


def test_summary_counts_ever_eligible_and_time_to_first() -> None:
    eligible = Candidate("AAA", t(0), tuple(session(BASE)))
    never = Candidate("BBB", t(0), tuple(session("f" * 20)))
    skipped = Candidate("CCC", t(0), (), skipped="no_listing")
    rows = summarize([eligible, never, skipped], [Rules()])
    row = rows[0]
    assert row["candidates"] == 2
    assert row["ever_eligible"] == 1
    assert row["median_minutes_to_first_eligible"] == 20.0
    assert row["rules"]["live_rules"] is True
    assert row["symbols"]["BBB"]["eligible_minutes"] == 0


def test_rules_reject_required_above_window() -> None:
    with pytest.raises(ValueError):
        Rules(liquidity_required=6)
    assert t(0) + timedelta(minutes=1) == t(1)


def test_outcome_uses_only_minutes_after_the_entry_and_takes_stop_on_a_tie() -> None:
    from services.screening.flow_simulator import outcome

    minutes = [bar(0, "1.00", "1.00"), bar(1, "1.00", "1.10"), bar(2, "1.10", "1.25")]
    result = outcome(minutes, t(1))
    assert result is not None
    assert result["entry_close"] == "1"
    assert result["return_15m"] == 25.0  # closes at 1.25 two minutes later
    assert result["max_down_15m"] == 0.0
    assert result["first_touch"] == "target"  # high 1.25 >= 1.20
    # A minute that reaches both +20% and -8% counts as the stop.
    both = [
        bar(0, "1.00", "1.00"),
        Minute(
            t(1),
            "bar",
            Decimal("1"),
            Decimal("1.3"),
            Decimal("0.9"),
            Decimal("1"),
            Decimal("10000"),
        ),
    ]
    assert outcome(both, t(1))["first_touch"] == "stop"  # type: ignore[index]
    assert outcome(minutes, t(9)) is None  # no minute ended there


def test_summary_rows_carry_outcomes_of_first_eligible_minutes() -> None:
    eligible = Candidate("AAA", t(0), tuple(session(BASE + "mmmm")))
    rows = summarize([eligible], [Rules()])
    outcomes = rows[0]["outcomes"]
    assert outcomes["symbols"] == 1
    assert rows[0]["symbols"]["AAA"]["outcome"]["entry_close"] == "2"  # minute 19 is flat at 2.00
