"""Premarket movers from Alpaca SIP 1m bars, next to the Kiwoom condition (ADR 0071).

Since 2026-12-07 Kiwoom's daily row keeps today's open, high and low at the previous close
until the regular open, so SIW_당일급등주 lists nothing in the premarket (ADR 0055). This
scan reads every listed stock's 1m bars from 04:00 New York and applies the same written
condition to them:

    C  volume since 04:00 at least 100,000 shares
    R  high since 04:00 at least +30% over the previous close, or
    S  high since 04:00 at least +30% over the low since 04:00
    T  last close above the first open, or
    U  last close above the previous close

It is another source, not a copy of Kiwoom's list: the results live in their own file
(`SIW_DATA_DIR/screeners/alpaca_premarket_scan.sqlite3`) and are never merged into the
condition record or the day's candidates. Only bars that ended at or before the scan's
cutoff are judged. Nothing here places an order.

Two times are kept for a hit. `first_pass_utc` is the end of the first bar at which the
condition held, rebuilt from bars. `first_found_at_utc` is when SIW stored it. Only the
second says what SIW knew; for a scan run after the fact it is later than the session.
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Protocol

from services.market_data.calendar import NEW_YORK, SessionWindow
from services.market_data.provider import MarketDataError
from services.screening.candidates import utc_text
from services.screening.market_cap import Shares

RULES_VERSION = "siw-premarket-scan-1"
SOURCE_ID = "alpaca-sip"
STORE_FILE = "alpaca_premarket_scan.sqlite3"
MIN_VOLUME = Decimal(100_000)
RISE = Decimal("1.3")
MAX_MARKET_CAP_USD = Decimal(1_000_000_000)
#: A first price this many times the previous close (or its inverse) may be a split the
#: source has not applied yet; the hit is kept and marked.
SPLIT_JUMP = Decimal(4)
BATCH = 500
#: Each live pass reads this much again, since late trades amend recent bars.
REREAD = timedelta(minutes=10)
#: Calendar days of daily bars read to find the previous session's close.
DAILY_LOOKBACK = timedelta(days=10)
#: Share counts asked for in one pass.
SHARES_PER_PASS = 10

STOCK_VENUES = frozenset({"XNAS", "XNYS", "XASE"})
# Alpaca's asset list has no security type; the name is the only sign. "Common Units" are a
# partnership's stock and stay.
NOT_STOCK = re.compile(
    r"\b(ETFs?|ETNs?|Warrants?|Rights?|(?<!Common )Units?|Preferred|Preference|Funds?)\b", re.I
)


class MarketBars(Protocol):
    def list_assets(self) -> list[dict[str, str]]: ...

    def market_bars(
        self,
        symbols: Sequence[str],
        timeframe: Any,
        start: datetime,
        end: datetime,
        adjustment: Any = "raw",
    ) -> dict[str, list[dict[str, Any]]]: ...


ReadShares = Callable[[str, str], Shares | None]


def stock_universe(assets: Iterable[Mapping[str, str]]) -> dict[str, str]:
    """Symbol -> venue of the listed stocks, judged by venue and name."""
    return {
        item["symbol"]: item["venue"]
        for item in assets
        if item["venue"] in STOCK_VENUES and not NOT_STOCK.search(item.get("name") or "")
    }


def _text(value: Decimal | None) -> str | None:
    return None if value is None else format(value, "f")


def _start(row: Mapping[str, Any]) -> datetime:
    return datetime.fromisoformat(str(row["t"]).replace("Z", "+00:00"))


def _percent(value: Decimal, base: Decimal | None) -> str | None:
    if base is None or base <= 0:
        return None
    return format(((value / base - 1) * 100).quantize(Decimal("0.01")), "f")


@dataclass(frozen=True)
class PreviousClose:
    """The previous session's close, in the prices of the scanned session."""

    close: Decimal
    split_applied: bool


def previous_closes(
    raw: Mapping[str, list[dict[str, Any]]],
    split: Mapping[str, list[dict[str, Any]]],
    previous: date,
    session: date,
) -> dict[str, PreviousClose]:
    """Previous closes with every split up to `session` applied, and none after it.

    `split` carries every split known today. A later one shows in the session's own daily
    bar too, so dividing by that bar's factor takes it out again; only the ratio of the
    session's bar is used, never its price.
    """

    def close_on(rows: list[dict[str, Any]] | None, day: date) -> Decimal | None:
        for row in rows or ():
            if _start(row).astimezone(NEW_YORK).date() == day:
                return Decimal(str(row["c"]))
        return None

    found: dict[str, PreviousClose] = {}
    for symbol, rows in raw.items():
        before = close_on(rows, previous)
        adjusted = close_on(split.get(symbol), previous)
        if before is None or before <= 0 or adjusted is None or adjusted <= 0:
            continue
        today, today_adjusted = close_on(rows, session), close_on(split.get(symbol), session)
        if today and today_adjusted:
            adjusted = adjusted * today / today_adjusted
        # Rounded adjusted prices differ from the raw close by far less than a split.
        applied = abs(adjusted / before - 1) > Decimal("0.05")
        found[symbol] = PreviousClose(adjusted if applied else before, applied)
    return found


