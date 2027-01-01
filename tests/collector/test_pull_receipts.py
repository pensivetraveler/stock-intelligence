"""The record of each pull: IDs, step times, the clock range and failures. No SSH is opened."""

from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

from services.collector import pull_receipts
from services.collector.halt_watch import StatusWatchStore
from services.collector.pull_receipts import clock_range, elapsed, probe_clock
from services.collector.pull_records import FILES, PullError, pull
from services.screening.record_copies import CONDITION_FILE, STATUS_FILE, record_files
from tests.collector.test_pull_records import PULLED, FakeSsh, local_probe, remote_record

MS = 1_000_000
AT = 1_800_000_000_000 * MS


def reading(utc_ms: float, mono_ms: float | None = None) -> dict[str, int]:
    mono = utc_ms if mono_ms is None else mono_ms
    return {"utc_ns": AT + round(utc_ms * MS), "mono_ns": round((mono + 10_000) * MS)}


def asked(
    sent: float, out: float, back: float, offset: float, boot: str = "a", step: float = 0
) -> dict[str, Any]:
    """A probe of one question; `offset` is the mini PC's clock minus this Mac's (ms)."""
    there = sent + out
    return {
        "boot_id": boot,
        "samples": [
            {
                "local_sent": reading(sent),
                "remote_received": reading(there + offset + step, there),
                "remote_responded": reading(there + offset + step, there),
                "local_received": reading(there + back),
            }
        ],
    }


def rows(data_dir: Path) -> list[dict[str, Any]]:
    folder = data_dir / "screeners" / "pulled" / "mini-pc" / "attempts"
    return [
        json.loads(line)
        for path in sorted(folder.glob("*.jsonl"))
        for line in path.read_text(encoding="utf-8").splitlines()
    ]


@pytest.fixture
def home(tmp_path: Path) -> Path:
    home = tmp_path / "remote-home"
    remote_record(home)
    StatusWatchStore.in_data_dir(home / "stock-intelligence" / "data").close()
    return home


@pytest.mark.parametrize("offset", [-250.0, 0.0, 250.0])
@pytest.mark.parametrize(("out", "back"), [(1.0, 9.0), (9.0, 1.0), (5.0, 5.0)])
def test_the_range_holds_the_true_difference_however_the_delay_splits(
    offset: float, out: float, back: float
) -> None:
    clock = clock_range(asked(0, out, back, offset), asked(4_000, out, back, offset))
    assert clock["status"] == "bounded"
    assert clock["low_ns"] <= offset * MS <= clock["high_ns"]
    assert clock["high_ns"] - clock["low_ns"] == pytest.approx((out + back) * MS, abs=2)


def test_a_slow_question_does_not_widen_a_probe_that_also_has_a_quick_one() -> None:
    both = asked(0, 2, 2, 30)
    both["samples"] += asked(10, 400, 400, 30)["samples"]
    clock = clock_range(both, asked(4_000, 2, 2, 30))
    assert clock["high_ns"] - clock["low_ns"] == pytest.approx(4 * MS, abs=2)


@pytest.mark.parametrize(
    ("before", "after", "reasons"),
    [
        (None, asked(0, 1, 1, 0), ["no_sample_before"]),
        (asked(0, 1, 1, 0), {"boot_id": None, "samples": []}, ["no_sample_after"]),
        (None, None, ["no_sample_before", "no_sample_after"]),
        (asked(0, 1, 1, 0), asked(9, 1, 1, 0, boot="b"), ["remote_rebooted"]),
        (asked(0, 1, 1, 0), asked(9, 1, 1, 0, step=80), ["remote_clock_step_or_sleep"]),
    ],
)
def test_the_range_is_unknown_with_a_reason(before: Any, after: Any, reasons: list[str]) -> None:
    clock = clock_range(before, after)
    assert clock == {"status": "unknown", "low_ns": None, "high_ns": None, "reasons": reasons}


