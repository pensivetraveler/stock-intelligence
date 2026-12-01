"""Pull the mini PC's records on a timer, as a macOS LaunchAgent (ADR 0059 §2, step 2).

`python -m services.collector.launchd install|uninstall|status|print --host <mini PC>`

One agent, `com.siw.collector.pull-records`, runs `services.collector.pull_records` every
`--interval` seconds (default 300) and once at login. It only reads on the mini PC (a
temporary SQLite backup, removed after the copy); the collectors there are not touched, and
nothing on this Mac connects to Kiwoom or Alpaca. launchd starts no second run while one is
still going. The plist names the deployment, its Python and the data dir only; no keys.

Run it from the deployment the resident API uses (`~/.local/share/siw/collector-app`), so the
puller and the reader are the same code.
"""

from __future__ import annotations

import argparse
import os
import platform
import plistlib
import subprocess
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

LABEL = "com.siw.collector.pull-records"
DEFAULT_INTERVAL = 300
MIN_INTERVAL = 60

Launchctl = Callable[[Sequence[str]], tuple[bool, str]]


def agent_path(home: Path | None = None) -> Path:
    return (home or Path.home()) / "Library" / "LaunchAgents" / f"{LABEL}.plist"


def log_path(home: Path | None = None) -> Path:
    return (home or Path.home()) / "Library" / "Logs" / "siw" / "pull-records.log"


def agent(
    python: Path, repo: Path, data_dir: Path, host: str, interval: int, log: Path
) -> dict[str, Any]:
    """The LaunchAgent as a plist dictionary."""
    return {
        "Label": LABEL,
        "ProgramArguments": [
            str(python),
            "-m",
            "services.collector.pull_records",
            "--host",
            host,
            "--data-dir",
            str(data_dir),
        ],
        "WorkingDirectory": str(repo),
        "StartInterval": interval,
        "RunAtLoad": True,
        "ProcessType": "Background",
        "StandardOutPath": str(log),
        "StandardErrorPath": str(log),
    }


def _launchctl(arguments: Sequence[str]) -> tuple[bool, str]:
    done = subprocess.run(
        ["launchctl", *arguments], capture_output=True, text=True, timeout=30, check=False
    )
    return done.returncode == 0, done.stdout + done.stderr


def _domain() -> str:
    return f"gui/{os.getuid()}"


def install(
    plist: dict[str, Any], *, path: Path, log: Path, launchctl: Launchctl = _launchctl
) -> list[str]:
    """Write the plist and (re)load it; it runs once now and then every interval."""
    path.parent.mkdir(parents=True, exist_ok=True)
    log.parent.mkdir(parents=True, exist_ok=True)
    launchctl(["bootout", f"{_domain()}/{LABEL}"])  # not loaded yet is fine
    path.write_bytes(plistlib.dumps(plist))
    launchctl(["enable", f"{_domain()}/{LABEL}"])
    ok, output = launchctl(["bootstrap", _domain(), str(path)])
    return [] if ok else [f"launchctl bootstrap: {output.strip()}"]


def uninstall(*, path: Path, launchctl: Launchctl = _launchctl) -> list[str]:
    ok, output = launchctl(["bootout", f"{_domain()}/{LABEL}"])
    problems = [] if ok or not path.is_file() else [f"launchctl bootout: {output.strip()}"]
    path.unlink(missing_ok=True)
    return problems


def status(*, path: Path, launchctl: Launchctl = _launchctl) -> dict[str, object]:
    ok, output = launchctl(["print", f"{_domain()}/{LABEL}"])
    fields = {}
    for line in output.splitlines():
        key, _, value = line.strip().partition(" = ")
        if key in ("state", "last exit code", "runs"):
            fields[key] = value
    return {"label": LABEL, "installed": path.is_file(), "loaded": ok, **fields}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m services.collector.launchd")
    parser.add_argument("action", choices=("install", "uninstall", "status", "print"))
    parser.add_argument("--host", help="SSH destination of the mini PC (install, print)")
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="default: current dir")
    parser.add_argument("--data-dir", type=Path, help="default: SIW_DATA_DIR")
    parser.add_argument("--python", type=Path, help="default: <repo>/.venv/bin/python")
    parser.add_argument("--interval", type=int, default=DEFAULT_INTERVAL, help="seconds")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    path, log = agent_path(), log_path()
    if args.action == "status":
        print(status(path=path))
        return 0
    if args.action == "uninstall":
        problems = uninstall(path=path)
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1 if problems else 0

    repo = args.repo.expanduser().resolve()
    if not (repo / "services" / "collector" / "pull_records.py").is_file():
        print(f"not a deployment with pull_records: {repo}", file=sys.stderr)
        return 2
    if not args.host:
        print("--host is required", file=sys.stderr)
        return 2
    data_dir = args.data_dir or (
        Path(os.environ["SIW_DATA_DIR"]) if os.environ.get("SIW_DATA_DIR") else None
    )
    if data_dir is None or not data_dir.is_absolute():
        print("pass an absolute --data-dir (or SIW_DATA_DIR)", file=sys.stderr)
        return 2
    python = (args.python or repo / ".venv" / "bin" / "python").expanduser()
    if not python.is_file():
        print(f"python not found: {python}", file=sys.stderr)
        return 2
    if args.interval < MIN_INTERVAL:
        print(f"--interval is at least {MIN_INTERVAL} seconds", file=sys.stderr)
        return 2
    plist = agent(python, repo, data_dir, args.host, args.interval, log)
    if args.action == "print":
        print(f"# {path}")
        print(plistlib.dumps(plist).decode("utf-8"))
        return 0
    if platform.system() != "Darwin":
        print("install is for the Mac (ADR 0059 §2); use print to inspect", file=sys.stderr)
        return 2
    problems = install(plist, path=path, log=log)
    for problem in problems:
        print(problem, file=sys.stderr)
    print(status(path=path))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
