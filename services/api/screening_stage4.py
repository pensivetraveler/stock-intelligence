"""Stage 4 runs by themselves (ADR 0057 §4, U-c): dilution and off-exchange for every
candidate that passed stage 2, as soon as it passed.

During a US session (pre-market open to after-hours close, New York) a daemon thread
looks at the day's candidates (the condition record and the symbols added by hand, as the
candidates panel lists them) every `INTERVAL_SECONDS`. A candidate whose stage 2 verdict is
"excluded for today" is skipped; every other one ("재료 미확인" included) gets:

- check C, rules only (`llm=false`, no LLM cost): the analyzer has one worker and shares
  the SEC limit (5 requests a second on this computer) with SIW, so at most one analysis
  this runner asked for is waiting at a time. A waiting one is looked at again every tick;
  while the analyzer is down nothing new is asked.
- check D: at most `OFF_EXCHANGE_PER_TICK` a tick, one at a time, with the route's own
  budget (40 s, 80 pages). A `pending` one (closed sessions still being read by the shared
  background reader) runs again once that reader has nothing left for the symbol.

A symbol that already has a result of that check for the session (from this runner or from
the panel) is not run again. An analysis the analyzer reports `failed` (SEC 503/504 after
its own retries, its time budget, a stopped worker: each says to ask again) is asked for
again, at most `DILUTION_RETRIES` times a session and `DILUTION_RETRY_AFTER` after the
failure; any other `error` is not retried by itself. Short interest has no source yet and
is not asked for.

After the session closes (post_close, 20:00 New York) the same ticks run the post-close
sweep (mondash 450) until the next session opens: check C for **every** candidate of the
closed session, whatever stage 2 said (excluded ones and those added by hand included), so a
late entry or an analysis that failed during the day is not left out. It asks under the same
rules (one waiting at a time, a settled result is kept, a failure is asked again under
`DILUTION_RETRIES`), its note says `post_close_sweep`, and it never uses an LLM (decision 91:
LLM readings are for the weekly review). It starts only once the condition record it reads
covers the close: a copy pulled from the mini PC (ADR 0059) whose snapshot is older than
post_close is waited for, not read as the whole day. The analysis is as of the New York date,
so it can hold filings made after the session's cutoff; the check says `after_the_fact` and
the candidates show the same date note as for the runs during the session.

Read-only: nothing is ordered.
"""

from __future__ import annotations

import logging
import os
import threading
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from services.api.screening_off_exchange_routes import OffExchangeChecks
from services.api.screening_routes import SYMBOL, DilutionChecks
from services.market_data.calendar import NEW_YORK, UsEquityCalendar
from services.screening.candidates import read_condition, utc_text
from services.screening.material import stage2_by_symbol, stage2_verdict
from services.screening.record_copies import choose_condition_record
from services.screening.stage4 import (
    REQUESTED_BY_RUNNER,
    REQUESTED_BY_SWEEP,
    pick,
    request_note,
    rules_only,
)
from services.screening.store import ScreeningStore
from services.screening.structure.service import StructureStore
from services.screening.structure.sessions import SessionFiller

LOGGER = logging.getLogger(__name__)
INTERVAL_SECONDS = 30.0
FIRST_DELAY_SECONDS = 60.0
#: The runner waits this long for an analysis before looking again on the next tick.
DILUTION_WAIT_SECONDS = 5.0
#: A failed analysis is asked for again this many times a session (mondash 430).
DILUTION_RETRIES = 2
#: ... once this long has passed since it failed, so a busy SEC has time to recover.
DILUTION_RETRY_AFTER = timedelta(minutes=5)
OFF_EXCHANGE_PER_TICK = 2
#: How far back the post-close sweep looks for the session that closed last.
SWEEP_LOOKBACK_DAYS = 7


