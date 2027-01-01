"""After the close, fill the whole day's 1m bars of every candidate (ADR 0069).

`python -m services.collector fill-candidates [--sessions N | --date D | --from-date A --to-date B]`

A candidate's bars were only stored as far as a check or a chart had asked for them, so most
sessions ended near the first check. This job takes one closed session's candidates (the
condition record with the symbols that later left the list, and the symbols added by hand)
and asks for 04:00-20:00 New York (the calendar's pre-open to post-close) through the same
cache every reader uses, so the bars land in the market store under the same source.

`SIW_DATA_DIR/candidate_bars.sqlite3` says what happened to each symbol of each session, so a
minute without trades is not confused with a minute nobody asked for:

- `filled`: every minute of the session has a bar or was reported by the source as having
  none (`no_trade_minutes`).
- `no_trades`: the source was asked and has no bar in the whole session.
- `failed`: asked, and no trustworthy answer (`reason`); asked again on the next run.
- `not_attempted`: listed as a candidate and not asked yet, or cannot be asked (`reason`).

Only closed sessions are read, bars only (no ticks), one source, no orders.
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from services.collector.backfill import BackfillRequest, run_backfill
from services.market_data.calendar import SessionWindow
from services.market_data.provider import (
    BarsQuery,
    BarsResult,
    InstrumentNotFoundError,
    InvalidBarsQueryError,
    MarketDataError,
    MarketDataProvider,
    ProviderAuthError,
    ProviderDataError,
)
from services.market_data.storage import (
    CachedMarketDataProvider,
    LocalMarketDataStore,
    StorageError,
)
from services.screening.candidates import read_condition

LEDGER_FILE = "candidate_bars.sqlite3"
SOURCE_ID = "alpaca-sip"
RECEIPT_ORIGIN = "fill-candidates"  # names this job in the bar receipts (ADR 0070)
SYMBOL = re.compile(r"^[A-Z][A-Z0-9.]{0,9}$")
# After post-close: the source publishes 15 minutes late and later trades amend bars for as
# long; asked earlier, the last minutes would come back unsettled.
SETTLE_MINUTES = 20
# Alpaca allows 200 requests a minute per account, and the resident API shares them.
REQUEST_INTERVAL_SECONDS = 0.5
MAX_ATTEMPTS = 4
SETTLED = ("filled", "no_trades")
NO_BAR = "provider_no_bar"
# Kiwoom's exchange codes, used only for a symbol no list knows (a new, renamed or delisted
# one). The bars are asked by ticker; the venue is only part of the instrument's name.
KIWOOM_VENUES = {"ND": "xnas", "NY": "xnys", "NA": "xase"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS candidate_bars (
    session_date TEXT NOT NULL,
    symbol TEXT NOT NULL,
    origins TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('filled', 'no_trades', 'failed', 'not_attempted')),
    reason TEXT,
    instrument_id TEXT,
    instrument_id_from TEXT,
    source_id TEXT NOT NULL,
    bar_count INTEGER,
    no_trade_minutes INTEGER,
    expected_minutes INTEGER,
    first_bar_utc TEXT,
    last_bar_utc TEXT,
    attempts INTEGER NOT NULL DEFAULT 0,
    filled_at_utc TEXT,
    updated_at_utc TEXT NOT NULL,
    PRIMARY KEY (session_date, symbol)
);
CREATE TABLE IF NOT EXISTS candidate_sessions (
    session_date TEXT PRIMARY KEY,
    start_utc TEXT NOT NULL,
    end_utc TEXT NOT NULL,
    candidates INTEGER NOT NULL,
    record_origin TEXT,
    record_complete INTEGER NOT NULL,
    record_gaps TEXT NOT NULL,
    updated_at_utc TEXT NOT NULL
);
"""