def test_a_step_between_the_probes_shows_in_the_other_readings_of_the_run() -> None:
    probes = asked(0, 1, 1, 0), asked(4_000, 1, 1, 0)
    # The Mac slept: UTC went on for a second while its monotonic clock stood still.
    clock = clock_range(*probes, local=[reading(3_000, 2_000)])
    assert clock["reasons"] == ["local_clock_step_or_sleep"]
    # A smaller movement widens the range on both sides instead.
    clock = clock_range(*probes, local=[reading(2_010, 2_000)])
    assert (clock["low_ns"], clock["high_ns"]) == (-11 * MS, 11 * MS)


def test_the_delay_is_separated_from_the_clock_difference() -> None:
    # The mini PC's clock is 250 ms ahead; the copy took 100 ms, so it seems to arrive early.
    clock = clock_range(asked(0, 1, 1, 250), asked(4_000, 1, 1, 250))
    delay = elapsed(reading(1_250), reading(1_100), clock)
    assert delay["raw_ns"] == -150 * MS
    assert delay["low_ns"] <= 100 * MS <= delay["high_ns"]
    assert delay["high_ns"] - delay["low_ns"] == 2 * MS

    unknown = elapsed(reading(1_250), reading(1_100), clock_range(None, None))
    assert (unknown["low_ns"], unknown["reasons"]) == (None, ["clock_range_unknown"])
    assert unknown["raw_ns"] == -150 * MS
    assert elapsed(None, reading(0), clock)["reasons"] == ["missing_reading"]
    assert elapsed(reading(9_000), reading(0), clock)["reasons"] == ["contradicts_event_order"]


def test_a_run_records_its_ids_times_and_clock_range(home: Path, tmp_path: Path) -> None:
    data_dir = tmp_path / "mac-data"
    ssh = FakeSsh(home)
    manifests = [
        pull("minipc.test", data_dir, run=ssh, clock=lambda: PULLED, probe=local_probe)
        for _ in range(2)
    ]
    started, finished, *second = rows(data_dir)
    assert [started["event"], finished["event"]] == ["started", "finished"]
    assert started["run_id"] == finished["run_id"] == manifests[0]["run_id"]
    assert {row["run_id"] for row in second} == {manifests[1]["run_id"]} != {started["run_id"]}
    assert (finished["outcome"], finished["error"], finished["record_error"]) == ("ok", None, None)
    # Both clocks are this machine's here, so the true difference is 0.
    assert finished["clock"]["status"] == "bounded"
    assert finished["clock"]["low_ns"] <= 0 <= finished["clock"]["high_ns"]
    for name in FILES:
        item = finished["files"][name]
        assert (item["outcome"], item["attempt_no"]) == ("replaced", 1)
        times = [item["stages"][stage]["mono_ns"] for stage in pull_receipts.STAGES]
        assert times == sorted(times)
        assert item["remote"]["backup_completed"]["utc_ns"] <= item["stages"]["received"]["utc_ns"]
        assert item["delays"]["backup_completed_to_received"]["status"] == "bounded"
        entry = manifests[0]["files"][name]
        assert (entry["run_id"], entry["attempt_id"]) == (started["run_id"], item["attempt_id"])
        assert entry["received_at_utc"] <= entry["verified_at_utc"] <= entry["replaced_at_utc"]
    assert manifests[0]["receipts"]["status"] == "recording"
    # The API's reader takes the new manifest as it took the old one.
    (copy,) = record_files(data_dir, CONDITION_FILE)
    assert (copy.device, copy.pulled_at_utc) == ("mini-pc", PULLED)


def test_a_damaged_file_is_recorded_as_failed_and_the_kept_copy_keeps_its_ids(
    home: Path, tmp_path: Path
) -> None:
    ssh = FakeSsh(home)
    first = pull("h", tmp_path, run=ssh, probe=local_probe)
    ssh.corrupt = True
    second = pull("h", tmp_path, run=ssh, probe=local_probe)
    finished = rows(tmp_path)[-1]
    item = finished["files"][CONDITION_FILE]
    assert finished["outcome"] == "partial" and "sha256" in item["error"]
    assert (item["outcome"], item["last_stage"]) == ("failed", "saved")
    assert item["previous_copy_kept"] is True and item["stages"]["verified"] is None
    assert second["files"] == first["files"] and second["run_id"] != first["run_id"]