def judge(
    rows: Iterable[Mapping[str, Any]], previous: PreviousClose | None, cutoff: datetime
) -> dict[str, Any] | None:
    """The hit of one symbol from its bars since 04:00, or None when it never passed."""
    opened: Decimal | None = None
    high = low = last = Decimal(0)
    volume = Decimal(0)
    last_end: datetime | None = None
    passed: dict[str, Any] | None = None
    base = None if previous is None else previous.close
    by_r = by_s = above_open = above_previous = False
    for row in rows:
        end = _start(row) + timedelta(minutes=1)
        if end > cutoff:
            continue
        bar = {key: Decimal(str(row[key])) for key in ("o", "h", "l", "c", "v")}
        if opened is None:
            opened, high, low = bar["o"], bar["h"], bar["l"]
        high, low = max(high, bar["h"]), min(low, bar["l"])
        volume += bar["v"]
        last, last_end = bar["c"], end
        by_r = base is not None and high >= base * RISE
        by_s = high >= low * RISE
        above_open, above_previous = last > opened, base is not None and last > base
        if (
            passed is None
            and volume >= MIN_VOLUME
            and (by_r or by_s)
            and (above_open or above_previous)
        ):
            passed = {
                "first_pass_utc": utc_text(end),
                "price": _text(last),
                "change_percent": _percent(last, base),
                "volume": _text(volume),
                "rise": [name for name, held in (("R", by_r), ("S", by_s)) if held],
                "above": [n for n, held in (("T", above_open), ("U", above_previous)) if held],
            }
    if passed is None or opened is None or last_end is None:
        return None
    jump = None if base is None else max(opened / base, base / opened)
    return {
        "first_pass_utc": passed.pop("first_pass_utc"),
        "at_first_pass": passed,
        "latest": {
            "bar_end_utc": utc_text(last_end),
            "price": _text(last),
            "change_percent": _percent(last, base),
            "open": _text(opened),
            "high": _text(high),
            "low": _text(low),
            "volume": _text(volume),
            "passing": above_open or above_previous,
        },
        "previous_close": _text(base),
        "previous_close_split_applied": previous is not None and previous.split_applied,
        "possible_split": jump is not None and jump >= SPLIT_JUMP,
    }


SCHEMA = """
CREATE TABLE IF NOT EXISTS scans (
    scan_id INTEGER PRIMARY KEY,
    session_date TEXT NOT NULL,
    cutoff_utc TEXT NOT NULL,
    started_at_utc TEXT NOT NULL,
    finished_at_utc TEXT NOT NULL,
    after_the_fact INTEGER NOT NULL,
    rules_version TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('ok', 'error')),
    error TEXT,
    symbols_asked INTEGER,
    symbols_with_bars INTEGER
);
CREATE INDEX IF NOT EXISTS scans_by_day ON scans (session_date, scan_id);
CREATE TABLE IF NOT EXISTS hits (
    session_date TEXT NOT NULL,
    symbol TEXT NOT NULL,
    first_found_at_utc TEXT NOT NULL,
    first_scan_id INTEGER NOT NULL REFERENCES scans(scan_id),
    last_scan_id INTEGER NOT NULL REFERENCES scans(scan_id),
    document TEXT NOT NULL,
    PRIMARY KEY (session_date, symbol)
);
"""


def store_path(data_dir: Path) -> Path:
    return data_dir / "screeners" / STORE_FILE


