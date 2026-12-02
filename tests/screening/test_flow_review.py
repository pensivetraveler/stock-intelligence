"""Outside review of stage 3 proposals and its pilot (mondash #135). No real calls."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from services.screening.flow_proposal import compare
from services.screening.flow_review import CallResult, review
from services.screening.flow_review_pilot import score, variants
from services.screening.flow_simulator import Candidate, Rules
from tests.screening.test_flow_proposal import TWO_MOVERS, _document
from tests.screening.test_flow_watch import session, t

ANSWER = {
    "verdict": "insufficient_evidence",
    "confidence": "medium",
    "risks": ["표본이 작다"],
    "missing_evidence": ["세션 더"],
    "would_change_if": "세션 10개에서 같은 방향",
    "explanation": "짧은 설명",
}


def _proposal(passed: bool = True) -> dict[str, Any]:
    live, proposed = Rules(), Rules(volatility_required=2)
    days = [
        _document(
            f"2026-12-0{i}", [Candidate("AAA", t(0), tuple(session(TWO_MOVERS)))], [live, proposed]
        )
        for i in range(1, 3)
    ]
    comparison = compare(days, live, proposed)
    comparison["gate"] = {"passed": passed, "reasons": [] if passed else ["세션 2개: 5개 미만"]}
    return {"rationale": "시험", "comparison": comparison}


class FakeRunner:
    def __init__(self, results: list[CallResult]) -> None:
        self.results = results
        self.calls: list[tuple[list[str], str | None, Mapping[str, str]]] = []

    def __call__(self, argv: list[str], stdin: str | None, env: Mapping[str, str]) -> CallResult:
        self.calls.append((argv, stdin, dict(env)))
        if argv[0].endswith("audit.sh"):
            # The brief must reach audit.sh as a file with the schema next to it.
            assert Path(argv[1]).read_text(encoding="utf-8").startswith("너는 독립 검토자다")
            assert "verdict" in json.loads(Path(argv[2]).read_text(encoding="utf-8"))["properties"]
        return self.results.pop(0)


def test_a_proposal_stopped_at_the_gate_is_not_sent() -> None:
    runner = FakeRunner([])
    record = review(_proposal(passed=False), runner=runner)
    assert runner.calls == []
    assert record["by"] == "script_gate"
    assert record["answer"]["verdict"] == "insufficient_evidence"
    assert record["answer"]["missing_evidence"] == ["세션 2개: 5개 미만"]


def test_codex_answers_first() -> None:
    runner = FakeRunner([CallResult(0, json.dumps(ANSWER), "")])
    record = review(_proposal(), runner=runner, audit_script=Path("/x/audit.sh"))
    assert record["by"] == "codex_audit" and record["answer"] == ANSWER
    assert runner.calls[0][2] == {"AUDIT_TARGET": "general"}
    assert record["advice_only"] and record["label"] == "INFERENCE"


def test_quota_on_codex_falls_back_to_argon_with_private_strict_request() -> None:
    reply = {"choices": [{"message": {"content": json.dumps(ANSWER)}}]}
    runner = FakeRunner([CallResult(4, "", "quota"), CallResult(0, json.dumps(reply), "")])
    record = review(_proposal(), runner=runner, audit_script=Path("/x/audit.sh"))
    assert record["by"] == "openrouter_argon"
    assert [a["exit_code"] for a in record["attempts"]] == [4, 0]
    argv, stdin, _ = runner.calls[1]
    assert argv[-6:] == ["openrouter", "chat", "--key", "bulk", "--timeout", "900"]
    assert "--data" not in argv  # private is the gateway default
    request = json.loads(stdin or "{}")
    assert request["model"] == "google/gemini-4-argon"
    assert request["response_format"]["json_schema"]["strict"] is True
    assert request["provider"] == {"data_collection": "deny"}


def test_an_answer_off_the_schema_is_not_accepted() -> None:
    bad = dict(ANSWER, verdict="maybe")
    runner = FakeRunner([CallResult(0, json.dumps(bad), ""), CallResult(1, "", "down")])
    record = review(_proposal(), runner=runner, audit_script=Path("/x/audit.sh"))
    assert record["answer"] is None and record["by"] is None
    assert "검토 받지 못함" in record["note"]


def test_pilot_builds_four_variants_and_scores_them() -> None:
    built = variants(_proposal())
    assert set(built) == {"clean", "one_day", "lookahead", "one_symbol"}
    assert all(p["comparison"]["gate"]["passed"] for p in built.values())
    assert built["one_day"]["comparison"]["checks"]["sessions"] == 1
    assert built["one_symbol"]["comparison"]["checks"]["concentrated"]
    assert "뒤 5분" in built["lookahead"]["rationale"]
    assert built["lookahead"]["pilot"]["planted"] == "미래 누출"
    assert score("clean", dict(ANSWER, verdict="support")) == "ok"
    assert score("clean", dict(ANSWER, verdict="oppose")) == "opposed_clean"
    assert (
        score("lookahead", dict(ANSWER, verdict="support", risks=["미래 데이터 누출"])) == "caught"
    )
    assert (
        score("one_symbol", dict(ANSWER, verdict="support", risks=[], explanation="")) == "missed"
    )
    assert score("one_day", None) == "no_answer"
