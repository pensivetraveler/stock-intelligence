"""Which US sessions have a screening record, newest first (대시보드 451).

A session has a record when one of these holds something for it:

- `condition`: a condition watch (ADR 0051) in this Mac's own record file or in a copy
  pulled from the mini PC (`record_copies`, ADR 0059 §2) overlapping the session window;
- `manual`: a symbol the user added to that session;
- `checks`: a stored check of that session.

Only listing which days exist; what each day holds is read by `GET /v1/screening/candidates`
with its own cutoff. Sessions after today's (New York) are never listed.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from datetime import date, datetime, timedelta
from pathlib import Path

from services.market_data.calendar import NEW_YORK, UsEquityCalendar
from services.screening.record_copies import (
    CONDITION_FILE,
    WATCH_RENEW_SECONDS,
    record_files,
)
from services.screening.store import ScreeningStore

SOURCES = ("condition", "manual", "checks")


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
) -> list[dict[str, object]]:
    """Sessions with a record, newest first, none after `latest` (today's session)."""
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
    return [
        {"session_date": day.isoformat(), "sources": days[day]}
        for day in sorted(days, reverse=True)[:limit]
    ]
