"""Pull the market-hours records from the mini PC to this Mac (ADR 0059 §2, step 2).

`python -m services.collector.pull_records --host <mini PC> [--device mini-pc]`

The mini PC is the source; this Mac keeps read-only copies under
`SIW_DATA_DIR/screeners/pulled/<device>/` with `pull.json` (when each file was backed up,
when it arrived, its sha256). This Mac's own files under `screeners/` are never touched:
they hold the sessions recorded here before the move, and the reader picks one file per
session (`services.screening.record_copies`).

On the mini PC, over SSH, the system `python3` opens each record read-only and writes a
SQLite backup (consistent while the collector keeps appending) to a temporary file, which
is then streamed back and removed. Nothing there is stopped, restarted or written to apart
from that temporary file. The SQLite file is not shared over the network (ADR 0045).

Each run also leaves its IDs, the times of every step and the range of the clock difference
between the two machines in `attempts/YYYY-MM.jsonl` (`pull_receipts`). When that fails the
copy goes on and the run stays unknown there.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shlex
import sqlite3
import subprocess
import sys
from collections.abc import Callable, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from services.collector.pull_receipts import Probe, Receipts, probe_clock
from services.screening.record_copies import (
    CONDITION_FILE,
    MANIFEST,
    PULLED_DIR,
    STATUS_FILE,
)

FILES = (CONDITION_FILE, STATUS_FILE)
REMOTE_DATA_DIR = "stock-intelligence/data"  # relative to the remote home (runbook 4a)
TIMEOUT_SECONDS = 300

# Run by the mini PC's system python3, read from stdin. It prints one JSON line.
REMOTE_SCRIPT = r"""
import datetime, hashlib, json, os, sqlite3, sys, tempfile, time
def read_clock():
    return {"utc_ns": time.time_ns(), "mono_ns": time.monotonic_ns()}
