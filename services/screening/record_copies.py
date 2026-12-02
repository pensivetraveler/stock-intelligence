"""Which machine's market-hours record a session is read from (ADR 0059 §2, step 2).

The collectors moved to the mini PC (ADR 0059 step 1). This Mac keeps its own record
(`SIW_DATA_DIR/screeners/<file>`, written here until 2026-11-27) and read-only copies
pulled from the mini PC by `python -m services.collector.pull_records`
(`SIW_DATA_DIR/screeners/pulled/<device>/<file>` with `pull.json`).

The two are never merged. Each session is read from one file: the one with a record
overlapping the session. When more than one has, the newest pulled copy wins and the others
are named in `also_recorded_in`, so the reader can see that the choice was made. A copy
knows nothing after its snapshot: reads from it are cut at `snapshot_at_utc`, and what
lies after that is reported as not yet pulled, not as a quiet market.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal

PULLED_DIR = "pulled"
MANIFEST = "pull.json"
CONDITION_FILE = "kiwoom_condition_watch.sqlite3"
STATUS_FILE = "sip_status_watch.sqlite3"

Origin = Literal["local", "pulled"]
# `candidates.STALE_SECONDS`: the collector renews a watch every 30 minutes (ADR 0051).
WATCH_RENEW_SECONDS = 1800.0 + 120.0


def _parse(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def _utc(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


@dataclass(frozen=True)
class RecordFile:
    """One record file: this Mac's own, or a copy pulled from another machine."""

    path: Path
    origin: Origin
    device: str
    # For a copy: when the source was backed up (its clock) and when this Mac received it.
    snapshot_at_utc: datetime | None = None
    pulled_at_utc: datetime | None = None
    host: str | None = None


@dataclass
class RecordChoice:
    """The file a session is read from, and how it was chosen."""

    file: RecordFile | None
    # Other files that also hold a record for the session; they were not read.
    also_recorded_in: list[RecordFile] = field(default_factory=list)
    # For a copy cut before the read's cutoff: whether its source was recording (a watch
    # open) when the copy was made. None when the read was not cut by the copy.
    recording_at_snapshot: bool | None = None

    def cut(self, moment: datetime) -> datetime:
        """`moment`, no later than what the chosen copy can know."""
        snapshot = None if self.file is None else self.file.snapshot_at_utc
        return moment if snapshot is None else min(moment, snapshot)

    def document(self, now: datetime) -> dict[str, Any]:
        """The `record_source` the API reports with what it read."""
        chosen = self.file
        snapshot = None if chosen is None else chosen.snapshot_at_utc
        return {
            "origin": None if chosen is None else chosen.origin,
            "device": None if chosen is None else chosen.device,
            "snapshot_at_utc": None if snapshot is None else _utc(snapshot),
            "pulled_at_utc": (
                None
                if chosen is None or chosen.pulled_at_utc is None
                else _utc(chosen.pulled_at_utc)
            ),
            "age_seconds": (
                None if snapshot is None else round(max((now - snapshot).total_seconds(), 0.0), 1)
            ),
            "recording_at_snapshot": self.recording_at_snapshot,
            "also_recorded_in": [
                {"origin": item.origin, "device": item.device} for item in self.also_recorded_in
            ],
        }


def _pulled(data_dir: Path, name: str) -> list[RecordFile]:
    root = data_dir / "screeners" / PULLED_DIR
    if not root.is_dir():
        return []
    found: list[RecordFile] = []
    for folder in sorted(item for item in root.iterdir() if item.is_dir()):
        path = folder / name
        try:
            manifest = json.loads((folder / MANIFEST).read_text(encoding="utf-8"))
            entry = manifest["files"][name]
            snapshot = _parse(str(entry["snapshot_at_utc"]))
            pulled = _parse(str(manifest["pulled_at_utc"]))
        except (OSError, ValueError, KeyError, TypeError):
            # A copy without its manifest has no known time: it is not read.
            continue
        if path.is_file():
            found.append(
                RecordFile(
                    path,
                    "pulled",
                    str(manifest.get("device") or folder.name),
                    snapshot,
                    pulled,
                    manifest.get("host"),
                )
            )
    return sorted(found, key=lambda item: item.snapshot_at_utc or datetime.min, reverse=True)


def record_files(data_dir: Path, name: str) -> list[RecordFile]:
    """Pulled copies (newest snapshot first), then this Mac's own file, as they exist."""
    files = _pulled(data_dir, name)
    local = data_dir / "screeners" / name
    if local.is_file():
        files.append(RecordFile(local, "local", "this_mac"))
    return files


def choose(files: list[RecordFile], has_record: Callable[[Path], bool]) -> RecordChoice:
    """The one file to read: the first with a record for the session, else the first."""
    holding = [item for item in files if has_record(item.path)]
    if holding:
        return RecordChoice(holding[0], holding[1:])
    return RecordChoice(files[0] if files else None)


def _query(path: Path, sql: str, parameters: tuple[Any, ...]) -> bool:
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return db.execute(sql, parameters).fetchone() is not None
    except sqlite3.DatabaseError:
        return False
    finally:
        db.close()


def choose_condition_record(
    data_dir: Path, low: datetime, high: datetime, condition_name: str
) -> RecordChoice:
    """The condition record (ADR 0051) to read for the window `low`..`high`."""

    # A watch never closed (its process died) is renewed within 32 minutes when alive, so
    # one started earlier than that before the window does not hold the window.
    earliest_open = low - timedelta(seconds=WATCH_RENEW_SECONDS)

    def has_record(path: Path) -> bool:
        return _query(
            path,
            "SELECT 1 FROM watches WHERE condition_name = ? AND started_at_utc < ? "
            "AND (ended_at_utc >= ? OR (ended_at_utc IS NULL AND started_at_utc >= ?)) LIMIT 1",
            (condition_name, _utc(high), _utc(low), _utc(earliest_open)),
        )

    return choose(record_files(data_dir, CONDITION_FILE), has_record)


def choose_status_record(data_dir: Path, low: datetime, high: datetime) -> RecordChoice:
    """The SIP status record (`watch-halts`) to read for the window `low`..`high`."""

    def has_record(path: Path) -> bool:
        return _query(
            path,
            "SELECT 1 FROM listens WHERE started_at_utc < ? "
            "AND COALESCE(ended_at_utc, last_heard_utc) >= ? LIMIT 1",
            (_utc(high), _utc(low)),
        )

    return choose(record_files(data_dir, STATUS_FILE), has_record)