def _utc(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


@dataclass(frozen=True)
class Candidate:
    symbol: str
    origins: tuple[str, ...]  # "condition", "manual"
    kiwoom_exchange: str | None


class CandidateBarsLedger:
    """What was asked for each candidate of each session, and what came back."""

    def __init__(self, path: Path, clock: Callable[[], datetime]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path, isolation_level=None, timeout=30)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA journal_mode = WAL")
        self._db.executescript(SCHEMA)
        self._clock = clock

    def close(self) -> None:
        self._db.close()

    def session(
        self,
        window: SessionWindow,
        candidates: list[Candidate],
        *,
        source_id: str,
        record_origin: str | None,
        record_complete: bool,
        record_gaps: list[dict[str, str | None]],
    ) -> None:
        """Record the session and list its new candidates as not attempted."""
        day, now = window.session_date.isoformat(), _utc(self._clock())
        self._db.execute("BEGIN IMMEDIATE")
        try:
            self._db.execute(
                "INSERT OR REPLACE INTO candidate_sessions VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    day,
                    _utc(window.pre_open_utc),
                    _utc(window.post_close_utc),
                    len(candidates),
                    record_origin,
                    int(record_complete),
                    json.dumps(record_gaps),
                    now,
                ),
            )
            self._db.executemany(
                "INSERT INTO candidate_bars (session_date, symbol, origins, status, reason, "
                "source_id, updated_at_utc) VALUES (?, ?, ?, 'not_attempted', 'pending', ?, ?) "
                "ON CONFLICT (session_date, symbol) DO UPDATE SET origins = excluded.origins",
                [(day, c.symbol, ",".join(c.origins), source_id, now) for c in candidates],
            )
            self._db.execute("COMMIT")
        except BaseException:
            self._db.execute("ROLLBACK")
            raise

    def settled(self, session_date: date) -> set[str]:
        rows = self._db.execute(
            "SELECT symbol FROM candidate_bars WHERE session_date = ? "
            "AND status IN ('filled', 'no_trades')",
            (session_date.isoformat(),),
        )
        return {str(row["symbol"]) for row in rows}

    def finished(self, session_date: date) -> bool:
        """The whole candidate record was read and nothing is left to ask."""
        row = self._db.execute(
            "SELECT record_complete FROM candidate_sessions WHERE session_date = ?",
            (session_date.isoformat(),),
        ).fetchone()
        if row is None or not row["record_complete"]:
            return False
        left = self._db.execute(
            "SELECT 1 FROM candidate_bars WHERE session_date = ? AND (status = 'failed' OR "
            "(status = 'not_attempted' AND reason != 'unsupported_symbol')) LIMIT 1",
            (session_date.isoformat(),),
        ).fetchone()
        return left is None

    def skip(self, session_date: date, symbol: str, reason: str) -> None:
        self._db.execute(
            "UPDATE candidate_bars SET status = 'not_attempted', reason = ?, updated_at_utc = ? "
            "WHERE session_date = ? AND symbol = ?",
            (reason, _utc(self._clock()), session_date.isoformat(), symbol),
        )

    def outcome(
        self,
        session_date: date,
        symbol: str,
        instrument: tuple[str, str],
        status: str,
        reason: str | None,
        result: BarsResult | None,
    ) -> None:
        now = _utc(self._clock())
        gaps = [] if result is None else result.coverage["missing_intervals"]
        bars = () if result is None else result.bars
        self._db.execute(
            "UPDATE candidate_bars SET status = ?, reason = ?, instrument_id = ?, "
            "instrument_id_from = ?, bar_count = ?, no_trade_minutes = ?, expected_minutes = ?, "
            "first_bar_utc = ?, last_bar_utc = ?, attempts = attempts + 1, "
            "filled_at_utc = ?, updated_at_utc = ? WHERE session_date = ? AND symbol = ?",
            (
                status,
                reason,
                *instrument,
                None if result is None else len(bars),
                None if result is None else sum(gap["reason"] == NO_BAR for gap in gaps),
                None if result is None else result.coverage["expected_interval_count"],
                bars[0]["interval_start_utc"] if bars else None,
                bars[-1]["interval_start_utc"] if bars else None,
                now if status in SETTLED else None,
                now,
                session_date.isoformat(),
                symbol,
            ),
        )

    def counts(self, session_date: date) -> dict[str, int]:
        found = dict.fromkeys(("filled", "no_trades", "failed", "not_attempted"), 0)
        for row in self._db.execute(
            "SELECT status, COUNT(*) AS n FROM candidate_bars WHERE session_date = ? "
            "GROUP BY status",
            (session_date.isoformat(),),
        ):
            found[str(row["status"])] = int(row["n"])
        return found


