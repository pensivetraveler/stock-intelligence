"""Trading halts for the stage 3 flow watch (ADR 0057 §3): spans from SIP status messages.

Alpaca documents a `statuses` channel on the SIP stream (`wss://stream.data.alpaca.markets/
v2/sip`) whose messages (`T: "s"`) carry a status code `sc` per tape:

- Tape A & B (CTA): `2` trading halt, `3` resume. Other CTA codes (price indication,
  imbalances, short sale restriction, `F` limit up-limit down) do not open or close a halt.
- Tape C & O (UTP): `H` trading halt, `P` volatility trading pause, `Q` quotation
  resumption (quotes only, trading still halted), `T` trading resumption.

Measured 2026-11-12 09:14 ET with the user's key (read only, nothing stored): the account
receives the channel, and one CTA halt (`sc` `2`, tape B) repeated every five seconds while
it lasted. The records up to 2026-12-30 show that this is not a rule: no tape A halt
repeated (0 of 116) and a third of the tape B halts did not (85 of 258), so silence after a
reconnect ends only a halt that was repeating until the connection dropped. Alpaca
documents no REST endpoint for past statuses: a halt is known only if a listener was
connected when it began (or while it repeats). `siw-collector watch-halts`
(services/collector/halt_watch.py) is that listener; `recorded_halts` reads what it
stored. Nothing in this module connects.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

PARSER_VERSION = "sip-status-halts-2"
HALT_CODES = frozenset({"2", "H", "P"})
RESUME_CODES = frozenset({"3", "T"})
# Only CTA halts repeat (every five seconds), and not all of them do.
CTA_TAPES = frozenset({"A", "B"})
# A CTA halt that was repeating this close to the end of its listen, and is not repeated
# within this long after the next one began, ended in between.
CONFIRM_SECONDS = 30.0
# How far back a halt that began before the session is looked for (OPTT was halted for 12
# days in December 2026).
CARRY_OVER = timedelta(days=30)
# An unclosed listen covers up to this long after its last heartbeat (written every 30 s).
ALIVE_SECONDS = 90.0
# Shorter holes in the record (a reconnect) are not reported as gaps.
GAP_TOLERANCE_SECONDS = 30.0


@dataclass(frozen=True)
class HaltSpan:
    """A halt from `start_utc` until `end_utc` (None: not resumed by the last message).

    `unheard_from` is the end of the last listen that heard the halt: a resume after it can
    have been missed (None when the halt and its resume were heard in one listen).
    """

    start_utc: datetime
    end_utc: datetime | None
    code: str
    reason: str = ""
    unheard_from: datetime | None = None

    def overlaps(self, start: datetime, end: datetime, as_of: datetime) -> bool:
        """Whether the halt covered any part of `[start, end)` as known at `as_of`."""
        if self.start_utc > as_of:
            return False
        stop = self.end_utc if self.end_utc is not None and self.end_utc <= as_of else as_of
        return self.start_utc < end and stop > start

    def open_at(self, moment: datetime) -> bool:
        return self.start_utc <= moment and (self.end_utc is None or self.end_utc > moment)


@dataclass
class HaltRead:
    """What is known about one symbol's halts in a session.

    `available` is False when nothing listened to the status channel for that session:
    the flow watch then cannot leave halted minutes out, and says so.
    """

    available: bool
    spans: list[HaltSpan] = field(default_factory=list)
    source: str = "none"
    note: str = ""
    #: Parts of the session up to the evaluation that no listener covered: a halt in them
    #: is unknown, and their empty minutes still count as failing minutes.
    gaps: list[tuple[datetime, datetime]] = field(default_factory=list)


def _moment(value: Any) -> datetime:
    """An RFC 3339 timestamp with up to nanoseconds, as a UTC datetime (microseconds)."""
    text = str(value)
    if text.endswith("Z"):
        text = text[:-1]
    head, _, fraction = text.partition(".")
    micro = (fraction + "000000")[:6] if fraction else "000000"
    return datetime.fromisoformat(f"{head}.{micro}").replace(tzinfo=timezone.utc)


def spans_from_statuses(messages: Iterable[Mapping[str, Any]]) -> list[HaltSpan]:
    """Halt spans of one symbol from its status messages, oldest first.

    A repeated halt message extends nothing (the span is already open); a resume with no
    open halt is ignored; a halt still open after the last message has no end.
    """
    ordered = sorted(
        (m for m in messages if m.get("T", "s") == "s" and "t" in m and "sc" in m),
        key=lambda m: _moment(m["t"]),
    )
    spans: list[HaltSpan] = []
    opened: tuple[datetime, str, str] | None = None
    for message in ordered:
        code = str(message["sc"]).strip()
        moment = _moment(message["t"])
        if code in HALT_CODES and opened is None:
            opened = (moment, code, str(message.get("rm") or message.get("rc") or "").strip())
        elif code in RESUME_CODES and opened is not None:
            spans.append(HaltSpan(opened[0], moment, opened[1], opened[2]))
            opened = None
    if opened is not None:
        spans.append(HaltSpan(opened[0], None, opened[1], opened[2]))
    return spans


def _text(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


@dataclass(frozen=True)
class _Listen:
    listen_id: int
    start: datetime
    end: datetime


def _coverage_gaps(
    listens: list[_Listen], low: datetime, high: datetime
) -> list[tuple[datetime, datetime]]:
    gaps: list[tuple[datetime, datetime]] = []
    reached = low
    for listen in sorted(listens, key=lambda item: item.start):
        if listen.start > reached:
            gaps.append((reached, min(listen.start, high)))
        reached = max(reached, listen.end)
        if reached >= high:
            break
    if reached < high:
        gaps.append((reached, high))
    tolerance = timedelta(seconds=GAP_TOLERANCE_SECONDS)
    return [(start, end) for start, end in gaps if end - start > tolerance]


@dataclass(frozen=True)
class _Open:
    """A halt with no resume so far, and the last listen that heard it."""

    start: datetime
    code: str
    reason: str
    listen: _Listen
    #: A CTA halt whose repeats went on until that listen ended.
    repeating: bool

    def span(self, end: datetime | None, listen: _Listen | None = None) -> HaltSpan:
        heard_through = listen is not None and listen.listen_id == self.listen.listen_id
        return HaltSpan(
            self.start, end, self.code, self.reason, None if heard_through else self.listen.end
        )


def _repeating(row: Mapping[str, Any], listen: _Listen) -> bool:
    if str(row["tape"] or "") not in CTA_TAPES or not int(row["repeats"] or 0):
        return False
    return listen.end - _moment(row["last_seen_utc"]) <= timedelta(seconds=CONFIRM_SECONDS)


def spans_from_listens(listens: list[_Listen], rows: list[Mapping[str, Any]]) -> list[HaltSpan]:
    """Spans of one symbol from its recorded changes, listen by listen.

    Within a listen this is `spans_from_statuses`. Across listens a halt stays open until a
    resume is heard, with two exceptions:

    - a CTA halt that was repeating until its listen ended, and is not repeated within
      CONFIRM_SECONDS of the next one, ended (at the latest) when that listen began;
    - another halt message in a later listen, unless it is such a repeat, starts a new span
      where the earlier one ends: whether trading resumed in between was not heard.

    A resume missed between listens leaves a span too long: `ended_by_trades` cuts it.
    """
    spans: list[HaltSpan] = []
    opened: _Open | None = None
    for listen in sorted(listens, key=lambda item: item.start):
        own = sorted(
            (row for row in rows if int(row["listen_id"]) == listen.listen_id),
            key=lambda row: _moment(row["exchange_time"]),
        )
        confirm_until = listen.start + timedelta(seconds=CONFIRM_SECONDS)
        repeated = any(
            str(row["status_code"]).strip() in HALT_CODES
            and _moment(row["received_at_utc"]) <= confirm_until
            for row in own
        )
        if opened is not None and opened.repeating and not repeated and listen.end >= confirm_until:
            spans.append(opened.span(listen.start))
            opened = None
        for row in own:
            code = str(row["status_code"]).strip()
            moment = _moment(row["exchange_time"])
            if code in HALT_CODES:
                reason = str(row["reason_message"] or row["reason_code"] or "").strip()
                repeating = _repeating(row, listen)
                if opened is None:
                    opened = _Open(moment, code, reason, listen, repeating)
                elif (
                    opened.listen.listen_id == listen.listen_id
                    or moment <= opened.start
                    or (opened.repeating and _moment(row["received_at_utc"]) <= confirm_until)
                ):
                    opened = replace(opened, listen=listen, repeating=repeating)
                else:
                    spans.append(opened.span(moment))
                    opened = _Open(moment, code, reason, listen, repeating)
            elif code in RESUME_CODES and opened is not None:
                spans.append(opened.span(moment, listen))
                opened = None
    if opened is not None:
        spans.append(opened.span(None))
    return spans


def ended_by_trades(spans: Iterable[HaltSpan], bar_starts: Iterable[datetime]) -> list[HaltSpan]:
    """`spans` with each halt whose resume can have been missed ended by the first trade.

    `bar_starts` are the starts of the one-minute bars that hold trades. Only a bar that
    begins after `unheard_from` (and after the halt's own first minute) counts: a halt still
    being listened to is not ended by a late print. The halt ends at the END of that bar,
    when the trade is known, so no earlier evaluation sees it.
    """
    starts = sorted(bar_starts)
    settled: list[HaltSpan] = []
    for span in spans:
        if span.unheard_from is not None:
            after = max(span.start_utc, span.unheard_from)
            traded = next((start for start in starts if start >= after), None)
            if traded is not None:
                end = traded + timedelta(minutes=1)
                if span.end_utc is None or end < span.end_utc:
                    span = replace(span, end_utc=end)
        settled.append(span)
    return settled


GetHaltRead = Callable[[str, Any, datetime], HaltRead]


def recorded_halts(path: Path) -> GetHaltRead:
    """Halts as recorded by `siw-collector watch-halts` in `path`, known at `as_of`.

    Only what was received by `as_of` is used, so a past evaluation is not changed by what
    the listener heard afterwards.
    """

    def read(symbol: str, window: Any, as_of: datetime) -> HaltRead:
        if not path.is_file():
            return HaltRead(
                available=False,
                source="sip_status_watch",
                note="halt 기록 파일이 없다: siw-collector watch-halts가 돈 적이 없다.",
            )
        low = window.pre_open_utc
        high = min(as_of, window.post_close_utc)
        db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        db.row_factory = sqlite3.Row
        try:
            rows = db.execute(
                "SELECT listen_id, started_at_utc, last_heard_utc, ended_at_utc FROM listens "
                "WHERE started_at_utc <= ? ORDER BY started_at_utc",
                (_text(high),),
            ).fetchall()
            earlier: list[_Listen] = []
            listens: list[_Listen] = []
            alive = timedelta(seconds=ALIVE_SECONDS)
            for row in rows:
                start = _moment(row["started_at_utc"])
                if row["ended_at_utc"] is not None:
                    end = _moment(row["ended_at_utc"])
                else:
                    end = _moment(row["last_heard_utc"]) + alive
                end = min(end, as_of)
                listen = _Listen(int(row["listen_id"]), start, end)
                if end > low - timedelta(minutes=10) and start < high:
                    listens.append(listen)
                elif low - CARRY_OVER < end <= low:
                    earlier.append(listen)
            if not listens:
                return HaltRead(
                    available=False,
                    source="sip_status_watch",
                    note="이 세션에는 halt 기록기가 듣지 않았다.",
                )
            # A halt can have begun before this session and still last (ADR 0057 §3).
            heard = earlier + listens
            marks = ",".join("?" for _ in heard)
            changes = db.execute(
                f"SELECT * FROM status_changes WHERE symbol = ? AND listen_id IN ({marks}) "
                "AND received_at_utc <= ? ORDER BY change_id",
                (symbol, *[item.listen_id for item in heard], _text(as_of)),
            ).fetchall()
        finally:
            db.close()
        spans = [
            span
            for span in spans_from_listens(heard, [dict(row) for row in changes])
            if span.end_utc is None or span.end_utc > low
        ]
        gaps = _coverage_gaps(listens, low, high)
        note = "Alpaca SIP statuses, siw-collector watch-halts 기록"
        if gaps:
            note += f"; 듣지 않은 구간 {len(gaps)}개"
        return HaltRead(
            available=True, spans=spans, source="sip_status_watch", note=note, gaps=gaps
        )

    return read


def recorded_halts_in(data_dir: Path) -> GetHaltRead:
    """`recorded_halts` on the one SIP status record that holds the session (ADR 0059 §2).

    This Mac's own file or a copy pulled from the mini PC, never both. A copy is read only
    up to its snapshot; the note says so when that cuts the session short.
    """
    from services.screening.record_copies import choose_status_record

    def read(symbol: str, window: Any, as_of: datetime) -> HaltRead:
        high = min(as_of, window.post_close_utc)
        choice = choose_status_record(data_dir, window.pre_open_utc, high)
        if choice.file is None:
            return recorded_halts(data_dir / "screeners" / "sip_status_watch.sqlite3")(
                symbol, window, as_of
            )
        cut = choice.cut(as_of)
        result = recorded_halts(choice.file.path)(symbol, window, cut)
        if choice.file.origin == "pulled":
            snapshot = choice.file.snapshot_at_utc
            made = "" if snapshot is None else f", {_text(snapshot)}에 만듦"
            result.note += f"; {choice.file.device} 사본{made}"
            if cut < high:
                result.note += ", 그 뒤는 아직 받지 않음"
                if result.available:
                    result.gaps.append((max(cut, window.pre_open_utc), high))
        if choice.also_recorded_in:
            others = ", ".join(item.device for item in choice.also_recorded_in)
            result.note += f"; 같은 세션 기록이 {others}에도 있으나 읽지 않음"
        return result

    return read
