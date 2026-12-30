"""The LaunchAgent that pulls the mini PC's records (ADR 0059 §2). launchctl is faked."""

from __future__ import annotations

import plistlib
from collections.abc import Sequence
from pathlib import Path

import pytest

from services.collector.launchd import (
    FILL_LABEL,
    LABEL,
    agent,
    fill_agent,
    install,
    main,
    status,
    uninstall,
)


def plist_for(tmp_path: Path) -> dict[str, object]:
    return agent(
        tmp_path / "app" / ".venv" / "bin" / "python",
        tmp_path / "app",
        tmp_path / "data",
        "192.0.2.10",
        300,
        tmp_path / "pull-records.log",
    )


class FakeLaunchctl:
    def __init__(self, fail: str | None = None) -> None:
        self.calls: list[list[str]] = []
        self.fail = fail

    def __call__(self, arguments: Sequence[str]) -> tuple[bool, str]:
        self.calls.append(list(arguments))
        if arguments[0] == self.fail:
            return False, "boom"
        if arguments[0] == "print":
            return True, "\tstate = not running\n\truns = 3\n\tlast exit code = 0\n"
        return True, ""


def test_the_agent_runs_the_puller_on_a_timer_without_keys(tmp_path: Path) -> None:
    plist = plist_for(tmp_path)
    assert plist["Label"] == LABEL
    assert plist["ProgramArguments"] == [
        str(tmp_path / "app" / ".venv" / "bin" / "python"),
        "-m",
        "services.collector.pull_records",
        "--host",
        "192.0.2.10",
        "--data-dir",
        str(tmp_path / "data"),
    ]
    assert plist["StartInterval"] == 300 and plist["RunAtLoad"] is True
    assert "KeepAlive" not in plist and "EnvironmentVariables" not in plist


def test_install_writes_the_plist_and_bootstraps_it(tmp_path: Path) -> None:
    path, launchctl = tmp_path / "agents" / f"{LABEL}.plist", FakeLaunchctl()
    assert (
        install(plist_for(tmp_path), path=path, log=tmp_path / "logs/x.log", launchctl=launchctl)
        == []
    )
    assert plistlib.loads(path.read_bytes())["Label"] == LABEL
    assert [call[0] for call in launchctl.calls] == ["bootout", "enable", "bootstrap"]
    assert launchctl.calls[-1][-1] == str(path)
    report = status(path=path, launchctl=launchctl)
    assert report["installed"] and report["runs"] == "3" and report["last exit code"] == "0"


def test_a_failed_bootstrap_is_reported(tmp_path: Path) -> None:
    path = tmp_path / f"{LABEL}.plist"
    problems = install(
        plist_for(tmp_path), path=path, log=tmp_path / "x.log", launchctl=FakeLaunchctl("bootstrap")
    )
    assert problems == ["launchctl bootstrap: boom"]


def test_uninstall_removes_the_plist(tmp_path: Path) -> None:
    path = tmp_path / f"{LABEL}.plist"
    path.write_bytes(b"x")
    assert uninstall(path=path, launchctl=FakeLaunchctl()) == []
    assert not path.exists()


def test_print_needs_a_deployment_and_an_absolute_data_dir(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["print", "--host", "h", "--repo", str(tmp_path), "--data-dir", "/d"]) == 2
    repo = tmp_path / "app"
    (repo / "services" / "collector").mkdir(parents=True)
    (repo / "services" / "collector" / "pull_records.py").write_text("")
    python = repo / ".venv" / "bin" / "python"
    python.parent.mkdir(parents=True)
    python.write_text("")
    assert main(["print", "--host", "h", "--repo", str(repo), "--data-dir", "rel"]) == 2
    assert (
        main(["print", "--host", "h", "--repo", str(repo), "--data-dir", "/d", "--interval", "5"])
        == 2
    )
    assert main(["print", "--host", "h", "--repo", str(repo), "--data-dir", "/d"]) == 0
    assert "services.collector.pull_records" in capsys.readouterr().out


def test_the_fill_agent_runs_daily_and_names_only_the_settings_file(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    plist = fill_agent(
        tmp_path / "python", tmp_path, tmp_path / "data", env_file, (10, 30), tmp_path / "x.log"
    )
    assert plist["StartCalendarInterval"] == {"Hour": 10, "Minute": 30}
    assert plist["ProgramArguments"][2:] == [
        "-m",
        "services.collector",
        "fill-candidates",
        "--data-dir",
        str(tmp_path / "data"),
        "--env-file",
        str(env_file),
    ]
    assert "EnvironmentVariables" not in plist and "StartInterval" not in plist

    path, launchctl = tmp_path / f"{FILL_LABEL}.plist", FakeLaunchctl()
    assert install(plist, path=path, log=tmp_path / "x.log", launchctl=launchctl) == []
    assert all(LABEL not in part for call in launchctl.calls for part in call)
    assert uninstall(path=path, launchctl=launchctl, label=FILL_LABEL) == []
    assert launchctl.calls[-1][1].endswith(FILL_LABEL)