def session_candidates(
    screening: ScreeningStore, root: Path, window: Any, cutoff: datetime, condition_name: str
) -> list[str]:
    """The day's candidates as the panel lists them, in the order they first appeared."""
    watched, _source = read_condition(root, window, cutoff, condition_name)
    seen: dict[str, str] = {item.symbol: item.first_seen_utc for item in watched.symbols}
    for symbol, added in screening.manual(window.session_date):
        seen.setdefault(symbol, added)
    ordered = sorted(seen, key=lambda symbol: (seen[symbol], symbol))
    return [symbol for symbol in ordered if SYMBOL.fullmatch(symbol)]


class Stage4Runner:
    def __init__(
        self,
        *,
        store: Callable[[], ScreeningStore | None],
        data_dir: Callable[[], Path | None],
        listing_for: Callable[[str], dict[str, Any] | None],
        dilution: DilutionChecks,
        off_exchange: OffExchangeChecks,
        structure: Callable[[], tuple[StructureStore, SessionFiller] | None],
        trades: Callable[[], Any],
        clock: Callable[[], datetime],
        condition_name: str,
        off_exchange_per_tick: int = OFF_EXCHANGE_PER_TICK,
        dilution_retries: int = DILUTION_RETRIES,
        dilution_retry_after: timedelta = DILUTION_RETRY_AFTER,
    ) -> None:
        self._store = store
        self._data_dir = data_dir
        self._listing_for = listing_for
        self._dilution = dilution
        self._off_exchange = off_exchange
        self._structure = structure
        self._trades = trades
        self._clock = clock
        self._condition_name = condition_name
        self._per_tick = off_exchange_per_tick
        self._retries = dilution_retries
        self._retry_after = dilution_retry_after
        self._calendar = UsEquityCalendar("XNAS")
        # Session date -> when this process first asked for it in the sweep, to log how long
        # one night took (mondash 450: candidates x time on the analyzer's single worker).
        self._sweep_started: dict[str, datetime] = {}
        self._sweep_done: set[str] = set()
        self._sweep_waited: set[str] = set()

    def _candidates(self, screening: ScreeningStore, root: Path, window: Any) -> list[str]:
        cutoff = min(self._clock(), window.post_close_utc)
        return session_candidates(screening, root, window, cutoff, self._condition_name)

    def tick(self, stop: Callable[[], bool] = lambda: False) -> dict[str, Any] | None:
        """One pass over today's candidates, or the post-close sweep between sessions.

        None when unconfigured, or between sessions when no closed session is found.
        """
        screening, root = self._store(), self._data_dir()
        if screening is None or root is None:
            return None
        now = self._clock()
        window = self._calendar.window_for_date(now.astimezone(NEW_YORK).date())
        if window is None or not window.pre_open_utc <= now < window.post_close_utc:
            closed = self._closed_window(now)
            if closed is None:
                return None
            return self._sweep(screening, root, closed, stop)
        day = window.session_date
        verdicts = stage2_by_symbol(screening, day)
        report: dict[str, Any] = {
            "session_date": day.isoformat(),
            "excluded": [],
            "unknown_symbol": [],
            "dilution_refreshed": [],
            "dilution_asked": None,
            "dilution_retried": None,
            "dilution_blocked": None,
            "off_exchange_ran": [],
            "off_exchange_skipped": None,
        }
        due: list[tuple[str, str, dict[str, Any]]] = []
        for symbol in self._candidates(screening, root, window):
            verdict = verdicts.get(symbol) or stage2_verdict(None)
            if verdict["outcome"] == "excluded_today":
                report["excluded"].append(symbol)
                continue
            listing = self._listing_for(symbol)
            if listing is None:
                report["unknown_symbol"].append(symbol)
                continue
            due.append((symbol, str(listing["instrument"]["instrument_id"]), verdict))
        if due:
            self._dilution_pass(screening, window, due, report, stop, REQUESTED_BY_RUNNER)
            self._off_exchange_pass(screening, window, due, report, stop)
        return report

    def _closed_window(self, now: datetime) -> Any:
        """The session that closed last, at or before `now`."""
        day = now.astimezone(NEW_YORK).date()
        for back in range(SWEEP_LOOKBACK_DAYS + 1):
            window = self._calendar.window_for_date(day - timedelta(days=back))
            if window is not None and window.post_close_utc <= now:
                return window
        return None

    def _sweep(
        self, screening: ScreeningStore, root: Path, window: Any, stop: Callable[[], bool]
    ) -> dict[str, Any]:
        """The post-close sweep (mondash 450): check C for every candidate of `window`."""
        day = window.session_date
        report: dict[str, Any] = {
            "session_date": day.isoformat(),
            "sweep": True,
            "sweep_waiting": None,
            "record_snapshot_utc": None,
            "candidates": 0,
            "unknown_symbol": [],
            "remaining": 0,
            "dilution_refreshed": [],
            "dilution_asked": None,
            "dilution_retried": None,
            "dilution_blocked": None,
            "off_exchange_ran": [],
        }
        close = window.post_close_utc
        choice = choose_condition_record(root, window.pre_open_utc, close, self._condition_name)
        snapshot = None if choice.file is None else choice.file.snapshot_at_utc
        if snapshot is not None:
            report["record_snapshot_utc"] = utc_text(snapshot)
            if snapshot < close:
                # The copy ends before the close: later entries are not in it yet.
                report["sweep_waiting"] = "record copy is older than the close"
                if day.isoformat() not in self._sweep_waited:
                    self._sweep_waited.add(day.isoformat())
                    LOGGER.info(
                        "stage 4 post-close sweep %s waits: record copy from %s",
                        day,
                        report["record_snapshot_utc"],
                    )
                return report
        verdicts = stage2_by_symbol(screening, day)
        due: list[tuple[str, str, dict[str, Any]]] = []
        for symbol in session_candidates(screening, root, window, close, self._condition_name):
            listing = self._listing_for(symbol)
            if listing is None:
                report["unknown_symbol"].append(symbol)
                continue
            verdict = verdicts.get(symbol) or stage2_verdict(None)
            due.append((symbol, str(listing["instrument"]["instrument_id"]), verdict))
        report["candidates"] = len(due)
        if due:
            self._dilution_pass(screening, window, due, report, stop, REQUESTED_BY_SWEEP)
        report["remaining"] = self._open_count(screening, window, due)
        self._sweep_progress(day.isoformat(), report)
        return report

    def _open_count(
        self, screening: ScreeningStore, window: Any, due: list[tuple[str, str, dict[str, Any]]]
    ) -> int:
        """Candidates with no settled rules-only analysis yet, or a failure still to retry."""
        by_symbol = self._rules_only_checks(screening, window)

        def open_(documents: list[dict[str, Any]]) -> bool:
            if not documents or documents[-1]["status"] == "pending":
                return True
            return self._failed(documents[-1]) and self._failures(documents) <= self._retries

        return sum(1 for symbol, _id, _verdict in due if open_(by_symbol.get(symbol, [])))

    def _sweep_progress(self, day: str, report: dict[str, Any]) -> None:
        now = self._clock()
        if report["dilution_asked"]:
            self._sweep_started.setdefault(day, now)
        if report["remaining"] or day in self._sweep_done:
            return
        self._sweep_done.add(day)
        started = self._sweep_started.get(day)
        LOGGER.info(
            "stage 4 post-close sweep %s done: %d candidates, %s",
            day,
            report["candidates"],
            "nothing asked"
            if started is None
            else f"{(now - started).total_seconds() / 60:.1f} min from the first ask",
        )

    def _rules_only_checks(
        self, screening: ScreeningStore, window: Any
    ) -> dict[str, list[dict[str, Any]]]:
        by_symbol: dict[str, list[dict[str, Any]]] = {}
        for document in screening.documents(window.session_date, "dilution"):
            if rules_only(document):
                by_symbol.setdefault(str(document["symbol"]), []).append(document)
        return by_symbol

    @staticmethod
    def _failed(document: dict[str, Any]) -> bool:
        return bool(
            document["status"] == "error" and document["result"].get("service_state") == "failed"
        )

    def _failures(self, documents: list[dict[str, Any]]) -> int:
        return sum(1 for document in documents if self._failed(document))

    def _dilution_pass(
        self,
        screening: ScreeningStore,
        window: Any,
        due: list[tuple[str, str, dict[str, Any]]],
        report: dict[str, Any],
        stop: Callable[[], bool],
        requested_by: str,
    ) -> None:
        by_symbol = self._rules_only_checks(screening, window)
        waiting = False
        for symbol, _instrument_id, _verdict in due:
            documents = by_symbol.get(symbol, [])
            # The newest row: a retry waits behind the failure it replaces.
            latest = documents[-1] if documents else None
            if latest is None or latest["status"] != "pending" or stop():
                continue
            fresh = self._dilution.refresh(screening, dict(latest))
            if fresh["check_id"] != latest["check_id"]:
                report["dilution_refreshed"].append(symbol)
            if fresh["status"] == "pending":
                waiting = True
        if waiting:
            report["dilution_blocked"] = "an analysis is still waiting"
            return
        for symbol, instrument_id, verdict in due:
            if stop():
                return
            note = request_note(verdict, self._clock(), requested_by)
            earlier = by_symbol.get(symbol)
            if earlier:
                retry_of = self._retry_of(earlier)
                if retry_of is None:
                    continue
                note["retry_of_check_id"] = retry_of
            self._dilution.run(screening, window, symbol, instrument_id, False, {"stage4": note})
            report["dilution_asked"] = symbol
            if earlier:
                report["dilution_retried"] = symbol
            return

    def _retry_of(self, documents: list[dict[str, Any]]) -> int | None:
        """The failed check to ask again for, or None (settled, used up or too soon)."""
        latest = documents[-1]
        if not self._failed(latest):
            return None
        if self._failures(documents) > self._retries:
            return None
        if latest["created_at_utc"] > utc_text(self._clock() - self._retry_after):
            return None
        return int(latest["check_id"])

    def _off_exchange_pass(
        self,
        screening: ScreeningStore,
        window: Any,
        due: list[tuple[str, str, dict[str, Any]]],
        report: dict[str, Any],
        stop: Callable[[], bool],
    ) -> None:
        opened, adapter = self._structure(), self._trades()
        if opened is None:
            report["off_exchange_skipped"] = "storage_unconfigured"
            return
        if adapter is None or not hasattr(adapter, "trade_pages"):
            report["off_exchange_skipped"] = "alpaca_unconfigured"
            return
        _structure_store, filler = opened
        by_symbol: dict[str, list[dict[str, Any]]] = {}
        for document in screening.documents(window.session_date, "off_exchange"):
            by_symbol.setdefault(str(document["symbol"]), []).append(document)
        for symbol, instrument_id, verdict in due:
            if len(report["off_exchange_ran"]) >= self._per_tick or stop():
                return
            chosen = pick(by_symbol.get(symbol, []))
            if chosen is not None and (chosen["status"] != "pending" or filler.pending(symbol)):
                continue
            self._off_exchange.run(
                screening,
                opened,
                adapter,
                window,
                symbol,
                instrument_id,
                extra={"stage4": request_note(verdict, self._clock())},
            )
            report["off_exchange_ran"].append(symbol)

    def start(
        self,
        interval: float = INTERVAL_SECONDS,
        first_delay: float = FIRST_DELAY_SECONDS,
    ) -> threading.Event:
        """Runs `tick` on a daemon thread until the returned event is set."""
        stop = threading.Event()

        def loop() -> None:
            if stop.wait(first_delay):
                return
            while True:
                try:
                    report = self.tick(stop.is_set)
                    if report is not None and (
                        report["dilution_asked"]
                        or report["dilution_refreshed"]
                        or report["off_exchange_ran"]
                    ):
                        LOGGER.info("stage 4 %s", report)
                except Exception:  # noqa: BLE001 - a bad tick must not stop later ones
                    LOGGER.exception("stage 4 run failed")
                if stop.wait(interval):
                    return

        threading.Thread(target=loop, name="screening-stage4", daemon=True).start()
        return stop


def stage4_enabled() -> bool:
    """`SIW_SCREENING_STAGE4=0` turns the stage 4 runs off."""
    return os.getenv("SIW_SCREENING_STAGE4", "1").strip() != "0"
