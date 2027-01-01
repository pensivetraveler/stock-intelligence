"""What one pull of the mini PC's records did, and when, by both machines' clocks.

`pull_records` keeps one append-only file per month beside the copies,
`pulled/<device>/attempts/YYYY-MM.jsonl` (UTC month). Each run adds two rows: `started`
before anything is asked of the mini PC and `finished` at the end. A run with no `finished`
row was cut off or could not be recorded: its outcome is unknown.

Nothing is estimated. A time that could not be read stays null with a reason, and the clock
difference is given as a range, never as one number. It is always remote UTC minus local
UTC. A question sent at L0 and answered at L3 (this Mac's clock), which arrived at R1 and
was answered at R2 (the mini PC's), shows

    R2 - L3 <= difference <= R1 - L0

whichever way the delay splits between the two directions. The range covers a question
asked before the copy and one asked after it; without both, or when a clock was stepped or
a machine slept in between, the range is unknown.

Recording never stops the copy: every error here is kept in `Receipts.error`.
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import threading
import time
import uuid
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

KIND = "siw_pull_receipt"
SCHEMA_VERSION = "0.1"
ATTEMPTS_DIR = "attempts"
PINGS = 3
PROBE_TIMEOUT_SECONDS = 15.0
# UTC moving further than this against the monotonic clock within a run is a clock step or a
# sleep. Smaller movement only widens the range.
STEP_TOLERANCE_NS = 50_000_000
# In the order `pull_records` reaches them. `saved`: written to the temporary file, not fsynced.
STAGES = ("requested", "received", "saved", "verified", "replaced")

# Run with `python3 -c` on the mini PC; it writes nothing there. One line answers one line.
REMOTE_CLOCK = r"""
import json, sys, time
def read():
    return {"utc_ns": time.time_ns(), "mono_ns": time.monotonic_ns()}
try:
    boot = open("/proc/sys/kernel/random/boot_id").read().strip()
except OSError:
    boot = None
print(json.dumps({"boot_id": boot}), flush=True)
while sys.stdin.readline():
    received = read()
    print(json.dumps({"received": received, "responded": read()}), flush=True)
"""

Reading = dict[str, int]
Clock = Callable[[], Reading]
# (ssh arguments up to the host) -> {"boot_id": ..., "samples": [...]}
Probe = Callable[[Sequence[str]], dict[str, Any]]


def read_clock() -> Reading:
    """This Mac's UTC and monotonic clocks, read together."""
    return {"utc_ns": time.time_ns(), "mono_ns": time.monotonic_ns()}


