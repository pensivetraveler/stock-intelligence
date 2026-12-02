"""Stage 3 number-change proposals and their review brief (mondash #135)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import pytest

from services.screening.flow_proposal import (
    MIN_SESSIONS,
    brief_markdown,
    changed_fields,
    compare,
    gate,
    neighbors,
    parse_rules,
)
from services.screening.flow_simulator import Candidate, Rules, summarize
from tests.screening.test_flow_watch import BASE, session, t

# Two movers in twenty minutes: excluded live (3/20), eligible at 2/20.
TWO_MOVERS = "m" + "f" * 9 + "m" + "f" * 9


def _document(day: str, candidates: list[Candidate], grid: list[Rules]) -> dict[str, Any]:
    return {
        "session_date": day,
        "results": summarize(candidates, grid),
        "record": {"gaps": []},
        "halts_in_record": True,
        "skipped": {},
    }


def test_parse_rules_keeps_live_values_for_names_not_given() -> None:
    rules = parse_rules("min_dollars=10000, volatility=2/20")
    assert rules.min_dollars == Decimal(10000)
    assert rules.volatility_required == 2 and rules.volatility_window == 20
    assert rules.min_shares == Rules().min_shares
    assert changed_fields(Rules(), rules) == ["min_dollars", "volatility_required"]
    assert parse_rules("min_move_percent=0.5").min_move_ratio == Decimal("0.005")


@pytest.mark.parametrize("text", ["window=3", "min_dollars", "liquidity=6/5", "min_shares=x"])
def test_parse_rules_refuses_bad_input(text: str) -> None:
    with pytest.raises(ValueError):
        parse_rules(text)


def test_compare_lines_up_sessions_and_runs_the_checks() -> None:
    live, proposed = Rules(), Rules(volatility_required=2)
    grid = [live, proposed]
    day1 = _document(
        "2026-12-01",
        [
            Candidate("AAA", t(0), tuple(session(TWO_MOVERS))),
            Candidate("BBB", t(0), tuple(session(BASE))),
        ],
        grid,
    )
    day2 = _document("2026-12-02", [Candidate("CCC", t(0), tuple(session(TWO_MOVERS)))], grid)
    result = compare([day1, day2], live, proposed)
    checks = result["checks"]
    assert checks["sessions"] == 2 and not checks["enough_sessions"]
    assert checks["same_direction_every_session"]
    assert checks["symbols_admitted"] == 2 and checks["symbols_dropped"] == 0
    assert result["admitted"] == ["2026-12-01 AAA", "2026-12-02 CCC"]
    assert result["sessions"][0]["ever_eligible"] == [1, 2]
    assert result["changed"] == ["volatility_required"]


def test_brief_marks_the_changed_rule_and_flags_a_small_sample() -> None:
    live, proposed = Rules(), Rules(volatility_required=2)
    day = _document(
        "2026-12-01", [Candidate("AAA", t(0), tuple(session(TWO_MOVERS)))], [live, proposed]
    )
    proposal = {
        "rationale": "변동성 3/20은 너무 빡빡하다",
        "comparison": compare([day], live, proposed),
    }
    text = brief_markdown(proposal)
    assert "| 3/20 | 2/20 **(변경)** |" in text
    assert f"기준 {MIN_SESSIONS}개 이상: 미달" in text
    assert "변동성 3/20은 너무 빡빡하다" in text
    assert '"verdict": "support|oppose|insufficient_evidence"' in text


def test_neighbors_move_each_changed_number_one_step() -> None:
    proposed = Rules(volatility_required=2, min_dollars=Decimal(10000))
    found = neighbors(Rules(), proposed)
    assert Rules(volatility_required=1, min_dollars=Decimal(10000)) in found
    # volatility_required 3 with $10,000 is a neighbour; the live rules never are.
    assert Rules(volatility_required=3, min_dollars=Decimal(10000)) in found
    assert Rules(volatility_required=2, min_dollars=Decimal(9000)) in found
    assert Rules() not in found


def test_the_gate_stops_a_small_sample_without_a_reviewer() -> None:
    live, proposed = Rules(), Rules(volatility_required=2)
    day = _document(
        "2026-12-01", [Candidate("AAA", t(0), tuple(session(TWO_MOVERS)))], [live, proposed]
    )
    result = compare([day], live, proposed)
    assert not result["gate"]["passed"]
    assert any("세션 1개" in reason for reason in result["gate"]["reasons"])
    assert not result["checks"]["leave_one_out_stable"]  # one session cannot be left out


def test_leave_one_out_and_sensitivity_are_reported() -> None:
    live, proposed = Rules(), Rules(volatility_required=2)
    nearby = neighbors(live, proposed)
    grid = [live, proposed, *nearby]
    days = [
        _document(f"2026-12-0{i}", [Candidate("AAA", t(0), tuple(session(TWO_MOVERS)))], grid)
        for i in range(1, 4)
    ]
    checks = compare(days, live, proposed, nearby)["checks"]
    assert checks["leave_one_out_stable"]
    assert [item["delta"] > 0 for item in checks["sensitivity"]] == [True]  # 1/20 admits too
    assert not checks["fragile"]
    assert checks["lookahead"] == "none_by_construction"


def test_gate_lists_every_reason() -> None:
    checks = {
        "enough_sessions": False,
        "sessions": 2,
        "candidates": 10,
        "same_direction_every_session": False,
        "leave_one_out_stable": False,
        "fragile": True,
        "concentrated": True,
        "top3_share_of_change": 0.8,
        "total_delta": 0,
    }
    assert len(gate(checks)) == 7


def test_paired_first_eligible_and_outcome_groups() -> None:
    live, proposed = Rules(), Rules(volatility_required=2)
    # Movers at minutes 8, 10 and 25: eligible at 2/20 from minute 19 (end of warm-up),
    # live (3/20) only from minute 25.
    early = "".join("m" if i in (8, 10, 25) else "f" for i in range(27))
    day = _document(
        "2026-12-01",
        [
            Candidate("AAA", t(0), tuple(session(early))),
            Candidate("NEW", t(0), tuple(session(TWO_MOVERS + "ff"))),
        ],
        [live, proposed],
    )
    result = compare([day], live, proposed)
    assert result["paired"]["symbols"] == 1
    assert result["paired"]["first_eligible_earlier"] == 1
    assert result["paired"]["median_minutes_earlier"] > 0
    assert result["outcomes"]["proposed_admitted"]["symbols"] == 1
    assert result["outcomes"]["live"]["symbols"] == 1
    text = brief_markdown({"rationale": "", "comparison": result})
    assert "제안에서 새로 대상" in text and "짝지은 첫 대상 시각" in text