class InstrumentNames:
    """Instrument IDs for tickers, the ones the app already uses first.

    Order: the ID a stored check of that session used, the app's symbol list, the ID of a
    check of another session, and last the exchange Kiwoom reported. Read-only.
    """

    def __init__(self, data_dir: Path, source_id: str = SOURCE_ID) -> None:
        self._listed: dict[str, str] = {}
        try:
            document = json.loads(
                (data_dir / "symbols" / f"{source_id}.json").read_text(encoding="utf-8")
            )
            for item in document["symbols"]:
                symbol = str(item["symbol"])
                self._listed[symbol] = f"us:{symbol.lower()}:{str(item['venue']).lower()}:2026"
        except (OSError, ValueError, KeyError, TypeError):
            pass  # the other sources still answer
        self._checked: dict[tuple[str, str], str] = {}
        self._checked_any: dict[str, str] = {}
        self._manual: dict[str, list[str]] = {}
        path = data_dir / "screening.sqlite3"
        if not path.is_file():
            return
        # Opened read-only: ScreeningStore would write its schema.
        db = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=30)
        try:
            for day, symbol, instrument_id in db.execute(
                "SELECT session_date, symbol, json_extract(document, '$.instrument_id') "
                "FROM checks ORDER BY check_id"
            ):
                if instrument_id:
                    self._checked[(day, symbol)] = instrument_id
                    self._checked_any[symbol] = instrument_id
            for day, symbol in db.execute(
                "SELECT session_date, symbol FROM manual_candidates ORDER BY added_at_utc, symbol"
            ):
                self._manual.setdefault(day, []).append(symbol)
        finally:
            db.close()

    def manual(self, session_date: date) -> list[str]:
        return self._manual.get(session_date.isoformat(), [])

    def listed(self, symbol: str) -> bool:
        return symbol in self._listed

    def resolve(self, session_date: date, candidate: Candidate) -> tuple[str, str] | None:
        """(instrument ID, where it came from), or None when nothing names a venue."""
        symbol = candidate.symbol
        checked = self._checked.get((session_date.isoformat(), symbol))
        if checked is not None:
            return checked, "session_check"
        if symbol in self._listed:
            return self._listed[symbol], "symbol_list"
        if symbol in self._checked_any:
            return self._checked_any[symbol], "other_check"
        venue = KIWOOM_VENUES.get(candidate.kiwoom_exchange or "")
        if venue is None:
            return None
        return f"us:{symbol.lower()}:{venue}:2026", "kiwoom_exchange"