def test_a_run_that_cannot_reach_the_mini_pc_is_recorded(tmp_path: Path) -> None:
    def refused(_arguments: Sequence[str], _stdin: bytes | None = None) -> Any:
        raise PullError("ssh exited 255: no route")

    with pytest.raises(PullError, match="no route"):
        pull("h", tmp_path, run=refused, probe=refused)
    finished = rows(tmp_path)[-1]
    assert (finished["outcome"], finished["error"]) == (
        "failed",
        "PullError: ssh exited 255: no route",
    )
    assert finished["clock"]["status"] == "unknown"
    assert finished["probes"]["before"]["error"] == "PullError"
    assert {item["outcome"] for item in finished["files"].values()} == {"not_started"}


def test_a_connection_lost_during_a_file_is_recorded(home: Path, tmp_path: Path) -> None:
    ssh = FakeSsh(home)

    def lost(arguments: Sequence[str], stdin: bytes | None) -> bytes:
        if arguments[-1].startswith("cat") and STATUS_FILE in arguments[-1]:
            raise PullError("ssh exited 255: closed")
        return ssh(arguments, stdin)

    with pytest.raises(PullError):
        pull("h", tmp_path, run=lost, probe=local_probe)
    files = rows(tmp_path)[-1]["files"]
    assert files[CONDITION_FILE]["outcome"] == "replaced"
    item = files[STATUS_FILE]
    assert (item["outcome"], item["last_stage"]) == ("failed", "requested")
    assert item["previous_copy_kept"] is False


def test_the_copy_goes_on_when_the_clock_cannot_be_asked(home: Path, tmp_path: Path) -> None:
    def no_probe(_ssh: Sequence[str]) -> dict[str, Any]:
        raise OSError("no python")

    manifest = pull("h", tmp_path, run=FakeSsh(home), probe=no_probe)
    assert manifest["errors"] == {} and set(manifest["files"]) == set(FILES)
    assert manifest["clock"]["reasons"] == ["no_sample_before", "no_sample_after"]
    delay = rows(tmp_path)[-1]["files"][CONDITION_FILE]["delays"]["backup_completed_to_received"]
    assert (delay["status"], delay["reasons"]) == ("unknown", ["clock_range_unknown"])


@pytest.mark.parametrize("answer", [{"samples": 3}, {"samples": [None]}, {"samples": [{}]}, {}])
def test_the_copy_goes_on_when_the_clock_answer_is_nonsense(
    answer: dict[str, Any], home: Path, tmp_path: Path
) -> None:
    manifest = pull("h", tmp_path, run=FakeSsh(home), probe=lambda _ssh: answer)
    assert manifest["errors"] == {} and manifest["clock"]["status"] == "unknown"


def test_the_copy_goes_on_when_the_record_cannot_be_written(
    home: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "screeners" / "pulled" / "mini-pc"
    folder.mkdir(parents=True)
    (folder / "attempts").write_text("a file where the folder should be")
    manifest = pull("h", tmp_path, run=FakeSsh(home), probe=local_probe)
    assert manifest["errors"] == {} and (folder / CONDITION_FILE).is_file()
    assert manifest["receipts"]["status"] == "unknown"
    assert "record is incomplete" in capsys.readouterr().err


def test_a_line_cut_off_by_an_earlier_run_is_kept_apart(home: Path, tmp_path: Path) -> None:
    month = datetime.now(timezone.utc).strftime("%Y-%m")
    path = tmp_path / "screeners" / "pulled" / "mini-pc" / "attempts" / f"{month}.jsonl"
    path.parent.mkdir(parents=True)
    path.write_text('{"event": "star')
    pull("h", tmp_path, run=FakeSsh(home), probe=local_probe)
    fragment, *lines = path.read_text(encoding="utf-8").splitlines()
    assert fragment == '{"event": "star'
    assert [json.loads(line)["event"] for line in lines] == ["started", "finished"]


def test_a_silent_mini_pc_does_not_hold_the_copy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pull_receipts, "PROBE_TIMEOUT_SECONDS", 0.2)
    with pytest.raises(ConnectionError):
        probe_clock(["sh", "-c", "exec sleep 30"])
