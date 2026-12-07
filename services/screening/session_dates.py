"""Which US sessions have a screening record, newest first (대시보드 451).

A session has a record when one of these holds something for it:

- `condition`: a condition watch (ADR 0051) in this Mac's own record file or in a copy
  pulled from the mini PC (`record_copies`, ADR 0059 §2) overlapping the session window;
- `manual`: a symbol the user added to that session;
- `checks`: a stored check of that session.

Each day also carries a short summary for the day list (디자인-siw-cand-1), read the same
way as `GET /v1/screening/candidates` at the same cutoff (`min(now, post_close)`):

- `candidate_count`: condition symbols and added symbols, each once;
- `stage2_pass_count`: candidates whose stage 2 verdict is `passed` (a candidate without a
  news check passes as unconfirmed, as in the panel); `null` when the day has no news check;
- `gap_count`: record gaps longer than `GAP_SUMMARY_SECONDS`. The designed one-minute wait
  before the first watch and reconnects of a few seconds are left out, and so is the
  not-yet-pulled tail of a mini PC copy while the session still runs, so the mark means
  the record really missed part of the day.

A day whose record cannot be read (a copy being replaced, say) carries no summary rather
than a wrong one. Sessions after today's (New York) are never listed.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from datetime import date, datetime, timedelta
from pathlib import Path

from services.market_data.calendar import NEW_YORK, UsEquityCalendar
from services.screening.candidates import read_condition
from services.screening.material import stage2_by_symbol, stage2_verdict
from services.screening.record_copies import (
    CONDITION_FILE,
    WATCH_RENEW_SECONDS,
    record_files,
)
from services.screening.store import ScreeningStore

SOURCES = ("condition", "manual", "checks")
#: A record gap counts in the day summary only when longer than this.
GAP_SUMMARY_SECONDS = 120


def _parse(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def watch_spans(path: Path, condition_name: str) -> list[tuple[datetime, datetime]]:
    """(start, end) of every watch of the condition in one record file.

    A watch never closed (its process died) is taken to last until its last event or one
    renewal period (32 minutes) after it started, as `record_copies.choose_condition_record`
    does.
    """
    try:
        db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    except sqlite3.Error:
        return []
    try:
        rows = db.execute(
            "SELECT watch_id, started_at_utc, ended_at_utc FROM watches WHERE condition_name = ?",
            (condition_name,),
        ).fetchall()
        # Only a watch never closed needs its last event: one pass over the events.
        open_ids = [row[0] for row in rows if row[2] is None]
        last_events: dict[int, str] = {}
        if open_ids:
            marks = ",".join("?" for _ in open_ids)
            last_events = {
                int(watch_id): str(last)
                for watch_id, last in db.execute(
                    "SELECT watch_id, MAX(received_at_utc) FROM watch_events "
                    f"WHERE watch_id IN ({marks}) GROUP BY watch_id",
                    open_ids,
                ).fetchall()
                if last is not None
            }
    except sqlite3.DatabaseError:
        return []
    finally:
        db.close()
    spans: list[tuple[datetime, datetime]] = []
    for watch_id, started_text, ended_text in rows:
        last_event = last_events.get(int(watch_id))
        try:
            started = _parse(str(started_text))
            if ended_text is not None:
                ended = _parse(str(ended_text))
            else:
                ended = started + timedelta(seconds=WATCH_RENEW_SECONDS)
                if last_event is not None:
                    ended = max(ended, _parse(str(last_event)))
        except ValueError:
            continue
        spans.append((started, max(started, ended)))
    return spans


def condition_dates(
    data_dir: Path,
    condition_name: str,
    calendar: UsEquityCalendar,
) -> set[date]:
    """Sessions whose window (pre-open to post-close) a condition watch overlaps."""
    found: set[date] = set()
    for item in record_files(data_dir, CONDITION_FILE):
        for started, ended in watch_spans(item.path, condition_name):
            # A copy knows nothing after its snapshot.
            if item.snapshot_at_utc is not None:
                ended = min(ended, item.snapshot_at_utc)
                if ended < started:
                    continue
            day = started.astimezone(NEW_YORK).date() - timedelta(days=1)
            last = ended.astimezone(NEW_YORK).date() + timedelta(days=1)
            while day <= last:
                window = calendar.window_for_date(day)
                if (
                    window is not None
                    and started < window.post_close_utc
                    and ended >= window.pre_open_utc
                ):
                    found.add(day)
                day += timedelta(days=1)
    return found


def recorded_sessions(
    data_dir: Path,
    screening: ScreeningStore,
    condition_name: str,
    calendar: UsEquityCalendar,
    latest: date | None,
    limit: int,
    now: datetime | None = None,
) -> list[dict[str, object]]:
    """Sessions with a record, newest first, none after `latest` (today's session).
    With `now`, each day carries its summary (`day_summary`)."""
    by_source: dict[str, Iterable[date]] = {
        "condition": condition_dates(data_dir, condition_name, calendar),
        "manual": screening.manual_dates(),
        "checks": screening.check_dates(),
    }
    days: dict[date, list[str]] = {}
    for source in SOURCES:
        for day in by_source[source]:
            if latest is not None and day > latest:
                continue
            if calendar.window_for_date(day) is None:
                continue
            days.setdefault(day, []).append(source)
    listed = sorted(days, reverse=True)[:limit]
    if now is None:
        return [{"session_date": day.isoformat(), "sources": days[day]} for day in listed]
    return [
        {
            "session_date": day.isoformat(),
            "sources": days[day],
            **day_summary(data_dir, screening, condition_name, calendar, day, now),
        }
        for day in listed
    ]


def day_summary(
    data_dir: Path,
    screening: ScreeningStore,
    condition_name: str,
    calendar: UsEquityCalendar,
    day: date,
    now: datetime,
) -> dict[str, object]:
    """One day's counts for the day list; empty when its record cannot be read."""
    window = calendar.window_for_date(day)
    if window is None:
        return {}
    cutoff = min(now, window.post_close_utc)
    try:
        watched, _ = read_condition(data_dir, window, cutoff, condition_name, now=now)
    except sqlite3.Error:
        return {}
    symbols = {item.symbol for item in watched.symbols}
    symbols.update(symbol for symbol, _ in screening.manual(day))
    verdicts = stage2_by_symbol(screening, day)
    passed = sum(
        1
        for symbol in symbols
        if (verdicts.get(symbol) or stage2_verdict(None))["outcome"] == "passed"
    )
    live = now < window.post_close_utc
    gaps = sum(
        1
        for gap in watched.coverage.gaps
        if (_parse(gap.to_utc) - _parse(gap.from_utc)).total_seconds() > GAP_SUMMARY_SECONDS
        # While the session runs, the tail after a pulled copy's snapshot is only the next
        # pull not being here yet (every few minutes), not a gap in the record.
        and not (live and gap.reason == "not_pulled")
    )
    return {
        "candidate_count": len(symbols),
        "stage2_pass_count": passed if verdicts else None,
        "gap_count": gaps,
    }
