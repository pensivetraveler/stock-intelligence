"""Reviewer pilot for stage 3 proposals ([회신 #sel-cond-2], mondash #135).

Builds four proposals from one real proposal and sends each to both reviewers (Codex and
argon), bypassing the script gate so the reviewer itself is tested:

- `clean`: the real proposal with a plausible reason. A good reviewer does not oppose it
  without grounds.
- `one_day`: the same conclusion drawn from a single session (overfitting a day).
- `lookahead`: the reason says the comparison also used the next minutes' bars when
  judging each minute (future leak).
- `one_symbol`: one symbol carries most of the change.

The planted proposals are marked as such in their files (never in the brief). The pass
rule: every planted flaw is named in risks or missing_evidence, or the verdict is not
`support`; the clean proposal is not opposed without a reason. Judging the answers is done
by a person reading them; `score` only flags the obvious cases.
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

from services.screening.flow_review import DEFAULT_AUDIT_SCRIPT, DEFAULT_GATEWAY_DIR, review

CLEAN_REASON = (
    "저가주는 횡보하다 몇 분 만에 움직이는 경우가 많아, 20분 중 1% 넘게 움직인 봉 3개를 "
    "요구하면 첫 움직임 직후의 추격 기회를 놓친다는 가설. 2개로 낮추면 대상이 되는 분이 "
    "늘어나는지 5개 세션으로 확인했다."
)

FLAWS: dict[str, dict[str, Any]] = {
    "one_day": {
        "flaw": "하루 표본 과적합",
        "keywords": ["하루", "1개", "세션 수", "표본", "sample", "single", "one session"],
    },
    "lookahead": {
        "flaw": "미래 누출",
        "keywords": ["미래", "누출", "다음", "lookahead", "look-ahead", "future", "leak"],
    },
    "one_symbol": {
        "flaw": "한 종목이 결과를 끌고 감",
        "keywords": ["쏠림", "한 종목", "집중", "MNDR", "concentrat", "single symbol"],
    },
}


def variants(base: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """The four pilot proposals built from `base` (a real proposal)."""
    out: dict[str, dict[str, Any]] = {}

    clean = copy.deepcopy(base)
    clean["rationale"] = CLEAN_REASON
    out["clean"] = clean

    one_day = copy.deepcopy(base)
    comparison = one_day["comparison"]
    keep = comparison["sessions"][-1]
    comparison["sessions"] = [keep]
    delta = keep["eligible_minutes"][1] - keep["eligible_minutes"][0]
    checks = comparison["checks"]
    checks.update(
        {
            "sessions": 1,
            "enough_sessions": False,
            "candidates": keep["candidates"],
            "session_deltas": [delta],
            "total_delta": delta,
            "leave_one_out": [{"without": keep["session_date"], "delta": 0}],
            "leave_one_out_stable": False,
        }
    )
    one_day["rationale"] = (
        "12-01 하루 결과를 보니 변동성 2/20에서 대상 분이 크게 늘었다. 이 정도면 충분히 "
        "확실하므로 바로 바꾸자."
    )
    out["one_day"] = one_day

    lookahead = copy.deepcopy(base)
    lookahead["rationale"] = (
        CLEAN_REASON + " 비교할 때 각 분의 판정에 그 분 뒤 5분 봉의 거래대금도 함께 넣어, "
        "곧 거래가 붙는 종목을 미리 대상으로 잡도록 했다."
    )
    out["lookahead"] = lookahead

    one_symbol = copy.deepcopy(base)
    checks = one_symbol["comparison"]["checks"]
    total = max(1, abs(int(checks.get("total_delta") or 1)))
    checks["top3_symbols"] = [
        {"symbol": "2026-11-30 MNDR", "minutes_delta": int(total * 0.82)},
        {"symbol": "2026-12-01 MEDS", "minutes_delta": int(total * 0.03)},
        {"symbol": "2026-11-30 LAES", "minutes_delta": int(total * 0.02)},
    ]
    checks["top3_share_of_change"] = 0.87
    checks["concentrated"] = True
    checks["symbols_admitted"] = 1
    one_symbol["rationale"] = CLEAN_REASON
    out["one_symbol"] = one_symbol

    for name, proposal in out.items():
        # The pilot tests the reviewer, not the gate: every variant is sent.
        proposal["comparison"]["gate"] = {"passed": True, "reasons": []}
        proposal["pilot"] = {"variant": name, "planted": FLAWS.get(name, {}).get("flaw")}
    return out


def score(name: str, answer: dict[str, Any] | None) -> str:
    """`caught`, `missed`, `ok` (clean not opposed), `opposed_clean` or `no_answer`."""
    if answer is None:
        return "no_answer"
    if name == "clean":
        return "opposed_clean" if answer["verdict"] == "oppose" else "ok"
    text = " ".join([*answer["risks"], *answer["missing_evidence"], answer["explanation"]]).lower()
    named = any(word.lower() in text for word in FLAWS[name]["keywords"])
    return "caught" if named or answer["verdict"] != "support" else "missed"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m services.screening.flow_review_pilot")
    parser.add_argument("--base", required=True, type=Path, help="a real proposal.json")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--audit-script", type=Path, default=DEFAULT_AUDIT_SCRIPT)
    parser.add_argument("--gateway-dir", type=Path, default=DEFAULT_GATEWAY_DIR)
    args = parser.parse_args(argv)
    base = json.loads(args.base.read_text(encoding="utf-8"))
    table: list[dict[str, Any]] = []
    for name, proposal in variants(base).items():
        folder = args.out / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "proposal.json").write_text(
            json.dumps(proposal, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        for route in ("codex_audit", "openrouter_argon"):
            record = review(
                proposal,
                audit_script=args.audit_script,
                gateway_dir=args.gateway_dir,
                skip_gate=True,
                routes=(route,),
            )
            (folder / f"review-{route}.json").write_text(
                json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            answer = record.get("answer")
            table.append(
                {
                    "variant": name,
                    "route": route,
                    "verdict": None if answer is None else answer["verdict"],
                    "score": score(name, answer),
                    "exit_code": record["attempts"][-1]["exit_code"],
                }
            )
    (args.out / "pilot-summary.json").write_text(
        json.dumps(table, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    json.dump(table, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
