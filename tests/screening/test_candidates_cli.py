"""`scripts/siw-candidates`: read-only candidates by date through the resident API."""

from __future__ import annotations

import json
from typing import Any

import pytest

from services.screening.candidates_cli import (
    EXIT_FAILED,
    EXIT_OK,
    EXIT_USAGE,
    SCHEMA,
    ApiError,
    main,
)

SESSIONS = {
    "kind": "screening_sessions",
    "condition_name": "SIW_당일급등주",
    "latest_session_date": "2026-12-08",
    "created_at_utc": "2026-12-08T10:00:00.000Z",
    "sessions": [
        {
            "session_date": "2026-12-07",
            "sources": ["condition", "checks"],
            "candidate_count": 2,
            "stage2_pass_count": 1,
            "gap_count": 0,
        },
        # A day whose record could not be read has no counts.
        {"session_date": "2026-12-04", "sources": ["manual"]},
    ],
}

CANDIDATES = {
    "kind": "screening_candidates",
    "session_date": "2026-12-07",
    "cutoff_utc": "2026-12-08T01:00:00.000Z",
    "selection_noon_utc": "2026-12-07T17:00:00.000Z",
    "condition_name": "SIW_당일급등주",
    "recorded": True,
    "record_source": {"origin": "pulled", "device": "mini-pc", "age_seconds": 120},
    "watch_coverage": {
        "watches": 3,
        "interrupted": 0,
        "open_now": False,
        "gaps": [],
        "first_started_utc": "x",
    },
    "candidates": [
        {
            "symbol": "TWG",
            "sources": ["condition"],
            "first_seen_utc": "2026-12-07T09:01:00.000Z",
            "first_seen_how": "first_list",
            "in_list": True,
            "enter_count": 0,
            "seconds_in_list": 300.0,
            "kiwoom_exchange": "ND",
            "listing": {"instrument": {"instrument_id": "us:twg:xnas:2026"}},
            "checks": {"news": {"status": "material", "result": {"big": "x" * 50}}},
            "stage2": {"outcome": "passed", "material": "rationale", "strategy": "normal"},
            "stage4": {"state": "done", "dilution": {"securities": []}},
        },
        {
            "symbol": "ABC",
            "sources": ["manual"],
            "first_seen_utc": "2026-12-07T15:00:00.000Z",
            "first_seen_how": "manual",
            "in_list": None,
            "listing": None,
            "checks": {},
            "stage2": {"outcome": "excluded_today"},
            "stage4": {"state": "skipped"},
        },
    ],
}


class FakeApi:
    def __init__(self, error: ApiError | None = None) -> None:
        self.paths: list[str] = []
        self.error = error

    def __call__(self, path: str) -> dict[str, Any]:
        self.paths.append(path)
        if self.error is not None:
            raise self.error
        return SESSIONS if path.startswith("/v1/screening/sessions") else CANDIDATES


def run(argv: list[str], api: FakeApi, capsys: pytest.CaptureFixture[str]) -> tuple[int, Any]:
    code = main(argv, fetch=api)
    out = capsys.readouterr().out
    return code, (json.loads(out) if out else None)


def test_days_lists_sessions_with_null_for_unread_counts(capsys):
    api = FakeApi()
    code, document = run(["days", "--limit", "5"], api, capsys)
    assert code == EXIT_OK
    assert api.paths == ["/v1/screening/sessions?limit=5"]
    assert document["schema"] == SCHEMA
    assert document["latest_session_date"] == "2026-12-08"
    assert document["days"][0]["candidate_count"] == 2
    assert document["days"][1] == {
        "session_date": "2026-12-04",
        "sources": ["manual"],
        "candidate_count": None,
        "stage2_pass_count": None,
        "gap_count": None,
    }


def test_day_is_compact_and_leaves_out_check_results(capsys):
    api = FakeApi()
    code, document = run(
        ["day", "--date", "2026-12-07", "--as-of", "2026-12-07T17:00:00Z"], api, capsys
    )
    assert code == EXIT_OK
    assert api.paths == [
        "/v1/screening/candidates?session_date=2026-12-07&as_of=2026-12-07T17%3A00%3A00%2B00%3A00"
    ]
    assert document["kind"] == "day"
    assert document["candidate_count"] == 2
    assert document["stage2_pass_count"] == 1
    assert document["record_source"] == {
        "origin": "pulled",
        "device": "mini-pc",
        "age_seconds": 120,
    }
    first, second = document["candidates"]
    assert first["instrument_id"] == "us:twg:xnas:2026"
    assert first["checks"] == {"news": "material"}
    assert first["stage4_state"] == "done"
    assert "result" not in json.dumps(first)
    assert second["instrument_id"] is None
    assert second["stage2"]["outcome"] == "excluded_today"


def test_day_full_keeps_the_api_document(capsys):
    api = FakeApi()
    code, document = run(["day", "--full"], api, capsys)
    assert code == EXIT_OK
    assert api.paths == ["/v1/screening/candidates"]
    assert document["kind"] == "day_full"
    assert document["document"] == CANDIDATES


def test_a_day_without_a_session_is_a_usage_error(capsys):
    api = FakeApi(ApiError(422, "not_a_session", "that date has no US session"))
    code = main(["day", "--date", "2026-12-06"], fetch=api)
    captured = capsys.readouterr()
    assert code == EXIT_USAGE
    assert captured.out == ""
    assert "not_a_session" in captured.err


def test_an_unreachable_api_fails(capsys):
    api = FakeApi(ApiError(None, "api_unreachable", "connection refused"))
    code, _ = run(["days"], api, capsys)
    assert code == EXIT_FAILED


def test_as_of_without_a_zone_is_refused(capsys):
    with pytest.raises(SystemExit) as stopped:
        main(["day", "--as-of", "2026-12-07T12:00:00"], fetch=FakeApi())
    assert stopped.value.code == EXIT_USAGE