def probe_clock(ssh: Sequence[str]) -> dict[str, Any]:
    """Ask the mini PC its time over one connection, `PINGS` times."""
    process = subprocess.Popen(
        [*ssh, f"python3 -c {shlex.quote(REMOTE_CLOCK)}"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    watchdog = threading.Timer(PROBE_TIMEOUT_SECONDS, process.kill)
    watchdog.start()
    try:
        assert process.stdin is not None and process.stdout is not None
        # The greeting comes first, so no question waits for the connection to open.
        greeting = process.stdout.readline()
        if not greeting:
            raise ConnectionError("no answer")
        boot_id = json.loads(greeting)["boot_id"]
        samples: list[dict[str, Reading]] = []
        for _ in range(PINGS):
            sent = read_clock()
            process.stdin.write(b"\n")
            process.stdin.flush()
            line = process.stdout.readline()
            answered = read_clock()
            answer = json.loads(line)
            samples.append(
                {
                    "local_sent": sent,
                    "remote_received": answer["received"],
                    "remote_responded": answer["responded"],
                    "local_received": answered,
                }
            )
        return {"boot_id": boot_id, "samples": samples}
    finally:
        watchdog.cancel()
        process.kill()
        process.communicate()


def _reading(value: Any) -> Reading | None:
    if not isinstance(value, Mapping):
        return None
    utc, mono = value.get("utc_ns"), value.get("mono_ns")
    if type(utc) is not int or type(mono) is not int:
        return None
    return {"utc_ns": utc, "mono_ns": mono}


def _spread(readings: Sequence[Reading]) -> int:
    """How far UTC moved against the monotonic clock over these readings."""
    bases = [item["utc_ns"] - item["mono_ns"] for item in readings]
    return max(bases) - min(bases) if bases else 0


def clock_range(
    before: Mapping[str, Any] | None,
    after: Mapping[str, Any] | None,
    local: Sequence[Reading] = (),
    remote: Sequence[Reading] = (),
) -> dict[str, Any]:
    """The range of remote UTC minus local UTC over one run.

    `local` and `remote` are the run's other readings: a clock that moved between the two
    probes shows in them.
    """

    def unknown(*reasons: str) -> dict[str, Any]:
        return {"status": "unknown", "low_ns": None, "high_ns": None, "reasons": list(reasons)}

    here, there = list(local), list(remote)
    ranges: list[tuple[int, int]] = []
    boots: set[Any] = set()
    missing: list[str] = []
    for name, probe in (("before", before), ("after", after)):
        lows, highs = [], []
        for sample in (probe or {}).get("samples") or []:
            l0, r1, r2, l3 = (
                _reading(sample.get(key))
                for key in ("local_sent", "remote_received", "remote_responded", "local_received")
            )
            if l0 is None or r1 is None or r2 is None or l3 is None:
                continue
            here += [l0, l3]
            there += [r1, r2]
            lows.append(r2["utc_ns"] - l3["utc_ns"])
            highs.append(r1["utc_ns"] - l0["utc_ns"])
        if not lows:
            missing.append(f"no_sample_{name}")
            continue
        boots.add((probe or {}).get("boot_id"))
        # The pings of one probe are milliseconds apart, so each narrows the same range.
        ranges.append((max(lows), min(highs)))
    if missing:
        return unknown(*missing)
    if len(boots) > 1:
        return unknown("remote_rebooted")
    moved_here, moved_there = _spread(here), _spread(there)
    steps = [
        f"{side}_clock_step_or_sleep"
        for side, moved in (("local", moved_here), ("remote", moved_there))
        if moved > STEP_TOLERANCE_NS
    ]
    if steps:
        return unknown(*steps)
    widen = moved_here + moved_there
    if any(low - widen > high + widen for low, high in ranges):
        return unknown("samples_disagree")
    return {
        "status": "bounded",
        "low_ns": min(low for low, _ in ranges) - widen,
        "high_ns": max(high for _, high in ranges) + widen,
        "reasons": [],
    }


def elapsed(remote: Any, local: Any, clock: Mapping[str, Any]) -> dict[str, Any]:
    """From a moment on the mini PC to a later one on this Mac, as a range.

    `raw_ns` is the plain subtraction of the two clocks, which mixes the delay with the
    clock difference.
    """
    start, end = _reading(remote), _reading(local)
    raw = None if start is None or end is None else end["utc_ns"] - start["utc_ns"]
    document = {"status": "unknown", "low_ns": None, "high_ns": None, "raw_ns": raw}
    if raw is None:
        return {**document, "reasons": ["missing_reading"]}
    if clock.get("status") != "bounded":
        return {**document, "reasons": ["clock_range_unknown"]}
    low, high = raw + int(clock["low_ns"]), raw + int(clock["high_ns"])
    if high < 0:
        return {**document, "reasons": ["contradicts_event_order"]}
    # It cannot have arrived before it left, so a range reaching below 0 starts at 0.
    return {
        "status": "bounded",
        "low_ns": max(low, 0),
        "high_ns": high,
        "raw_ns": raw,
        "reasons": [],
    }


def _utc(reading: Reading | None) -> str | None:
    if reading is None:
        return None
    moment = datetime.fromtimestamp(reading["utc_ns"] // 1_000_000 / 1000, timezone.utc)
    return moment.isoformat(timespec="milliseconds").replace("+00:00", "Z")


class Receipts:
    """The record of one run. No method raises: the copy goes on without it."""

    def __init__(
        self,
        folder: Path,
        device: str,
        host: str,
        names: Sequence[str],
        *,
        clock: Clock = read_clock,
        probe: Probe = probe_clock,
    ) -> None:
        self.run_id = str(uuid.uuid4())
        # The first thing that went wrong in recording (not in the copy).
        self.error: str | None = None
        self.path: Path | None = None
        self._folder = folder
        self._clock = clock
        self._probe = probe
        self._header = {
            "kind": KIND,
            "schema_version": SCHEMA_VERSION,
            "run_id": self.run_id,
            "device": device,
            "host": host,
        }
        self._started = self._read()
        self._probes: dict[str, dict[str, Any]] = {}
        self._files: dict[str, dict[str, Any]] = {
            name: {
                # Nothing retries a file within a run today, so this is always 1.
                "attempt_id": str(uuid.uuid4()),
                "attempt_no": 1,
                "outcome": "not_started",
                "error": None,
                "last_stage": None,
                "previous_copy_kept": None,
                "bytes": None,
                "sha256": None,
                "remote": {"backup_started": None, "backup_completed": None},
                "stages": dict.fromkeys(STAGES),
            }
            for name in names
        }
        self._append({"event": "started", "at": self._started})

    def _failed(self, error: Exception) -> None:
        self.error = self.error or f"{type(error).__name__}: {error}"[:300]

    def _read(self) -> Reading | None:
        try:
            return self._clock()
        except Exception as exc:
            self._failed(exc)
            return None

    def _append(self, row: dict[str, Any]) -> None:
        try:
            if self.path is None:
                # A run stays in one file, also over the end of a month.
                month = (_utc(self._started) or datetime.now(timezone.utc).isoformat())[:7]
                folder = self._folder / ATTEMPTS_DIR
                folder.mkdir(exist_ok=True)
                self.path = folder / f"{month}.jsonl"
            text = json.dumps({**self._header, **row}, ensure_ascii=False, separators=(",", ":"))
            line = text.encode("utf-8") + b"\n"
            with open(self.path, "a+b") as handle:
                if handle.seek(0, os.SEEK_END):
                    handle.seek(-1, os.SEEK_END)
                    if handle.read(1) != b"\n":
                        # An earlier run was cut off mid-line: keep its fragment apart.
                        line = b"\n" + line
                handle.write(line)
        except Exception as exc:
            self._failed(exc)

    def probe(self, name: str, ssh: Sequence[str]) -> None:
        """Measure the clocks, `before` or `after` the copy."""
        try:
            self._probes[name] = {**self._probe(ssh), "error": None}
        except Exception as exc:
            self._probes[name] = {"boot_id": None, "samples": [], "error": type(exc).__name__}

    def remote(self, name: str, entry: Mapping[str, Any]) -> None:
        """What the mini PC said about its backup of `name`."""
        self._files[name].update(
            bytes=entry.get("bytes"),
            sha256=entry.get("sha256"),
            remote={
                "backup_started": _reading(entry.get("backup_started")),
                "backup_completed": _reading(entry.get("backup_completed")),
            },
        )

    def stage(self, name: str, stage: str) -> None:
        """Called right after the step it names; `requested` right before asking."""
        item = self._files[name]
        item["stages"][stage] = self._read()
        item["last_stage"] = stage
        item["outcome"] = "replaced" if stage == "replaced" else "unknown"

    def file_failed(self, name: str, error: str) -> None:
        """The file was not replaced; the copy from before, if any, is still there."""
        self._files[name].update(
            outcome="failed",
            error=error[:300],
            previous_copy_kept=(self._folder / name).is_file(),
        )

    def clock(self) -> dict[str, Any]:
        """`clock_range` over everything read in this run."""
        try:
            stages = [v for f in self._files.values() for v in f["stages"].values()]
            remote = [v for f in self._files.values() for v in f["remote"].values()]
            return clock_range(
                self._probes.get("before"),
                self._probes.get("after"),
                [v for v in (self._started, *stages) if v is not None],
                [v for v in remote if v is not None],
            )
        except Exception as exc:
            self._failed(exc)
            return {
                "status": "unknown",
                "low_ns": None,
                "high_ns": None,
                "reasons": ["unreadable_sample"],
            }

    def copied(self, name: str) -> dict[str, Any]:
        """What `pull.json` says about the attempt that put this copy here (this Mac's clock)."""
        item = self._files[name]
        times = {
            f"{stage}_at_utc": _utc(item["stages"][stage])
            for stage in ("received", "verified", "replaced")
        }
        return {"run_id": self.run_id, "attempt_id": item["attempt_id"], **times}

    def summary(self) -> dict[str, Any]:
        """What `pull.json` says about this run's record."""
        return {
            "status": "unknown" if self.error else "recording",
            "file": None if self.path is None else f"{ATTEMPTS_DIR}/{self.path.name}",
            "error": self.error,
        }

    def finish(self, error: BaseException | None = None) -> None:
        """Write the `finished` row. `error` is what ended the run early."""
        message = None if error is None else f"{type(error).__name__}: {error}"[:300]
        for name, item in self._files.items():
            if message is not None and item["outcome"] == "unknown":
                self.file_failed(name, message)
        clock = self.clock()
        outcomes = {item["outcome"] for item in self._files.values()}
        outcome = "failed" if message else "ok" if outcomes == {"replaced"} else "partial"
        files = {}
        for name, item in self._files.items():
            done, stages = item["remote"]["backup_completed"], item["stages"]
            files[name] = {
                **item,
                "delays": {
                    "backup_completed_to_received": elapsed(done, stages["received"], clock),
                    "backup_started_to_replaced": elapsed(
                        item["remote"]["backup_started"], stages["replaced"], clock
                    ),
                },
            }
        self._append(
            {
                "event": "finished",
                "outcome": outcome,
                "error": message,
                "started_at": self._started,
                "at": self._read(),
                "clock": clock,
                "probes": self._probes,
                "files": files,
                "record_error": self.error,
            }
        )