class PremarketStore:
    """Scans and hits. A hit is updated by later scans; the time it was found is not."""

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path, check_same_thread=False, isolation_level=None, timeout=30)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA journal_mode = WAL")
        self._db.executescript(SCHEMA)
        self._lock = threading.Lock()

    def close(self) -> None:
        self._db.close()

    def add_scan(
        self,
        window: SessionWindow,
        cutoff: datetime,
        started: datetime,
        finished: datetime,
        *,
        hits: Mapping[str, Mapping[str, Any]] | None,
        error: str | None = None,
        asked: int | None = None,
        with_bars: int | None = None,
    ) -> int:
        """Record a scan and its hits together. A failed scan changes no hit."""
        day = window.session_date.isoformat()
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                cursor = self._db.execute(
                    "INSERT INTO scans (session_date, cutoff_utc, started_at_utc, "
                    "finished_at_utc, after_the_fact, rules_version, status, error, "
                    "symbols_asked, symbols_with_bars) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        day,
                        utc_text(cutoff),
                        utc_text(started),
                        utc_text(finished),
                        int(started >= window.post_close_utc),
                        RULES_VERSION,
                        "error" if error else "ok",
                        error,
                        asked,
                        with_bars,
                    ),
                )
                scan_id = int(cursor.lastrowid or 0)
                for symbol, document in (hits or {}).items():
                    self._db.execute(
                        "INSERT INTO hits VALUES (?, ?, ?, ?, ?, ?) "
                        "ON CONFLICT (session_date, symbol) DO UPDATE SET "
                        "last_scan_id = excluded.last_scan_id, document = excluded.document",
                        (
                            day,
                            symbol,
                            utc_text(finished),
                            scan_id,
                            scan_id,
                            json.dumps(document, ensure_ascii=False),
                        ),
                    )
                self._db.execute("COMMIT")
            except BaseException:
                self._db.execute("ROLLBACK")
                raise
        return scan_id

    def documents(self, session_date: date) -> dict[str, dict[str, Any]]:
        with self._lock:
            rows = self._db.execute(
                "SELECT symbol, document FROM hits WHERE session_date = ?",
                (session_date.isoformat(),),
            ).fetchall()
        return {str(row["symbol"]): json.loads(row["document"]) for row in rows}

    def read(self, session_date: date) -> dict[str, Any]:
        """The session's scans in short and every hit, in the order they first passed."""
        day = session_date.isoformat()
        with self._lock:
            last = self._db.execute(
                "SELECT * FROM scans WHERE session_date = ? ORDER BY scan_id DESC LIMIT 1", (day,)
            ).fetchone()
            good = self._db.execute(
                "SELECT * FROM scans WHERE session_date = ? AND status = 'ok' "
                "ORDER BY scan_id DESC LIMIT 1",
                (day,),
            ).fetchone()
            counts = self._db.execute(
                "SELECT COUNT(*) AS scans, COALESCE(SUM(status = 'error'), 0) AS failed "
                "FROM scans WHERE session_date = ?",
                (day,),
            ).fetchone()
            rows = self._db.execute(
                "SELECT hits.*, scans.after_the_fact FROM hits "
                "JOIN scans ON scans.scan_id = hits.first_scan_id WHERE hits.session_date = ?",
                (day,),
            ).fetchall()
        hits = [
            {
                "symbol": row["symbol"],
                "first_found_at_utc": row["first_found_at_utc"],
                "found_after_the_fact": bool(row["after_the_fact"]),
                # A later reading of amended bars may no longer pass; the hit stays, marked.
                "in_last_scan": good is not None and row["last_scan_id"] == good["scan_id"],
                **json.loads(row["document"]),
            }
            for row in rows
        ]
        return {
            "scans": int(counts["scans"]),
            "failed_scans": int(counts["failed"]),
            "last_scan": None if last is None else _scan_document(last),
            "last_good_scan": None if good is None else _scan_document(good),
            "hits": sorted(hits, key=lambda hit: (hit["first_pass_utc"], hit["symbol"])),
        }


def _scan_document(row: sqlite3.Row) -> dict[str, Any]:
    document = {k: v for k, v in dict(row).items() if k not in ("scan_id", "session_date")}
    return {**document, "after_the_fact": bool(row["after_the_fact"])}


def market_cap(
    hit: Mapping[str, Any], shares: Shares | None, why: str | None = None
) -> dict[str, Any]:
    """Condition B at the first pass: shares times price, or why it is unknown."""
    if shares is None:
        return {"usd": None, "within_limit": None, "reason": why or "no share count"}
    value = (shares.count * Decimal(str(hit["at_first_pass"]["price"]))).quantize(Decimal(1))
    return {
        "usd": _text(value),
        "within_limit": value <= MAX_MARKET_CAP_USD,
        "source_id": shares.source_id,
        "shares_observed_at_utc": utc_text(shares.observed_at_utc),
    }


@dataclass
class _Session:
    """What a live scan keeps between passes of one session."""

    universe: dict[str, str]
    closes: dict[str, PreviousClose]
    bars: dict[str, dict[str, dict[str, Any]]] = field(default_factory=dict)
    read_to: datetime | None = None


