"""Restricted SSH "kill switch on" command (ADR 0066): on only, fixed replies."""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from services.control.remote_halt import turn_on
from services.live_trading.store import LiveOrderStore
from services.paper_trading.store import PaperOrderStore

NOW = datetime(2026, 12, 8, 15, 0, tzinfo=timezone.utc)


def env(data_dir: Path, word: str, client: str = "10.0.0.5 51000 22") -> dict[str, str]:
    return {"SSH_ORIGINAL_COMMAND": word, "SIW_DATA_DIR": str(data_dir), "SSH_CLIENT": client}


@pytest.mark.parametrize(
    ("word", "store_class"), [("paper", PaperOrderStore), ("live", LiveOrderStore)]
)
def test_the_named_switch_is_turned_on_and_recorded(
    tmp_path: Path, word: str, store_class: type[PaperOrderStore]
) -> None:
    store = store_class(tmp_path)
    reply = turn_on(env(tmp_path, word), lambda: NOW)
    assert reply == {"result": "engaged", "account": word, "at_utc": "2026-12-08T15:00:00Z"}
    assert store.status()["halted"] is True
    with store._connect() as db:
        event = db.execute("SELECT event, source FROM control_events").fetchone()
    assert tuple(event) == ("halt", "ssh-forced from 10.0.0.5")
    # Only that runner's switch: the other ledger is untouched.
    other = LiveOrderStore if store_class is PaperOrderStore else PaperOrderStore
    assert not (tmp_path / other.database_name).exists()


def test_a_second_request_changes_nothing(tmp_path: Path) -> None:
    PaperOrderStore(tmp_path)
    turn_on(env(tmp_path, "paper"), lambda: NOW)
    assert turn_on(env(tmp_path, "paper"), lambda: NOW)["result"] == "already_on"


@pytest.mark.parametrize(
    "word", ["", "off", "release", "PAPER", "paper live", "paper --release", "live; rm -rf /"]
)
def test_anything_but_one_known_word_is_refused_and_not_echoed(tmp_path: Path, word: str) -> None:
    store = PaperOrderStore(tmp_path)
    LiveOrderStore(tmp_path)
    reply = turn_on(env(tmp_path, word), lambda: NOW)
    assert reply == {"result": "refused", "account": None, "at_utc": "2026-12-08T15:00:00Z"}
    assert store.status()["halted"] is False


def test_it_cannot_turn_a_switch_off(tmp_path: Path) -> None:
    store = PaperOrderStore(tmp_path)
    store.halt("pressed", source="app")
    for word in ("off", "release", "paper"):
        turn_on(env(tmp_path, word), lambda: NOW)
    assert store.status()["halted"] is True


def test_a_missing_ledger_is_a_failure_and_is_not_created(tmp_path: Path) -> None:
    reply = turn_on(env(tmp_path, "live"), lambda: NOW)
    assert reply["result"] == "failed" and reply["account"] == "live"
    assert not (tmp_path / LiveOrderStore.database_name).exists()
    assert turn_on({"SSH_ORIGINAL_COMMAND": "paper"}, lambda: NOW)["result"] == "failed"


def test_the_module_prints_one_json_line_with_the_exit_code(tmp_path: Path) -> None:
    PaperOrderStore(tmp_path)
    done = subprocess.run(
        [sys.executable, "-m", "services.control.remote_halt"],
        env={**env(tmp_path, "paper"), "PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0
    assert json.loads(done.stdout)["result"] == "engaged"
    refused = subprocess.run(
        [sys.executable, "-m", "services.control.remote_halt"],
        env={**env(tmp_path, "off"), "PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
    )
    assert refused.returncode == 2 and json.loads(refused.stdout)["result"] == "refused"
