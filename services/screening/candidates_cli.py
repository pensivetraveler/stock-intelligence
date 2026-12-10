"""Read-only candidates by date for other local tools such as Codex (ADR 0067).

`python -m services.screening.candidates_cli days [--limit N]`
`python -m services.screening.candidates_cli day [--date YYYY-MM-DD] [--as-of ISO] [--full]`

It asks the resident SIW API (`SIW_API_URL`, default http://127.0.0.1:8765) with GET only:
`/v1/screening/sessions` and `/v1/screening/candidates`. Nothing is stored, no check is run
and no order or account path is touched. One JSON document goes to stdout.

Exit codes: 0 answered, 2 usage (including a date with no US session), 5 the API could not
be read. The reason goes to stderr.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from datetime import date, datetime
from typing import Any

SCHEMA = "siw_candidates/0.1"
DEFAULT_API_URL = "http://127.0.0.1:8765"
#: Reading a long-past day or many summaries can take a while on a busy Mac.
TIMEOUT_SECONDS = 120.0

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_FAILED = 5


class ApiError(Exception):
    """The API answered with an error envelope (or could not be reached)."""

    def __init__(self, status: int | None, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.status = status
        self.code = code
        self.message = message


Fetch = Callable[[str], dict[str, Any]]


def http_fetch(base_url: str) -> Fetch:
    """A GET-only reader of the SIW API at `base_url`."""

    def fetch(path: str) -> dict[str, Any]:
        request = urllib.request.Request(
            base_url.rstrip("/") + path, headers={"Accept": "application/json"}, method="GET"
        )
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                found: dict[str, Any] = json.loads(response.read().decode("utf-8"))
                return found
        except urllib.error.HTTPError as failed:
            try:
                error = json.loads(failed.read().decode("utf-8")).get("error", {})
            except (ValueError, AttributeError):
                error = {}
            raise ApiError(
                failed.code,
                str(error.get("code") or "http_error"),
                str(error.get("message") or failed.reason),
            ) from failed
        except (urllib.error.URLError, TimeoutError, OSError) as failed:
            raise ApiError(None, "api_unreachable", f"{base_url}: {failed}") from failed

    return fetch


def days_document(fetch: Fetch, limit: int | None) -> dict[str, Any]:
    """Sessions with a screening record, newest first, with each day's summary counts."""
    query = "" if limit is None else "?" + urllib.parse.urlencode({"limit": limit})
    found = fetch(f"/v1/screening/sessions{query}")
    return {
        "schema": SCHEMA,
        "kind": "days",
        "condition_name": found.get("condition_name"),
        "latest_session_date": found.get("latest_session_date"),
        "created_at_utc": found.get("created_at_utc"),
        "days": [
            {
                "session_date": item["session_date"],
                "sources": item.get("sources", []),
                # Missing when the API could not read that day's record: null, never 0.
                "candidate_count": item.get("candidate_count"),
                "stage2_pass_count": item.get("stage2_pass_count"),
                "gap_count": item.get("gap_count"),
            }
            for item in found.get("sessions", [])
        ],
    }


def _check_status(check: Any) -> str | None:
    return check.get("status") if isinstance(check, dict) else None


def compact_candidate(row: dict[str, Any]) -> dict[str, Any]:
    """One candidate without the bulky check results: what a reader needs to pick it up."""
    stage2 = row.get("stage2") or {}
    stage4 = row.get("stage4") or {}
    listing = row.get("listing") or {}
    instrument = listing.get("instrument") or {}
    return {
        "symbol": row["symbol"],
        "sources": row.get("sources", []),
        "first_seen_utc": row.get("first_seen_utc"),
        "first_seen_how": row.get("first_seen_how"),
        "in_list": row.get("in_list"),
        "enter_count": row.get("enter_count"),
        "seconds_in_list": row.get("seconds_in_list"),
        "kiwoom_exchange": row.get("kiwoom_exchange"),
        "instrument_id": instrument.get("instrument_id"),
        "stage2": {
            "outcome": stage2.get("outcome"),
            "material": stage2.get("material"),
            "strategy": stage2.get("strategy"),
            "reason": stage2.get("reason"),
        },
        "stage4_state": stage4.get("state"),
        "checks": {
            name: _check_status(check) for name, check in sorted((row.get("checks") or {}).items())
        },
    }


def day_document(
    fetch: Fetch, session_date: date | None, as_of: datetime | None, full: bool
) -> dict[str, Any]:
    """One session's candidates as the 날짜별 후보 screen shows them (cut at its post-close)."""
    params: dict[str, str] = {}
    if session_date is not None:
        params["session_date"] = session_date.isoformat()
    if as_of is not None:
        params["as_of"] = as_of.isoformat()
    query = "?" + urllib.parse.urlencode(params) if params else ""
    found = fetch(f"/v1/screening/candidates{query}")
    if full:
        return {"schema": SCHEMA, "kind": "day_full", "document": found}
    coverage = found.get("watch_coverage") or {}
    source = found.get("record_source") or {}
    candidates = [compact_candidate(row) for row in found.get("candidates", [])]
    return {
        "schema": SCHEMA,
        "kind": "day",
        "session_date": found.get("session_date"),
        "cutoff_utc": found.get("cutoff_utc"),
        "selection_noon_utc": found.get("selection_noon_utc"),
        "condition_name": found.get("condition_name"),
        "recorded": found.get("recorded"),
        "record_source": {
            "origin": source.get("origin"),
            "device": source.get("device"),
            "age_seconds": source.get("age_seconds"),
        },
        "watch_coverage": {
            "watches": coverage.get("watches"),
            "interrupted": coverage.get("interrupted"),
            "open_now": coverage.get("open_now"),
            "gaps": coverage.get("gaps", []),
        },
        "candidate_count": len(candidates),
        "stage2_pass_count": sum(1 for c in candidates if c["stage2"]["outcome"] == "passed"),
        "candidates": candidates,
    }


def _as_of(text: str) -> datetime:
    value = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if value.utcoffset() is None:
        raise argparse.ArgumentTypeError("as_of needs a time zone, such as 2026-12-04T17:00:00Z")
    return value


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="siw-candidates",
        description="Read SIW's 오늘의 후보 by date (read only, through the resident API).",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    days = commands.add_parser("days", help="sessions with a record and their summary counts")
    days.add_argument("--limit", type=int, default=None, help="how many days (API caps it)")
    day = commands.add_parser("day", help="one session's candidates")
    day.add_argument(
        "--date", type=date.fromisoformat, default=None, help="YYYY-MM-DD (default: today)"
    )
    day.add_argument(
        "--as-of", type=_as_of, default=None, help="cut the record earlier, ISO time with zone"
    )
    day.add_argument(
        "--full", action="store_true", help="the API's whole document, check results included"
    )
    return parser


def main(argv: list[str] | None = None, fetch: Fetch | None = None) -> int:
    args = _parser().parse_args(argv)
    reader = fetch or http_fetch(os.getenv("SIW_API_URL") or DEFAULT_API_URL)
    try:
        if args.command == "days":
            if args.limit is not None and args.limit < 1:
                print("--limit must be 1 or more", file=sys.stderr)
                return EXIT_USAGE
            document = days_document(reader, args.limit)
        else:
            document = day_document(reader, args.date, args.as_of, args.full)
    except ApiError as failed:
        print(f"siw-candidates: {failed}", file=sys.stderr)
        # 4xx is the question (a weekend, a holiday, a bad value); the rest is reading.
        if failed.status is not None and 400 <= failed.status < 500:
            return EXIT_USAGE
        return EXIT_FAILED
    json.dump(document, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
