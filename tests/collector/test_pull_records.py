"""Pulling the mini PC's records (ADR 0059 §2). The "remote" is a folder on this machine:
the remote script runs here with that folder as its home, and no SSH is opened."""

from __future__ import annotations

import json
import os
import shlex
import sqlite3
import subprocess
import sys
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

from services.collector.condition_watch import ConditionWatchStore
from services.collector.pull_receipts import probe_clock
from services.collector.pull_records import pull
from services.market_data.kiwoom_conditions import ConditionTicker
from services.screening.record_copies import CONDITION_FILE, STATUS_FILE
from tests.screening.test_screening import CONDITION, at

PULLED = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)


class FakeSsh:
    """Runs what `pull` would send over SSH against `home`, and remembers the commands."""

    def __init__(self, home: Path) -> None:
        self.home = home
        self.commands: list[str] = []
        self.corrupt = False

    def __call__(self, arguments: Sequence[str], stdin: bytes | None) -> bytes:
        assert list(arguments[:5]) == ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10"]
        command = arguments[-1]
        self.commands.append(command)
        words = shlex.split(command)
        if words[:2] == ["python3", "-"]:
            done = subprocess.run(
                [sys.executable, "-", *words[2:]],
                input=stdin,
                capture_output=True,
                check=True,
                env={**os.environ, "HOME": str(self.home)},
            )
            return done.stdout
        if words[0] == "cat":
            data = Path(words[1]).read_bytes()
            return data[:-10] + b"x" * 10 if self.corrupt else data
        if words[:2] == ["rm", "-rf"]:
            subprocess.run(words, check=True)
            return b""
        raise AssertionError(command)


def local_probe(_ssh: Sequence[str]) -> dict[str, Any]:
    """The real clock question, asked of this machine's own python3."""
    return probe_clock(["sh", "-c"])


def remote_record(home: Path) -> Path:
    data = home / "stock-intelligence" / "data"
    store = ConditionWatchStore.in_data_dir(data)
    store.start(CONDITION, "real", at(1), (ConditionTicker("AAPL", "ND"),))
    store.close()
    return data / "screeners" / CONDITION_FILE


def test_pull_copies_the_record_beside_the_macs_own_file(tmp_path: Path) -> None:
    home, data_dir = tmp_path / "remote-home", tmp_path / "mac-data"
    source = remote_record(home)
    before = source.read_bytes()
    own = data_dir / "screeners" / CONDITION_FILE
    own.parent.mkdir(parents=True)
    own.write_bytes(b"this Mac's record")
    ssh = FakeSsh(home)

    manifest = pull("minipc.test", data_dir, run=ssh, clock=lambda: PULLED, probe=local_probe)

    copy = data_dir / "screeners" / "pulled" / "mini-pc" / CONDITION_FILE
    rows = sqlite3.connect(f"file:{copy}?mode=ro", uri=True).execute(
        "SELECT condition_name FROM watches"
    )
    assert rows.fetchall() == [(CONDITION.name,)]
    assert own.read_bytes() == b"this Mac's record"  # never overwritten
    assert source.read_bytes() == before  # the source was only read
    entry = manifest["files"][CONDITION_FILE]
    assert entry["source_path"] == str(source) and len(entry["sha256"]) == 64
    assert manifest["pulled_at_utc"] == "2026-12-01T12:00:00.000Z"
    assert manifest["errors"] == {STATUS_FILE: "missing"}
    on_disk = json.loads((copy.parent / "pull.json").read_text(encoding="utf-8"))
    assert on_disk == manifest
    # The temporary backup on the mini PC is removed.
    work = shlex.split(ssh.commands[-1])[-1]
    assert ssh.commands[-1].startswith("rm -rf") and not Path(work).exists()


def test_a_damaged_transfer_keeps_the_previous_copy(tmp_path: Path) -> None:
    home, data_dir = tmp_path / "remote-home", tmp_path / "mac-data"
    remote_record(home)
    ssh = FakeSsh(home)
    first = pull("minipc.test", data_dir, run=ssh, clock=lambda: PULLED, probe=local_probe)
    copy = data_dir / "screeners" / "pulled" / "mini-pc" / CONDITION_FILE
    kept = copy.read_bytes()

    ssh.corrupt = True
    second = pull("minipc.test", data_dir, run=ssh, clock=lambda: PULLED, probe=local_probe)
    assert copy.read_bytes() == kept
    assert "sha256" in second["errors"][CONDITION_FILE]
    # The manifest still describes the copy that is there.
    assert second["files"][CONDITION_FILE] == first["files"][CONDITION_FILE]
    assert not list(copy.parent.glob(".*.incoming"))


@pytest.mark.parametrize("device", ["../x", "a b"])
def test_device_names_stay_inside_the_pulled_folder(device: str, tmp_path: Path) -> None:
    from services.collector.pull_records import main

    assert main(["--host", "h", "--device", device, "--data-dir", str(tmp_path)]) == 2
