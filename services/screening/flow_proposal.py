"""Proposals to change the stage 3 numbers, and the brief for their outside review (#135).

A proposal compares the live stage 3 rules with proposed ones over several past sessions,
using the condition simulator (`flow_simulator`). This module does the parts that need no
model:

- runs both rule sets over every session and lines the results up;
- checks what a script can check: how many sessions and candidates back the proposal,
  whether the change points the same way in every session, whether a few symbols carry
  most of it, and what each session's record is missing (gaps, halts, unknown minutes);
- writes the proposal (JSON) and a brief (Markdown) an outside reviewer can read without
  the repository.

Sending the brief to a reviewer and keeping its answer is a separate step: which route and
model review it is decided with the Local AI Gateway session (AGENTS.md, request
#sel-cond-2) and confirmed by the user. Nothing here changes the live numbers: that stays
the user's decision (ADR 0057).
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections.abc import Mapping, Sequence
from dataclasses import fields
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from services.screening.flow_simulator import (
    FetchBars,
    FindInstrument,
    GetHalts,
    Rules,
    api_fetchers,
    outcome_summary,
    simulate,
)

PROPOSAL_VERSION = "flow-proposal-1"
#: Fewer sessions than this cannot carry a change on their own (flagged, not refused).
MIN_SESSIONS = 5
#: Fewer candidates than this over all sessions cannot carry a change either.
MIN_CANDIDATES = 200
#: When the three symbols that moved most hold more than this share of the change.
CONCENTRATION_SHARE = 0.5

RULE_KEYS = (
    "min_dollars",
    "min_shares",
    "liquidity",
    "volatility",
    "min_move_percent",
    "min_move_ticks",
)


def parse_rules(text: str) -> Rules:
    """`min_dollars=10000,volatility=2/20,...` into rules; names not given keep the live
    value. Keys: min_dollars, min_shares, liquidity (M/N), volatility (M/N),
    min_move_percent, min_move_ticks."""
    values: dict[str, Any] = {}
    for part in (p.strip() for p in text.split(",")):
        if not part:
            continue
        key, sep, raw = part.partition("=")
        key, raw = key.strip(), raw.strip()
        if not sep or key not in RULE_KEYS:
            raise ValueError(f"unknown rule {part!r}; use {', '.join(RULE_KEYS)}")
        try:
            if key in ("liquidity", "volatility"):
                required, _, window = raw.partition("/")
                values[f"{key}_required"] = int(required)
                values[f"{key}_window"] = int(window)
            elif key == "min_move_percent":
                values["min_move_ratio"] = Decimal(raw) / 100
            elif key == "min_move_ticks":
                values["min_move_ticks"] = int(raw)
            else:
                values[key] = Decimal(raw)
        except (ValueError, InvalidOperation) as exc:
            raise ValueError(f"bad value in {part!r}") from exc
    return Rules(**values)


def changed_fields(live: Rules, proposed: Rules) -> list[str]:
    return [f.name for f in fields(Rules) if getattr(live, f.name) != getattr(proposed, f.name)]


def _row(document: Mapping[str, Any], rules: Rules) -> Mapping[str, Any]:
    wanted = rules.document()
    for row in document["results"]:
        if {k: v for k, v in row["rules"].items() if k != "live_rules"} == {
            k: v for k, v in wanted.items() if k != "live_rules"
        }:
            found: Mapping[str, Any] = row
            return found
    raise KeyError("rules not in the simulation")


#: One step of each number for the sensitivity check (the proposal moved by one step).
STEPS: dict[str, Decimal | int] = {
    "min_dollars": Decimal(1000),
    "min_shares": Decimal(250),
    "liquidity_required": 1,
    "volatility_required": 1,
    "min_move_ratio": Decimal("0.0025"),
    "min_move_ticks": 1,
}


def neighbors(live: Rules, proposed: Rules) -> list[Rules]:
    """The proposal with each changed number moved one step down and up (valid ones only).

    Windows (N of M/N) are moved through their `required` count only.
    """
    out: list[Rules] = []
    for name in changed_fields(live, proposed):
        step = STEPS.get(name)
        if step is None:
            continue
        for sign in (-1, 1):
            value = getattr(proposed, name) + sign * step
            try:
                rules = Rules(
                    **{**{f.name: getattr(proposed, f.name) for f in fields(Rules)}, name: value}
                )
            except ValueError:
                continue
            if rules not in (live, proposed) and rules not in out:
                out.append(rules)
    return out


def _sign(value: int) -> int:
    return (value > 0) - (value < 0)


def gate(checks: Mapping[str, Any]) -> list[str]:
    """Why a proposal cannot go to review (empty: it can). Script only, no model."""
    reasons: list[str] = []
    if not checks["enough_sessions"]:
        reasons.append(f"세션 {checks['sessions']}개: {MIN_SESSIONS}개 미만")
    if checks["candidates"] < MIN_CANDIDATES:
        reasons.append(f"후보 {checks['candidates']}개: {MIN_CANDIDATES}개 미만")
    if not checks["same_direction_every_session"]:
        reasons.append("세션마다 바뀌는 방향이 다름")
    if not checks["leave_one_out_stable"]:
        reasons.append("세션 하나를 빼면 방향이 바뀜")
    if checks["fragile"]:
        reasons.append("숫자를 한 칸 옮기면 방향이 바뀜")
    if checks["concentrated"]:
        reasons.append(f"변화의 {checks['top3_share_of_change']:.0%}가 상위 3종목에 몰림")
    if checks["total_delta"] == 0:
        reasons.append("대상 분 수가 바뀌지 않음")
    return reasons


def compare(
    sessions: Sequence[Mapping[str, Any]],
    live: Rules,
    proposed: Rules,
    nearby: Sequence[Rules] = (),
) -> dict[str, Any]:
    """Line up live and proposed results per session and run the script checks.

    Each session document must come from `flow_simulator.simulate` with both rule sets (and
    `nearby`, the sensitivity neighbours) and per-symbol rows.
    """
    rows: list[dict[str, Any]] = []
    symbol_delta: dict[str, int] = {}
    # Paired: symbols eligible under both rule sets; first eligible time moved by (minutes).
    earlier_by: list[float] = []
    live_outcomes: list[Any] = []
    common_outcomes: list[Any] = []
    admitted_outcomes: list[Any] = []
    dropped_outcomes: list[Any] = []
    admitted: list[str] = []
    dropped: list[str] = []
    for document in sessions:
        a, b = _row(document, live), _row(document, proposed)
        for symbol, run in b["symbols"].items():
            before = a["symbols"].get(symbol, {"eligible_minutes": 0})
            key = f"{document['session_date']} {symbol}"
            symbol_delta[key] = run["eligible_minutes"] - before["eligible_minutes"]
            if run["eligible_minutes"] and not before["eligible_minutes"]:
                admitted.append(key)
                admitted_outcomes.append(run.get("outcome"))
            if before["eligible_minutes"] and not run["eligible_minutes"]:
                dropped.append(key)
                dropped_outcomes.append(before.get("outcome"))
            if before["eligible_minutes"]:
                live_outcomes.append(before.get("outcome"))
            if run["eligible_minutes"] and before["eligible_minutes"]:
                common_outcomes.append(run.get("outcome"))
                moved = _minutes_between(before["first_eligible_utc"], run["first_eligible_utc"])
                if moved is not None:
                    earlier_by.append(moved)
        record = document.get("record", {})
        rows.append(
            {
                "session_date": document["session_date"],
                "candidates": a["candidates"],
                "skipped": len(document.get("skipped", {})),
                "ever_eligible": [a["ever_eligible"], b["ever_eligible"]],
                "eligible_minutes": [a["eligible_minutes"], b["eligible_minutes"]],
                "counted_minutes": a["counted_minutes"],
                "unknown_minutes": [a["unknown_minutes"], b["unknown_minutes"]],
                "median_minutes_to_first_eligible": [
                    a["median_minutes_to_first_eligible"],
                    b["median_minutes_to_first_eligible"],
                ],
                # The minute before the first watch is always there by design (ADR 0055 §2).
                "record_gaps": sum(
                    1 for gap in record.get("gaps", []) if gap.get("reason") != "before_first_watch"
                ),
                "halts_in_record": bool(document.get("halts_in_record")),
            }
        )
    deltas = [r["eligible_minutes"][1] - r["eligible_minutes"][0] for r in rows]
    directions = {_sign(d) for d in deltas}
    total_delta = sum(deltas)
    leave_one_out = [
        {"without": rows[i]["session_date"], "delta": total_delta - deltas[i]}
        for i in range(len(rows))
    ]
    sensitivity = []
    for rules in nearby:
        moved = sum(
            _row(document, rules)["eligible_minutes"] - _row(document, live)["eligible_minutes"]
            for document in sessions
        )
        sensitivity.append({"rules": rules.document(), "delta": moved})
    total = sum(abs(v) for v in symbol_delta.values())
    top = sorted(symbol_delta.items(), key=lambda item: abs(item[1]), reverse=True)[:3]
    top_share = (sum(abs(v) for _, v in top) / total) if total else 0.0
    checks = {
        "sessions": len(rows),
        "enough_sessions": len(rows) >= MIN_SESSIONS,
        "candidates": sum(r["candidates"] for r in rows),
        "same_direction_every_session": len(directions - {0}) <= 1,
        "session_deltas": deltas,
        "top3_symbols": [{"symbol": k, "minutes_delta": v} for k, v in top],
        "top3_share_of_change": round(top_share, 3),
        "concentrated": top_share > CONCENTRATION_SHARE,
        "symbols_admitted": len(admitted),
        "symbols_dropped": len(dropped),
        "sessions_with_record_gaps": sum(1 for r in rows if r["record_gaps"]),
        "sessions_without_halts": sum(1 for r in rows if not r["halts_in_record"]),
        "unknown_minutes": sum(r["unknown_minutes"][0] for r in rows),
        "total_delta": total_delta,
        "leave_one_out": leave_one_out,
        "leave_one_out_stable": len(rows) > 1
        and all(_sign(item["delta"]) == _sign(total_delta) for item in leave_one_out),
        "sensitivity": sensitivity,
        "fragile": any(_sign(item["delta"]) != _sign(total_delta) for item in sensitivity),
        # Each minute is judged from itself and earlier minutes only (flow_simulator.states).
        "lookahead": "none_by_construction",
    }
    reasons = gate(checks)
    return {
        "live": live.document(),
        "proposed": proposed.document(),
        "changed": changed_fields(live, proposed),
        "sessions": rows,
        "checks": checks,
        "gate": {"passed": not reasons, "reasons": reasons},
        "admitted": admitted,
        "dropped": dropped,
        "paired": {
            "symbols": len(earlier_by),
            "first_eligible_earlier": sum(1 for m in earlier_by if m > 0),
            "first_eligible_later": sum(1 for m in earlier_by if m < 0),
            "first_eligible_same": sum(1 for m in earlier_by if m == 0),
            "median_minutes_earlier": None
            if not earlier_by
            else round(statistics.median(earlier_by), 1),
        },
        # After each symbol's first eligible minute: evaluation only, uses later minutes.
        "outcomes": {
            "live": outcome_summary(live_outcomes),
            "proposed_common": outcome_summary(common_outcomes),
            "proposed_admitted": outcome_summary(admitted_outcomes),
            "live_dropped": outcome_summary(dropped_outcomes),
        },
    }


def _minutes_between(live: str | None, proposed: str | None) -> float | None:
    """How many minutes earlier the proposal first made the symbol eligible."""
    if live is None or proposed is None:
        return None
    start = datetime.fromisoformat(live.replace("Z", "+00:00"))
    other = datetime.fromisoformat(proposed.replace("Z", "+00:00"))
    return (start - other).total_seconds() / 60


def _num(value: float | None, unit: str = "%") -> str:
    return "—" if value is None else f"{value:+.2f}{unit}" if unit == "%" else f"{value}{unit}"


def _pair(values: Sequence[Any]) -> str:
    return f"{values[0]} → {values[1]}"


def brief_markdown(proposal: Mapping[str, Any]) -> str:
    """The brief an outside reviewer reads (ai-collab §4 shape), in Korean."""
    comparison = proposal["comparison"]
    checks = comparison["checks"]
    live, proposed = comparison["live"], comparison["proposed"]
    gate_info = comparison["gate"]
    outcomes = comparison["outcomes"]
    paired = comparison["paired"]
    lines = [
        "# 3단계 수급 숫자 변경 제안 — 외부 검토 브리프",
        "",
        "## 목적",
        "",
        "미국 저가 급등주를 하루 안에 고르는 흐름의 3단계(실시간 수급)는 1분봉이 닫힐 때마다 "
        "최근 N봉 중 M봉이 문턱을 넘는지로 매매 대상 여부를 정한다. 아래 제안은 그 숫자를 "
        "바꾸자는 것이다. 지난 세션을 시뮬레이터로 다시 돌린 결과가 근거다. 이 제안이 근거로 "
        "받쳐지는지, 바꾸지 말아야 할 이유가 있는지 검토해 달라. 최종 결정은 사용자가 한다.",
        "",
        "## 규칙(현재 → 제안)",
        "",
        "| 항목 | 현재 | 제안 |",
        "| --- | --- | --- |",
    ]
    for key, label in (
        ("min_dollar_volume", "봉 거래대금 문턱($, (고+저+종)/3 × 거래량)"),
        ("min_volume", "봉 거래량 문턱(주)"),
        ("liquidity", "유동성: 최근 N봉 중 M봉이 두 문턱 모두 넘음(M/N)"),
        ("volatility", "변동성: 최근 N봉 중 |종가−시가|/시가와 호가 수를 넘는 봉(M/N)"),
        ("min_move_percent", "변동성 봉의 최소 움직임(%)"),
        ("min_move_ticks", "변동성 봉의 최소 호가 수"),
    ):
        mark = " **(변경)**" if live[key] != proposed[key] else ""
        lines.append(f"| {label} | {live[key]} | {proposed[key]}{mark} |")
    lines += [
        "",
        "두 조건을 모두 넘어야 '대상'이다. 빈 분은 미달 봉, halt 중 빈 분은 창에서 뺀다. "
        "호가는 $1 이상 $0.01, 미만 $0.0001.",
        "",
        "## 제안 이유(제안자)",
        "",
        str(proposal.get("rationale") or "(적지 않음)"),
        "",
        "## 세션별 결과(현재 → 제안)",
        "",
        "| 세션 | 후보 | 한 번이라도 대상 | 대상 분(센 분 중) | 첫 대상까지 중앙값(분) "
        "| 기록 빈틈 | halt 기록 |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in comparison["sessions"]:
        lines.append(
            f"| {row['session_date']} | {row['candidates']} | {_pair(row['ever_eligible'])} | "
            f"{_pair(row['eligible_minutes'])} ({row['counted_minutes']}) | "
            f"{_pair(row['median_minutes_to_first_eligible'])} | {row['record_gaps']} | "
            f"{'있음' if row['halts_in_record'] else '없음'} |"
        )
    top = ", ".join(f"{t['symbol']} {t['minutes_delta']:+d}분" for t in checks["top3_symbols"])
    lines += [
        "",
        "## 스크립트 점검(LLM 아님)",
        "",
        f"- 세션 수 {checks['sessions']}개(기준 {MIN_SESSIONS}개 이상: "
        f"{'충족' if checks['enough_sessions'] else '미달'}), 후보 합계 {checks['candidates']}.",
        f"- 모든 세션에서 같은 방향으로 바뀌는가: "
        f"{'예' if checks['same_direction_every_session'] else '아니오'} "
        f"(세션별 대상 분 변화 {checks['session_deltas']}).",
        f"- 변화가 몰린 종목 상위 3개: {top or '없음'} — 전체 변화의 "
        f"{checks['top3_share_of_change']:.0%}"
        f"{'(쏠림)' if checks['concentrated'] else ''}.",
        f"- 새로 대상이 된 종목·세션 {checks['symbols_admitted']}개, 대상에서 빠진 것 "
        f"{checks['symbols_dropped']}개.",
        f"- 기록 빈틈이 있는 세션 {checks['sessions_with_record_gaps']}개, halt 기록이 없는 세션 "
        f"{checks['sessions_without_halts']}개, 판정 불가 분 {checks['unknown_minutes']}.",
        "- 세션 하나씩 빼고 본 대상 분 변화: "
        + ", ".join(f"{i['without']} 빼면 {i['delta']:+d}" for i in checks["leave_one_out"])
        + f" — {'방향 유지' if checks['leave_one_out_stable'] else '방향 바뀜'}.",
        "- 숫자를 한 칸 옮긴 변화(민감도): "
        + (
            ", ".join(
                f"{i['rules']['min_dollar_volume']}$·{i['rules']['min_volume']}주·"
                f"{i['rules']['liquidity']}·{i['rules']['volatility']}·"
                f"{i['rules']['min_move_percent']}%·{i['rules']['min_move_ticks']}호가 "
                f"{i['delta']:+d}"
                for i in checks["sensitivity"]
            )
            or "해당 없음"
        )
        + f" — {'방향 바뀜(취약)' if checks['fragile'] else '방향 유지'}.",
        "- 미래 누출: 시뮬레이터는 분마다 그 분과 앞의 분만 쓴다(구조상 없음).",
        "- 관문: "
        + ("통과" if gate_info["passed"] else "미통과 — " + "; ".join(gate_info["reasons"]))
        + ".",
        "",
        "## 결과 지표(평가용, 판정 뒤 자료)",
        "",
        "판정에는 쓰지 않는 값이다. 각 종목이 처음 대상이 된 분의 종가를 기준으로 그 뒤 "
        "봉을 본다. 첫 닿음은 +20%(기본 목표)와 −8%(손절) 중 먼저 닿은 쪽이고, 한 분에 둘 "
        "다 닿으면 손절로 센다. 첫 대상 진입만 보고 다시 들어온 경우는 보지 않는다.",
        "",
        "| 묶음 | 종목·세션 | 30분 뒤 수익률 중앙값 | 30분 최대 상승 | 30분 최대 하락 "
        "| 60분 뒤 | 목표 먼저 / 손절 먼저 / 둘 다 아님 |",
        "| --- | --- | --- | --- | --- | --- | --- |",
        *[
            f"| {label} | {o['symbols']} | {_num(o['median_return_30m'])} | "
            f"{_num(o['median_max_up_30m'])} | {_num(o['median_max_down_30m'])} | "
            f"{_num(o['median_return_60m'])} | {o['first_touch_target']} / "
            f"{o['first_touch_stop']} / {o['first_touch_neither']} |"
            for label, o in (
                ("현재 규칙의 대상", outcomes["live"]),
                ("제안에서도 대상(같은 종목, 제안 기준 진입)", outcomes["proposed_common"]),
                ("제안에서 새로 대상", outcomes["proposed_admitted"]),
                ("제안에서 빠짐", outcomes["live_dropped"]),
            )
        ],
        "",
        f"- 같은 종목끼리 짝지은 첫 대상 시각: {paired['symbols']}개 중 제안이 더 이름 "
        f"{paired['first_eligible_earlier']}, 같음 {paired['first_eligible_same']}, 늦음 "
        f"{paired['first_eligible_later']}(중앙값 {_num(paired['median_minutes_earlier'], '분')} "
        "앞당김).",
        "",
        "## 한계",
        "",
        "- 세션이 끝난 뒤 받은 봉(Alpaca SIP 1분봉)으로 다시 만든 값이다. 그때 실시간 감시가 본 "
        "봉과 다를 수 있다.",
        "- 2단계(재료) 판정은 적용하지 않았다. 기록된 후보를 모두 되돌렸다.",
        "- '대상'이었다는 것은 매수 주문이 나갔다는 뜻이 아니다. 결과 지표는 첫 대상 분 "
        "종가 기준의 가격 움직임일 뿐 체결·수수료·슬리피지를 넣은 매매 결과가 아니다.",
        "- 후보는 처음 보인 시각 뒤의 분만 셌다. 그 앞의 분은 창을 채우는 데만 썼다.",
        "",
        "## 질문",
        "",
        "1. 위 결과가 제안을 받치는가? 표본·쏠림·세션별 방향을 보고 판단해 달라.",
        "2. 제안이 틀렸다면 왜인가? 빠진 반례, 과적합, 미래 누출 가능성, 바꾸지 말아야 할 이유.",
        "3. 결정을 바꾸려면 어떤 증거가 더 필요한가?",
        "",
        "## 출력",
        "",
        "JSON 하나와 짧은 설명:",
        "",
        "```json",
        '{"verdict": "support|oppose|insufficient_evidence", "confidence": "low|medium|high",',
        ' "risks": ["..."], "missing_evidence": ["..."], "would_change_if": "..."}',
        "```",
        "",
        "## 하지 말 것",
        "",
        "- 근거 없이 지지하기. 숫자를 새로 지어내기. 이 브리프 밖의 자료를 사실처럼 인용하기.",
        "",
    ]
    return "\n".join(lines)


def build_proposal(
    data_dir: Path,
    session_dates: Sequence[date],
    proposed: Rules,
    rationale: str,
    fetch_bars: FetchBars,
    find_instrument: FindInstrument,
    get_halts: GetHalts | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    live = Rules()
    if proposed == live:
        raise ValueError("the proposal is the live rules; nothing to compare")
    nearby = neighbors(live, proposed)
    documents = [
        simulate(
            data_dir,
            day,
            [live, proposed, *nearby],
            fetch_bars,
            find_instrument,
            get_halts,
            now=now,
        )
        for day in session_dates
    ]
    created = now or datetime.now(timezone.utc)
    return {
        "kind": "screening_flow_proposal",
        "schema_version": "0.1",
        "version": PROPOSAL_VERSION,
        "created_at_utc": created.astimezone(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z"),
        "rationale": rationale,
        "comparison": (comparison := compare(documents, live, proposed, nearby)),
        # Stopped at the gate: no reviewer is asked (consult #sel-cond-2).
        "review": None
        if comparison["gate"]["passed"]
        else {"verdict": "insufficient_evidence", "by": "script_gate"},
        "decision": "pending_user",
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m services.screening.flow_proposal",
        description="Compare proposed stage 3 numbers with the live ones and write a brief.",
    )
    parser.add_argument("--sessions", required=True, help="comma-separated session dates")
    parser.add_argument("--data-dir", required=True, type=Path)
    parser.add_argument("--propose", required=True, help="e.g. min_dollars=10000,volatility=2/20")
    parser.add_argument("--why", default="", help="the proposer's reason, quoted in the brief")
    parser.add_argument("--out", required=True, type=Path, help="directory for the files")
    parser.add_argument("--api", default="http://127.0.0.1:8765", help="SIW API for bars")
    args = parser.parse_args(argv)
    try:
        proposed = parse_rules(args.propose)
        days = [date.fromisoformat(d.strip()) for d in args.sessions.split(",") if d.strip()]
    except ValueError as exc:
        parser.error(str(exc))
    fetch, find = api_fetchers(args.api)
    proposal = build_proposal(args.data_dir, days, proposed, args.why, fetch, find)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "proposal.json").write_text(
        json.dumps(proposal, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (args.out / "brief.md").write_text(brief_markdown(proposal), encoding="utf-8")
    json.dump(proposal["comparison"]["checks"], sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