def fill_session(
    data_dir: Path,
    window: SessionWindow,
    condition_name: str,
    *,
    ledger: CandidateBarsLedger,
    names: InstrumentNames,
    market: LocalMarketDataStore,
    provider: MarketDataProvider,
    clock: Callable[[], datetime],
    stop: threading.Event,
    min_interval_seconds: float = REQUEST_INTERVAL_SECONDS,
    sleep: Callable[[float], None] | None = None,
) -> dict[str, Any]:
    """Fill one closed session's candidates; settled symbols are not asked again."""
    if clock() < window.post_close_utc + timedelta(minutes=SETTLE_MINUTES):
        raise ValueError(f"{window.session_date} has not settled yet")
    day = window.session_date
    watched, choice = read_condition(data_dir, window, window.post_close_utc, condition_name)
    # A copy pulled before the session ended may miss symbols: not complete until re-read.
    complete = watched.recorded and choice.cut(window.post_close_utc) >= window.post_close_utc
    found = {
        item.symbol: Candidate(item.symbol, ("condition",), item.kiwoom_exchange)
        for item in watched.symbols
    }
    for symbol in names.manual(day):
        known = found.get(symbol)
        found[symbol] = (
            Candidate(symbol, ("manual",), None)
            if known is None
            else Candidate(symbol, ("condition", "manual"), known.kiwoom_exchange)
        )
    candidates = sorted(found.values(), key=lambda item: item.symbol)
    ledger.session(
        window,
        candidates,
        source_id=provider.source_id,
        record_origin=None if choice.file is None else choice.file.device,
        record_complete=complete,
        record_gaps=[
            {"from_utc": gap.from_utc, "to_utc": gap.to_utc, "reason": gap.reason}
            for gap in watched.coverage.gaps
        ],
    )
    settled = ledger.settled(day)
    cached = CachedMarketDataProvider(provider, market, origin=RECEIPT_ORIGIN)
    pause: Callable[[float], None] = sleep or (lambda seconds: _wait(stop, seconds))
    asked = 0
    for candidate in candidates:
        if candidate.symbol in settled:
            continue
        if stop.is_set():
            break
        if not SYMBOL.fullmatch(candidate.symbol):
            ledger.skip(day, candidate.symbol, "unsupported_symbol")
            continue
        instrument = names.resolve(day, candidate)
        if instrument is None:
            ledger.skip(day, candidate.symbol, "unknown_venue")
            continue
        if asked:
            pause(min_interval_seconds)
        asked += 1
        query = BarsQuery(instrument[0], "1m", window.pre_open_utc, window.post_close_utc)
        try:
            result, reason = _fill(market, provider, cached, query, stop, pause)
        except ProviderAuthError:
            # Every other symbol would be refused too; they stay not attempted.
            ledger.outcome(day, candidate.symbol, instrument, "failed", "provider_auth", None)
            raise
        if result is None and reason == "stopped":
            break
        status = "failed"
        if result is not None:
            unsettled = {gap["reason"] for gap in result.coverage["missing_intervals"]} - {NO_BAR}
            if unsettled:
                reason = "unsettled:" + ",".join(sorted(unsettled))
            elif result.bars:
                status = "filled"
            elif names.listed(candidate.symbol):
                status = "no_trades"
            else:
                # The source may simply not know a ticker no list has: not proof of no trades.
                reason = "no_bars_unlisted_symbol"
        ledger.outcome(day, candidate.symbol, instrument, status, reason, result)
    return {
        "session_date": day.isoformat(),
        "candidates": len(candidates),
        "record_complete": complete,
        "asked": asked,
        **ledger.counts(day),
    }


def _wait(stop: threading.Event, seconds: float) -> None:
    stop.wait(seconds)


def _fill(
    market: LocalMarketDataStore,
    provider: MarketDataProvider,
    cached: CachedMarketDataProvider,
    query: BarsQuery,
    stop: threading.Event,
    sleep: Callable[[float], None],
) -> tuple[BarsResult | None, str | None]:
    """The stored session, or why there is none. Never raises except on refused keys."""
    minutes = int((query.end_utc - query.start_utc).total_seconds() // 60)
    request = BackfillRequest(
        query.instrument_id,
        query.start_utc,
        query.end_utc,
        chunk_minutes=minutes,
        max_attempts=MAX_ATTEMPTS,
        retry_delay_seconds=2.0,
    )
    try:
        summary = run_backfill(
            market, provider, request, stop=stop, sleep=sleep, origin=RECEIPT_ORIGIN
        )
        if summary["status"] not in ("succeeded", "already_succeeded"):
            reasons = {"failed": "upstream_error"}
            return None, reasons.get(summary["status"], summary["status"])
        # Read back what every other reader will get.
        return cached.get_bars(query), None
    except ProviderAuthError:
        raise
    except InstrumentNotFoundError:
        return None, "instrument_not_found"
    except InvalidBarsQueryError:
        return None, "invalid_query"
    except ProviderDataError:
        return None, "provider_data"
    except MarketDataError:
        return None, "upstream_error"
    except StorageError:
        return None, "storage_error"