data_dir, names = sys.argv[1], sys.argv[2:]
base = os.path.join(os.path.expanduser("~"), data_dir, "screeners")
work = tempfile.mkdtemp(prefix="siw-pull-")
out = {"hostname": os.uname().nodename, "work": work, "files": {}}
for name in names:
    source = os.path.join(base, name)
    if not os.path.isfile(source):
        out["files"][name] = {"error": "missing", "source_path": source}
        continue
    target = os.path.join(work, name)
    src = sqlite3.connect("file:" + source + "?mode=ro", uri=True)
    dst = sqlite3.connect(target)
    # Taken before the backup: the copy may hold a little more, and the reader cuts there.
    at = datetime.datetime.now(datetime.timezone.utc)
    started = read_clock()
    try:
        src.backup(dst)
        # The copy inherits WAL mode; one self-contained file opens read-only anywhere.
        dst.execute("PRAGMA journal_mode=DELETE")
    finally:
        dst.close()
        src.close()
    completed = read_clock()
    digest = hashlib.sha256()
    with open(target, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    out["files"][name] = {
        "source_path": source,
        "copy": target,
        "snapshot_at_utc": at.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "bytes": os.path.getsize(target),
        "sha256": digest.hexdigest(),
        "backup_started": started,
        "backup_completed": completed,
    }
print(json.dumps(out))
"""

Runner = Callable[[Sequence[str], bytes | None], bytes]


class PullError(RuntimeError):
    pass


def _run(arguments: Sequence[str], stdin: bytes | None) -> bytes:
    done = subprocess.run(
        list(arguments), input=stdin, capture_output=True, timeout=TIMEOUT_SECONDS, check=False
    )
    if done.returncode != 0:
        message = done.stderr.decode("utf-8", "replace").strip()[-400:]
        raise PullError(f"{arguments[0]} exited {done.returncode}: {message}")
    return done.stdout


def _ssh(host: str) -> list[str]:
    return ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", host]


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _utc(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _check_copy(path: Path, expected_sha256: str) -> None:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != expected_sha256:
        raise PullError(f"{path.name}: sha256 {digest} != {expected_sha256} from the source")
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        result = db.execute("PRAGMA integrity_check").fetchone()
    finally:
        db.close()
    if result is None or result[0] != "ok":
        raise PullError(f"{path.name}: integrity_check {result}")


def pull(
    host: str,
    data_dir: Path,
    *,
    device: str = "mini-pc",
    remote_data_dir: str = REMOTE_DATA_DIR,
    run: Runner = _run,
    clock: Callable[[], datetime] = _utc_now,
    probe: Probe = probe_clock,
) -> dict[str, Any]:
    """Back up the records on `host`, bring them here, and write `pull.json` last.

    A file is replaced only after its sha256 and `integrity_check` pass; the previous copy
    stays otherwise. `pull.json` keeps the times of the files that were not replaced.
    """
    folder = data_dir / "screeners" / PULLED_DIR / device
    folder.mkdir(parents=True, exist_ok=True)
    receipts = Receipts(folder, device, host, FILES, probe=probe)
    try:
        manifest = _pull(host, folder, device, remote_data_dir, run, clock, receipts)
    except Exception as exc:
        receipts.finish(exc)
        raise
    receipts.finish()
    if receipts.error:
        print(f"pull_records: this run's record is incomplete: {receipts.error}", file=sys.stderr)
    return manifest


def _pull(
    host: str,
    folder: Path,
    device: str,
    remote_data_dir: str,
    run: Runner,
    clock: Callable[[], datetime],
    receipts: Receipts,
) -> dict[str, Any]:
    receipts.probe("before", _ssh(host))
    command = " ".join(
        ["python3", "-", shlex.quote(remote_data_dir), *(shlex.quote(name) for name in FILES)]
    )
    made = json.loads(run([*_ssh(host), command], REMOTE_SCRIPT.encode("utf-8")))
    work = str(made["work"])
    manifest_path = folder / MANIFEST
    try:
        previous = json.loads(manifest_path.read_text(encoding="utf-8"))
        files: dict[str, Any] = dict(previous.get("files", {}))
    except (OSError, ValueError):
        files = {}
    errors: dict[str, str] = {}
    try:
        for name in FILES:
            entry = made["files"].get(name, {"error": "not reported"})
            if "error" in entry:
                errors[name] = str(entry["error"])
                receipts.file_failed(name, errors[name])
                continue
            receipts.remote(name, entry)
            incoming = folder / f".{name}.incoming"
            receipts.stage(name, "requested")
            content = run([*_ssh(host), f"cat {shlex.quote(entry['copy'])}"], None)
            receipts.stage(name, "received")
            incoming.write_bytes(content)
            receipts.stage(name, "saved")
            try:
                _check_copy(incoming, str(entry["sha256"]))
            except PullError as exc:
                incoming.unlink(missing_ok=True)
                errors[name] = str(exc)
                receipts.file_failed(name, errors[name])
                continue
            receipts.stage(name, "verified")
            os.replace(incoming, folder / name)
            receipts.stage(name, "replaced")
            files[name] = {
                "snapshot_at_utc": entry["snapshot_at_utc"],
                "bytes": entry["bytes"],
                "sha256": entry["sha256"],
                "source_path": entry["source_path"],
                **receipts.copied(name),
            }
    finally:
        run([*_ssh(host), f"rm -rf -- {shlex.quote(work)}"], None)
    receipts.probe("after", _ssh(host))
    manifest = {
        "kind": "siw_record_pull",
        "schema_version": "0.2",
        "device": device,
        "host": host,
        "remote_hostname": made.get("hostname"),
        "pulled_at_utc": _utc(clock()),
        "files": files,
        "errors": errors,
        "run_id": receipts.run_id,
        "clock": receipts.clock(),
        "receipts": receipts.summary(),
    }
    temporary = folder / f".{MANIFEST}.incoming"
    temporary.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporary, manifest_path)
    return manifest


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m services.collector.pull_records",
        description="Copy the mini PC's market-hours records to this Mac (ADR 0059 §2).",
    )
    parser.add_argument("--host", required=True, help="SSH destination of the mini PC")
    parser.add_argument("--device", default="mini-pc", help="folder name under pulled/")
    parser.add_argument("--data-dir", type=Path, help="defaults to SIW_DATA_DIR")
    parser.add_argument(
        "--remote-data-dir",
        default=REMOTE_DATA_DIR,
        help=f"the mini PC's data dir, relative to its home (default {REMOTE_DATA_DIR})",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    data_dir = args.data_dir or (
        Path(os.environ["SIW_DATA_DIR"]) if os.environ.get("SIW_DATA_DIR") else None
    )
    if data_dir is None:
        print("pull_records: set SIW_DATA_DIR or pass --data-dir", file=sys.stderr)
        return 2
    if not args.device.replace("-", "").replace("_", "").isalnum():
        print("pull_records: --device takes letters, digits, - and _", file=sys.stderr)
        return 2
    try:
        manifest = pull(
            args.host, data_dir, device=args.device, remote_data_dir=args.remote_data_dir
        )
    except (PullError, subprocess.TimeoutExpired, ValueError, KeyError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)[:500]}, ensure_ascii=False))
        return 1
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 1 if manifest["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
