"""When each canonical 1m bar reached this machine, and which version of it (ADR 0070).

`CachedMarketDataProvider` asks the source only when the market store cannot answer. Every
such request for `alpaca-sip` 1m bars is recorded in `bar_receipts.sqlite3` beside the store:

- `requests`: what was asked, by which job (`origin`), and when.
- `responses`: each HTTP answer: when its whole body had arrived and the body's SHA-256.
- `outcomes`: `verified` (the contract check passed), `stored` (the store committed) or
  `failed`. A request with neither `stored` nor `failed` was cut off: its outcome is unknown.
- `bars`: one row per new version of a minute, with its OHLCV and fingerprint. A minute sent
  again unchanged gets no row; `outcomes.unchanged_runs` of that request names it.

Rows are only added; the tables refuse UPDATE and DELETE. Nothing is filled in for bars
received before the ledger existed. What cannot be shown is `unknown`, never `live`. Only the
origins in `LIVE_ORIGINS` can be `live`; the fill jobs never are, however soon they ask.

A bar's `received_*` in `bar_arrivals` is when the last successful page of its request had
fully arrived: an upper bound, since its own page may have come earlier (see `responses`).

Recording never stops or changes the collection: the first error ends the recording of that
request (`BarReceipt.error`) and is logged once per request.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import sqlite3
import time
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import uuid4

from services.market_data.calendar import UsEquityCalendar
from services.market_data.provider import BarsQuery, BarsResult

LOG = logging.getLogger("siw.bar_receipts")
LEDGER_FILE = "bar_receipts.sqlite3"
SCHEMA_VERSION = 1
SOURCES = frozenset({"alpaca-sip"})
# A first receipt this long after the bar could be published at all is not live.
LIVE_LIMIT_SECONDS = 120
# Who asks decides what a prompt first receipt means; an origin in neither set is `unknown`.
LIVE_ORIGINS = frozenset({"api"})
BACKFILL_ORIGINS = frozenset({"backfill", "fill-candidates"})
# UTC moving further than this against the monotonic clock during one request is a clock step
# or a sleep: the arrival time cannot be trusted to call the bar live.
STEP_TOLERANCE_NS = 50_000_000
# Other writers hold the ledger for milliseconds; a longer wait would delay a chart.
LOCK_TIMEOUT_SECONDS = 1.0
TABLES = ("ledger", "requests", "responses", "outcomes", "bars")
# Monotonic readings compare only within one process run.
PROCESS_RUN_ID = str(uuid4())

Reading = tuple[int, int]  # (UTC ns, monotonic ns)
CachedRange = tuple[str, str, str | None]  # requested start, end and point-in-time cutoff

SCHEMA = """
CREATE TABLE IF NOT EXISTS ledger (
    schema_version INTEGER PRIMARY KEY,
    created_utc_ns INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS requests (
    request_id TEXT PRIMARY KEY,
    previous_request_id TEXT,
    process_run_id TEXT NOT NULL,
    pid INTEGER NOT NULL,
    origin TEXT NOT NULL,
    source_id TEXT NOT NULL,
    instrument_id TEXT NOT NULL,
    timeframe TEXT NOT NULL,
    start_utc TEXT NOT NULL,
    end_utc TEXT NOT NULL,
    as_of_utc TEXT,
    requested_utc_ns INTEGER NOT NULL,
    requested_mono_ns INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS requests_by_range
    ON requests (source_id, instrument_id, start_utc, end_utc);
CREATE TABLE IF NOT EXISTS responses (
    request_id TEXT NOT NULL REFERENCES requests (request_id),
    response_no INTEGER NOT NULL,
    params_json TEXT NOT NULL,
    sent_utc_ns INTEGER NOT NULL,
    sent_mono_ns INTEGER NOT NULL,
    received_utc_ns INTEGER,
    received_mono_ns INTEGER,
    http_status INTEGER,
    body_bytes INTEGER,
    body_sha256 TEXT,
    error_type TEXT,
    PRIMARY KEY (request_id, response_no)
);
CREATE TABLE IF NOT EXISTS outcomes (
    request_id TEXT NOT NULL REFERENCES requests (request_id),
    outcome TEXT NOT NULL CHECK (outcome IN ('verified', 'stored', 'failed')),
    utc_ns INTEGER NOT NULL,
    mono_ns INTEGER NOT NULL,
    dataset_revision TEXT,
    bar_count INTEGER,
    bars_sha256 TEXT,
    mode_counts TEXT,
    unchanged_runs TEXT,
    coverage_key TEXT,
    parquet_paths TEXT,
    failed_stage TEXT,
    error_type TEXT,
    PRIMARY KEY (request_id, outcome)
);
CREATE TABLE IF NOT EXISTS bars (
    version_id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id TEXT NOT NULL REFERENCES requests (request_id),
    source_id TEXT NOT NULL,
    instrument_id TEXT NOT NULL,
    interval_start_utc TEXT NOT NULL,
    version_no INTEGER NOT NULL,
    previous_version_id INTEGER,
    change TEXT NOT NULL CHECK (
        change IN ('first', 'changed', 'finalized', 'withdrawn', 'same_not_stored_before')
    ),
    mode TEXT NOT NULL CHECK (mode IN ('live', 'backfill', 'refetch', 'unknown')),
    mode_reason TEXT NOT NULL,
    bar_sha256 TEXT,
    open TEXT,
    high TEXT,
    low TEXT,
    close TEXT,
    volume TEXT,
    is_final INTEGER,
    UNIQUE (source_id, instrument_id, interval_start_utc, version_no)
);
CREATE INDEX IF NOT EXISTS bars_by_request ON bars (request_id);
CREATE VIEW IF NOT EXISTS bar_arrivals AS
SELECT
    b.*,
    q.origin,
    q.process_run_id,
    q.requested_utc_ns,
    r.received_utc_ns,
    r.received_mono_ns,
    r.body_sha256,
    v.utc_ns AS verified_utc_ns,
    v.mono_ns AS verified_mono_ns,
    v.dataset_revision,
    s.utc_ns AS stored_utc_ns,
    s.mono_ns AS stored_mono_ns,
    s.utc_ns IS NOT NULL AND f.request_id IS NULL AS usable
FROM bars b
JOIN requests q ON q.request_id = b.request_id
LEFT JOIN responses r ON r.request_id = b.request_id AND r.response_no = (
    SELECT MAX(response_no) FROM responses
    WHERE request_id = b.request_id AND http_status BETWEEN 200 AND 299
)
LEFT JOIN outcomes v ON v.request_id = b.request_id AND v.outcome = 'verified'
LEFT JOIN outcomes s ON s.request_id = b.request_id AND s.outcome = 'stored'
LEFT JOIN outcomes f ON f.request_id = b.request_id AND f.outcome = 'failed';
"""
APPEND_ONLY = "".join(
    f"CREATE TRIGGER IF NOT EXISTS {table}_no_{verb.lower()} BEFORE {verb} ON {table} "
    f"BEGIN SELECT RAISE(ABORT, 'bar receipts are append-only'); END;\n"
    for table in TABLES
    for verb in ("UPDATE", "DELETE")
)


def read_clock() -> Reading:
    """This machine's UTC and monotonic clocks, read together."""
    return time.time_ns(), time.monotonic_ns()


def _text(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _moment(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _ns(value: datetime) -> int:
    return int(value.timestamp()) * 1_000_000_000


def _json(value: object) -> str:
    return json.dumps(value, separators=(",", ":"), sort_keys=True)


def _number(value: str) -> str:
    """One spelling per number: 450.10 and 450.1 are the same price."""
    number = Decimal(value)
    return "0" if number == 0 else format(number.normalize(), "f")


def bar_fingerprint(source_id: str, instrument_id: str, bar: Mapping[str, Any]) -> str:
    """SHA-256 of a bar's source, instrument, start and OHLCV (sorted compact JSON)."""
    identity = {
        "source_id": source_id,
        "instrument_id": instrument_id,
        "interval_start_utc": bar["interval_start_utc"],
        **{key: _number(bar[key]) for key in ("open", "high", "low", "close", "volume")},
    }
    return hashlib.sha256(_json(identity).encode()).hexdigest()


def _runs(offsets: Iterable[int]) -> list[list[int]]:
    """[first minute, how many in a row] for ascending minute offsets."""
    runs: list[list[int]] = []
    for offset in offsets:
        if runs and offset == runs[-1][0] + runs[-1][1]:
            runs[-1][1] += 1
        else:
            runs.append([offset, 1])
    return runs


def _merged(ranges: Iterable[tuple[str, str]]) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for start, end in sorted(ranges):
        if found and start <= found[-1][1]:
            found[-1] = (found[-1][0], max(found[-1][1], end))
        else:
            found.append((start, end))
    return found


def _within(moment: str, ranges: Sequence[tuple[str, str]]) -> bool:
    return any(start <= moment < end for start, end in ranges)


class BarReceipt:
    """The record of one request to the source. No method raises."""

    def __init__(
        self,
        path: Path,
        query: BarsQuery,
        source_id: str,
        origin: str,
        cached_ranges: Callable[[], Sequence[CachedRange]],
    ) -> None:
        self.request_id = str(uuid4())
        self.error: str | None = None
        self.stage = "fetch"
        self._query = query
        self._origin = origin
        self._source_id = source_id
        self._range = (_text(query.start_utc), _text(query.end_utc))
        self._as_of = None if query.as_of_utc is None else _text(query.as_of_utc)
        self._responses = 0
        self._received: Reading | None = None
        self._requested: Reading = (0, 0)
        self._cached: Sequence[CachedRange] = ()
        self._db: sqlite3.Connection | None = None
        with self._guard():
            # Read before the fetch: afterwards the store also holds this request's range.
            self._cached = cached_ranges()
            self._db = self._open(path)
            self._requested = read_clock()
            self._begin(origin)

    @contextmanager
    def _guard(self) -> Iterator[None]:
        try:
            yield
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"[:300]
            LOG.warning("bar receipt %s not recorded: %s", self.request_id, self.error)

    def _open(self, path: Path) -> sqlite3.Connection:
        db = sqlite3.connect(path, isolation_level=None, timeout=LOCK_TIMEOUT_SECONDS)
        try:
            db.row_factory = sqlite3.Row
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, SCHEMA_VERSION):
                raise ValueError(f"unknown bar receipt schema {version}")
            if version == 0:
                db.execute("PRAGMA journal_mode = WAL")
                db.executescript(
                    f"BEGIN IMMEDIATE;\n{SCHEMA}{APPEND_ONLY}"
                    f"INSERT OR IGNORE INTO ledger VALUES ({SCHEMA_VERSION}, {read_clock()[0]});\n"
                    f"PRAGMA user_version = {SCHEMA_VERSION};\nCOMMIT;"
                )
            # After a power loss the newest rows may be gone; their bars then read `unknown`.
            db.execute("PRAGMA synchronous = NORMAL")
        except BaseException:
            db.close()
            raise
        return db

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        assert self._db is not None
        self._db.execute("BEGIN IMMEDIATE")
        try:
            yield self._db
            self._db.execute("COMMIT")
        except BaseException:
            if self._db.in_transaction:
                self._db.execute("ROLLBACK")
            raise

    def _begin(self, origin: str) -> None:
        query = self._query
        key = (self._source_id, query.instrument_id, *self._range)
        with self._transaction() as db:
            previous = db.execute(
                "SELECT request_id FROM requests WHERE source_id = ? AND instrument_id = ? "
                "AND start_utc = ? AND end_utc = ? AND as_of_utc IS ? "
                "ORDER BY requested_utc_ns DESC, rowid DESC LIMIT 1",
                (*key, self._as_of),
            ).fetchone()
            db.execute(
                "INSERT INTO requests VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    self.request_id,
                    None if previous is None else previous["request_id"],
                    PROCESS_RUN_ID,
                    os.getpid(),
                    origin,
                    self._source_id,
                    query.instrument_id,
                    query.timeframe,
                    *self._range,
                    self._as_of,
                    *self._requested,
                ),
            )

    def response(
        self,
        params: Mapping[str, Any],
        sent: Reading,
        received: Reading | None,
        status: int | None,
        body: bytes | None,
        error_type: str | None,
    ) -> None:
        """One HTTP answer, or why there was none. `params` never hold credentials."""
        if self.error is not None:
            return
        with self._guard():
            self._responses += 1
            with self._transaction() as db:
                db.execute(
                    "INSERT INTO responses VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        self.request_id,
                        self._responses,
                        _json(dict(params)),
                        *sent,
                        *(received or (None, None)),
                        status,
                        None if body is None else len(body),
                        None if body is None else hashlib.sha256(body).hexdigest(),
                        error_type,
                    ),
                )
            if received is not None and status is not None and 200 <= status < 300:
                self._received = received  # the last page's: an upper bound for every bar

    def verified(self, result: BarsResult) -> None:
        """The source's answer passed the contract check; record its new bar versions."""
        self.stage = "store"
        if self.error is not None:
            return
        with self._guard():
            at = read_clock()
            with self._transaction() as db:
                self._add_bars(db, result, at)

    def _add_bars(self, db: sqlite3.Connection, result: BarsResult, at: Reading) -> None:
        instrument = self._query.instrument_id
        latest: dict[str, sqlite3.Row] = {
            row["interval_start_utc"]: row
            for row in db.execute(
                "SELECT version_id, interval_start_utc, version_no, change, bar_sha256, is_final, "
                "usable FROM bar_arrivals WHERE source_id = ? AND instrument_id = ? "
                "AND interval_start_utc >= ? AND interval_start_utc < ? ORDER BY version_no",
                (self._source_id, instrument, *self._range),
            )
        }
        unrecorded, unread = self._earlier(db)
        counts = dict.fromkeys(("live", "backfill", "refetch", "unknown"), 0)
        rows: list[tuple[Any, ...]] = []
        unchanged: list[int] = []
        digest = hashlib.sha256()
        for bar in result.bars:
            start = bar["interval_start_utc"]
            sha = bar_fingerprint(self._source_id, instrument, bar)
            final = int(bar["is_final"])
            digest.update(f"{start} {sha} {final}\n".encode())
            known = latest.get(start)
            if known is None:
                change = "first"
                mode, reason = self._first_mode(bar, unrecorded, unread)
            else:
                mode, reason = "refetch", "earlier_receipt"
                if known["bar_sha256"] != sha:
                    change = "changed"
                elif known["is_final"] != final:
                    change = "finalized"
                elif not known["usable"]:
                    change = "same_not_stored_before"
                else:
                    counts[mode] += 1
                    minute = _moment(start) - self._query.start_utc
                    unchanged.append(int(minute.total_seconds() // 60))
                    continue
            counts[mode] += 1
            prices = (bar[key] for key in ("open", "high", "low", "close", "volume"))
            rows.append((*self._version(start, known), change, mode, reason, sha, *prices, final))
        for gap in result.coverage["missing_intervals"]:
            known = latest.get(gap["start_utc"])
            if (
                gap["reason"] == "provider_no_bar"
                and known is not None
                and known["change"] != "withdrawn"
            ):
                blank = (None,) * 7
                version = self._version(gap["start_utc"], known)
                rows.append((*version, "withdrawn", "refetch", "earlier_receipt", *blank))
        db.executemany(
            "INSERT INTO bars (request_id, source_id, instrument_id, interval_start_utc, "
            "version_no, previous_version_id, change, mode, mode_reason, bar_sha256, open, high, "
            "low, close, volume, is_final) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            rows,
        )
        self._outcome(
            db,
            "verified",
            at,
            dataset_revision=result.coverage["dataset_revision"],
            bar_count=len(result.bars),
            bars_sha256=digest.hexdigest(),
            mode_counts=_json(counts),
            unchanged_runs=_json(_runs(unchanged)),
        )

    def _version(self, start: str, known: sqlite3.Row | None) -> tuple[Any, ...]:
        return (
            self.request_id,
            self._source_id,
            self._query.instrument_id,
            start,
            1 if known is None else known["version_no"] + 1,
            None if known is None else known["version_id"],
        )

    def _earlier(
        self, db: sqlite3.Connection
    ) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
        """Ranges that may have brought a bar before without a bar row saying so.

        First: the store holds them and no recorded request stored them (before the ledger,
        or while recording failed). Second: a recorded request got a body whose bars were not
        listed (it failed, was cut off, or hid bars behind a point-in-time cutoff).
        """
        rows = db.execute(
            "SELECT start_utc, end_utc, as_of_utc, "
            "EXISTS (SELECT 1 FROM outcomes o WHERE o.request_id = q.request_id "
            "        AND o.outcome = 'stored') AS stored, "
            "EXISTS (SELECT 1 FROM outcomes o WHERE o.request_id = q.request_id "
            "        AND o.outcome = 'verified') AS verified, "
            "EXISTS (SELECT 1 FROM responses r WHERE r.request_id = q.request_id "
            "        AND r.http_status BETWEEN 200 AND 299) AS answered "
            "FROM requests q WHERE source_id = ? AND instrument_id = ? AND start_utc < ? "
            "AND end_utc > ? AND request_id != ?",
            (
                self._source_id,
                self._query.instrument_id,
                self._range[1],
                self._range[0],
                self.request_id,
            ),
        ).fetchall()
        stored = {(r["start_utc"], r["end_utc"], r["as_of_utc"]) for r in rows if r["stored"]}
        unrecorded = [item[:2] for item in self._cached if tuple(item) not in stored]
        unread = [
            (r["start_utc"], r["end_utc"])
            for r in rows
            if r["answered"] and (not r["verified"] or r["as_of_utc"] is not None)
        ]
        return _merged(unrecorded), _merged(unread)

    def _first_mode(
        self,
        bar: Mapping[str, Any],
        unrecorded: Sequence[tuple[str, str]],
        unread: Sequence[tuple[str, str]],
    ) -> tuple[str, str]:
        start = bar["interval_start_utc"]
        received = self._received
        if received is None:
            return "unknown", "no_response_recorded"
        if _within(start, unrecorded):
            return "unknown", "stored_without_receipt"
        if _within(start, unread):
            return "unknown", "earlier_body_not_listed"
        moved = (received[0] - received[1]) - (self._requested[0] - self._requested[1])
        if abs(moved) > STEP_TOLERANCE_NS:
            return "unknown", "clock_step_or_sleep"
        if received[0] < _ns(_moment(bar["interval_end_utc"])):
            return "unknown", "received_before_bar_end"
        limit = _moment(bar["available_at_utc"]) + timedelta(seconds=LIVE_LIMIT_SECONDS)
        if received[0] <= _ns(limit):
            if self._origin in LIVE_ORIGINS:
                return "live", "within_live_limit"
            if self._origin in BACKFILL_ORIGINS:
                return "backfill", "backfill_origin"
            return "unknown", "origin_not_known"
        window = UsEquityCalendar("XNAS").window_for_timestamp(_moment(start))
        if window is not None and received[0] >= _ns(window.post_close_utc):
            return "backfill", "after_session"
        return "backfill", "late_in_session"

    def stored(self, coverage_key: str, parquet_paths: Sequence[str]) -> None:
        """Called right after the store committed the bars and their coverage."""
        self.stage = "read_back"
        if self.error is not None:
            return
        with self._guard():
            at = read_clock()
            with self._transaction() as db:
                self._outcome(
                    db,
                    "stored",
                    at,
                    coverage_key=coverage_key,
                    parquet_paths=_json(list(parquet_paths)),
                )

    def failed(self, error: Exception) -> None:
        """The request ended with `error`. Only its type is kept, never its message."""
        if self.error is not None:
            return
        with self._guard():
            at = read_clock()
            with self._transaction() as db:
                self._outcome(
                    db, "failed", at, failed_stage=self.stage, error_type=type(error).__name__
                )

    def _outcome(self, db: sqlite3.Connection, outcome: str, at: Reading, **values: object) -> None:
        names = ["request_id", "outcome", "utc_ns", "mono_ns", *values]
        db.execute(
            f"INSERT INTO outcomes ({', '.join(names)}) VALUES ({', '.join('?' * len(names))})",
            (self.request_id, outcome, *at, *values.values()),
        )

    def close(self) -> None:
        if self._db is not None:
            with self._guard():
                self._db.close()


_ACTIVE: ContextVar[BarReceipt | None] = ContextVar("siw_bar_receipt", default=None)


@contextmanager
def recording(
    root: Path,
    query: BarsQuery,
    source_id: str,
    origin: str,
    cached_ranges: Callable[[], Sequence[CachedRange]],
) -> Iterator[BarReceipt | None]:
    """Record the request made inside; None for sources and timeframes not recorded."""
    if source_id not in SOURCES or query.timeframe != "1m":
        yield None
        return
    receipt = BarReceipt(root / LEDGER_FILE, query, source_id, origin, cached_ranges)
    token = _ACTIVE.set(receipt)
    try:
        yield receipt
    except Exception as exc:
        receipt.failed(exc)
        raise
    finally:
        # An interrupt leaves no outcome: the request reads as cut off.
        _ACTIVE.reset(token)
        receipt.close()


def note_response(
    params: Mapping[str, Any],
    sent: Reading,
    *,
    status: int | None = None,
    body: bytes | None = None,
    error: Exception | None = None,
) -> None:
    """Called by the adapter as soon as the whole body is here (or none will come).

    Does nothing outside `recording` (daily, overnight and quote requests).
    """
    receipt = _ACTIVE.get()
    if receipt is None:
        return
    received = read_clock() if status is not None else None
    receipt.response(
        params, sent, received, status, body, None if error is None else type(error).__name__
    )