class PremarketScanner:
    def __init__(
        self,
        store: PremarketStore,
        source: Callable[[], MarketBars],
        clock: Callable[[], datetime],
        previous_session: Callable[[date], date],
        read_shares: ReadShares | None = None,
        batch: int = BATCH,
    ) -> None:
        self._store = store
        self._source = source
        self._clock = clock
        self._previous_session = previous_session
        self._read_shares = read_shares
        self._batch = batch
        self._day: date | None = None
        self._session: _Session | None = None
        self._lock = threading.Lock()

    def scan(self, window: SessionWindow) -> dict[str, Any] | None:
        """One pass over the whole market; None when another pass is running.

        Every batch must answer: a scan with a part missing is stored as failed and changes
        no hit, so a partial list is never read as the whole market.
        """
        if not self._lock.acquire(blocking=False):
            return None
        try:
            return self._scan(window)
        finally:
            self._lock.release()

    def _scan(self, window: SessionWindow) -> dict[str, Any]:
        started = self._clock()
        minute = started.astimezone(timezone.utc).replace(second=0, microsecond=0)
        cutoff = min(minute, window.regular_open_utc)
        try:
            session = self._prepare(window)
            self._read_bars(window, session, cutoff)
            hits = self._judge(window, session, cutoff, started)
        except MarketDataError as exc:
            error = f"{type(exc).__name__}: {str(exc)[:200]}"
            self._store.add_scan(window, cutoff, started, self._clock(), hits=None, error=error)
            return {"status": "error", "error": error, "cutoff_utc": utc_text(cutoff)}
        self._store.add_scan(
            window,
            cutoff,
            started,
            self._clock(),
            hits=hits,
            asked=len(session.universe),
            with_bars=len(session.bars),
        )
        return {"status": "ok", "cutoff_utc": utc_text(cutoff), "hits": len(hits)}

    def _batches(self, symbols: Iterable[str]) -> list[list[str]]:
        ordered = sorted(symbols)
        return [ordered[i : i + self._batch] for i in range(0, len(ordered), self._batch)]

    def _prepare(self, window: SessionWindow) -> _Session:
        """The day's stocks and previous closes, read once a session."""
        if self._session is not None and self._day == window.session_date:
            return self._session
        source = self._source()
        universe = stock_universe(source.list_assets())
        raw: dict[str, list[dict[str, Any]]] = {}
        split: dict[str, list[dict[str, Any]]] = {}
        start = window.pre_open_utc - DAILY_LOOKBACK
        for batch in self._batches(universe):
            raw.update(source.market_bars(batch, "1Day", start, window.pre_open_utc))
            split.update(source.market_bars(batch, "1Day", start, window.pre_open_utc, "split"))
        previous = self._previous_session(window.session_date)
        closes = previous_closes(raw, split, previous, window.session_date)
        self._session, self._day = _Session(universe, closes), window.session_date
        return self._session

    def _read_bars(self, window: SessionWindow, session: _Session, cutoff: datetime) -> None:
        start = window.pre_open_utc
        if session.read_to is not None:
            start = max(start, session.read_to - REREAD)
        last_start = cutoff - timedelta(minutes=1)
        if last_start < start:
            return
        source = self._source()
        fresh: dict[str, list[dict[str, Any]]] = {}
        for batch in self._batches(session.universe):
            fresh.update(source.market_bars(batch, "1Min", start, last_start))
        # Applied only once every batch answered, so a failed pass is read again in full.
        for symbol, rows in fresh.items():
            kept = session.bars.setdefault(symbol, {})
            for row in rows:
                kept[str(row["t"])] = row
        session.read_to = cutoff

    def _judge(
        self, window: SessionWindow, session: _Session, cutoff: datetime, now: datetime
    ) -> dict[str, dict[str, Any]]:
        known = self._store.documents(window.session_date)
        hits: dict[str, dict[str, Any]] = {}
        asked = 0
        for symbol, bars in session.bars.items():
            rows = [bars[key] for key in sorted(bars)]
            hit = judge(rows, session.closes.get(symbol), cutoff)
            if hit is None:
                continue
            venue = session.universe[symbol]
            hit["instrument_id"] = f"us:{symbol.lower()}:{venue.lower()}:2026"
            cap = (known.get(symbol) or {}).get("market_cap")
            if cap is None or cap["within_limit"] is None:
                if now >= window.post_close_utc:
                    # Toss gives today's count only; it may not be the session's.
                    cap = market_cap(hit, None, "scanned after the session: no count of that day")
                elif self._read_shares is not None and asked < SHARES_PER_PASS:
                    asked += 1
                    cap = self._shares(symbol, hit)
                else:
                    cap = cap or market_cap(hit, None, "share count not read yet")
            hit["market_cap"] = cap
            hits[symbol] = hit
        return hits

    def _shares(self, symbol: str, hit: dict[str, Any]) -> dict[str, Any]:
        assert self._read_shares is not None
        try:
            return market_cap(hit, self._read_shares(symbol, hit["instrument_id"]))
        except Exception as exc:  # noqa: BLE001 - a missing count must not lose the hit
            return market_cap(hit, None, f"share count: {type(exc).__name__}")
