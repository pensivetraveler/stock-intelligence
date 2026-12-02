"""Outside review of a stage 3 number-change proposal (ADR 0057, mondash #135).

Route, as assigned with the Local AI Gateway session ([회신 #sel-cond-2]) and confirmed by
the user on 2026-12-02:

1. A proposal that did not pass the script gate (`flow_proposal.gate`) is not sent: its
   review is `insufficient_evidence` by the script.
2. Otherwise the brief goes to Codex through ai-collab `scripts/audit.sh` with the review
   schema (`AUDIT_TARGET=general`, no target files: the brief is all it reads).
3. If audit.sh ends with anything but 0 (1 or 3 failed, 4 quota, 8 policy sends it
   elsewhere), the same brief goes to OpenRouter `google/gemini-4-argon` through the Local
   AI Gateway (`openrouter chat --key bulk`, data class private, strict JSON schema).
4. If both fail the review is recorded as not received; the user's decision is not blocked.

The answer is advice to the user. It never changes the live numbers.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from services.screening.flow_proposal import brief_markdown

REVIEW_VERSION = "flow-review-1"
FALLBACK_MODEL = "google/gemini-4-argon"
FALLBACK_MAX_TOKENS = 8000
DEFAULT_AUDIT_SCRIPT = Path.home() / "Programming/Projects-AI/ai-collab/scripts/audit.sh"
DEFAULT_GATEWAY_DIR = Path.home() / "Programming/Projects-AI/local-ai-gateway"

REVIEW_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "verdict",
        "confidence",
        "risks",
        "missing_evidence",
        "would_change_if",
        "explanation",
    ],
    "properties": {
        "verdict": {"type": "string", "enum": ["support", "oppose", "insufficient_evidence"]},
        "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
        "risks": {"type": "array", "items": {"type": "string"}},
        "missing_evidence": {"type": "array", "items": {"type": "string"}},
        "would_change_if": {"type": "string"},
        "explanation": {"type": "string"},
    },
}

REVIEWER_INSTRUCTIONS = (
    "너는 독립 검토자다. 아래 브리프만 근거로 판단하고, 저장소나 다른 파일은 읽지 않는다. "
    "제안을 지지하기 전에 반례·표본 부족·미래 누출·쏠림·바꾸지 말 이유를 먼저 찾는다. "
    "답은 주어진 JSON 스키마 하나로만 한다. 설명(explanation)은 한국어로 짧게 쓴다.\n\n"
)


@dataclass(frozen=True)
class CallResult:
    code: int
    stdout: str
    stderr: str


Runner = Callable[[list[str], str | None, Mapping[str, str]], CallResult]


def run_command(argv: list[str], stdin: str | None, env: Mapping[str, str]) -> CallResult:
    done = subprocess.run(  # noqa: S603 - fixed argv, no shell
        argv,
        input=stdin,
        capture_output=True,
        text=True,
        env={**os.environ, **env},
        timeout=1800,
        check=False,
    )
    return CallResult(done.returncode, done.stdout, done.stderr)


def _valid(answer: Any) -> bool:
    if not isinstance(answer, dict) or set(answer) != set(REVIEW_SCHEMA["required"]):
        return False
    props = REVIEW_SCHEMA["properties"]
    return (
        answer["verdict"] in props["verdict"]["enum"]
        and answer["confidence"] in props["confidence"]["enum"]
        and all(isinstance(x, str) for x in answer["risks"])
        and all(isinstance(x, str) for x in answer["missing_evidence"])
        and isinstance(answer["would_change_if"], str)
        and isinstance(answer["explanation"], str)
    )


def _parse(text: str) -> dict[str, Any] | None:
    try:
        answer = json.loads(text)
    except ValueError:
        return None
    return answer if _valid(answer) else None


def _ask_codex(
    brief: str, audit_script: Path, runner: Runner, work: Path
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    brief_file = work / "review-brief.md"
    schema_file = work / "review-schema.json"
    brief_file.write_text(REVIEWER_INSTRUCTIONS + brief, encoding="utf-8")
    schema_file.write_text(json.dumps(REVIEW_SCHEMA, ensure_ascii=False), encoding="utf-8")
    result = runner(
        [str(audit_script), str(brief_file), str(schema_file)], None, {"AUDIT_TARGET": "general"}
    )
    attempt = {"route": "codex_audit", "exit_code": result.code, "stderr": result.stderr[-600:]}
    if result.code != 0:
        return None, attempt
    answer = _parse(result.stdout.strip())
    if answer is None:
        attempt["error"] = "answer does not match the review schema"
    return answer, attempt


def _ask_argon(
    brief: str, gateway_dir: Path, runner: Runner
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    request = {
        "model": FALLBACK_MODEL,
        "max_tokens": FALLBACK_MAX_TOKENS,
        "messages": [{"role": "user", "content": REVIEWER_INSTRUCTIONS + brief}],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "flow_review", "strict": True, "schema": REVIEW_SCHEMA},
        },
        "provider": {"data_collection": "deny"},
    }
    argv = [
        "npm",
        "--prefix",
        str(gateway_dir),
        "run",
        "-s",
        "local-ai-gateway",
        "--",
        "openrouter",
        "chat",
        "--key",
        "bulk",
        "--timeout",
        "900",
    ]
    result = runner(argv, json.dumps(request, ensure_ascii=False), {})
    attempt = {
        "route": "openrouter_argon",
        "exit_code": result.code,
        "stderr": result.stderr[-600:],
    }
    if result.code != 0:
        return None, attempt
    try:
        content = json.loads(result.stdout)["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError):
        content = result.stdout
    answer = _parse(str(content).strip())
    if answer is None:
        attempt["error"] = "answer does not match the review schema"
    return answer, attempt


def review(
    proposal: Mapping[str, Any],
    *,
    runner: Runner = run_command,
    audit_script: Path = DEFAULT_AUDIT_SCRIPT,
    gateway_dir: Path = DEFAULT_GATEWAY_DIR,
    skip_gate: bool = False,
    routes: tuple[str, ...] = ("codex_audit", "openrouter_argon"),
    now: datetime | None = None,
) -> dict[str, Any]:
    """The review record for `proposal` (not written anywhere; the caller keeps it).

    `skip_gate` is for the reviewer pilot only: planted-flaw proposals must reach the
    reviewer even when the script would have stopped them.
    """
    created = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    stamp = created.isoformat(timespec="seconds").replace("+00:00", "Z")
    brief = brief_markdown(proposal)
    record: dict[str, Any] = {
        "version": REVIEW_VERSION,
        "reviewed_at_utc": stamp,
        "brief_sha256": hashlib.sha256(brief.encode("utf-8")).hexdigest(),
        "label": "INFERENCE",
        "advice_only": True,
        "attempts": [],
    }
    gate = proposal["comparison"]["gate"]
    if not gate["passed"] and not skip_gate:
        record.update(
            {
                "by": "script_gate",
                "answer": {
                    "verdict": "insufficient_evidence",
                    "confidence": "high",
                    "risks": [],
                    "missing_evidence": list(gate["reasons"]),
                    "would_change_if": "관문 이유가 모두 풀릴 때",
                    "explanation": "스크립트 관문을 넘지 못해 검토자에게 보내지 않았다.",
                },
            }
        )
        return record
    with tempfile.TemporaryDirectory(prefix="siw-flow-review-") as tmp:
        for route in routes:
            if route == "codex_audit":
                answer, attempt = _ask_codex(brief, audit_script, runner, Path(tmp))
            elif route == "openrouter_argon":
                answer, attempt = _ask_argon(brief, gateway_dir, runner)
            else:
                raise ValueError(f"unknown route {route!r}")
            record["attempts"].append(attempt)
            if answer is not None:
                record.update({"by": route, "answer": answer})
                return record
    record.update(
        {"by": None, "answer": None, "note": "검토 받지 못함 — 사용자 결정은 막지 않는다"}
    )
    return record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m services.screening.flow_review",
        description="Send a stage 3 proposal's brief to the outside reviewer and keep the answer.",
    )
    parser.add_argument("--proposal-dir", required=True, type=Path)
    parser.add_argument("--audit-script", type=Path, default=DEFAULT_AUDIT_SCRIPT)
    parser.add_argument("--gateway-dir", type=Path, default=DEFAULT_GATEWAY_DIR)
    parser.add_argument(
        "--route",
        choices=["auto", "codex_audit", "openrouter_argon"],
        default="auto",
        help="auto: Codex first, argon if Codex fails",
    )
    parser.add_argument("--skip-gate", action="store_true", help="pilot only")
    args = parser.parse_args(argv)
    path = args.proposal_dir / "proposal.json"
    proposal = json.loads(path.read_text(encoding="utf-8"))
    routes = ("codex_audit", "openrouter_argon") if args.route == "auto" else (args.route,)
    record = review(
        proposal,
        audit_script=args.audit_script,
        gateway_dir=args.gateway_dir,
        skip_gate=args.skip_gate,
        routes=routes,
    )
    name = "review.json" if args.route == "auto" else f"review-{args.route}.json"
    (args.proposal_dir / name).write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    if args.route == "auto":
        proposal["review"] = record
        path.write_text(json.dumps(proposal, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    json.dump(
        {"by": record.get("by"), "answer": record.get("answer")},
        sys.stdout,
        ensure_ascii=False,
        indent=2,
    )
    sys.stdout.write("\n")
    return 0 if record.get("answer") else 1


if __name__ == "__main__":
    raise SystemExit(main())
