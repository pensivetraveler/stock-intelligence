"""Turn a kill switch on from a restricted SSH key — never off (ADR 0066).

The mini-PC's `authorized_keys` runs this for one dedicated key only:

    command="/path/to/repo/scripts/siw-kill-on",restrict ssh-ed25519 AAAA… siw-kill-on

so the client cannot choose any other command, open a shell or forward ports. The word the
client sends (`ssh -i key host paper`) arrives as `SSH_ORIGINAL_COMMAND` and must be exactly
`paper` or `live`. Anything else — `off`, `release`, extra words, options — is refused.

It turns that runner's kill switch on through the store's own `halt` (new orders stop and
the runner disarms; resting orders and protective exits are left as ADR 0037/0044 say),
which records the time and `source` in `control_events`. Nothing is sent to any broker.

One JSON line goes to stdout; the exit code says the same:
    engaged     0   the switch was off and is now on
    already_on  0   it was already on; nothing changed
    refused     2   the word was not `paper` or `live`
    failed      1   no ledger at SIW_DATA_DIR, or the store could not be written
"""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Callable, Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from services.live_trading.store import LiveOrderStore
from services.paper_trading.store import PaperOrderStore

SOURCE = "ssh-forced"
REASON = "kill switch turned on over the restricted SSH key"
STORES: dict[str, type[PaperOrderStore]] = {"paper": PaperOrderStore, "live": LiveOrderStore}
EXIT_CODES = {"engaged": 0, "already_on": 0, "refused": 2, "failed": 1}


def _utc(now: datetime) -> str:
    return now.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def turn_on(
    env: Mapping[str, str],
    now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
) -> dict[str, Any]:
    """Read the request from the SSH environment and turn the named kill switch on."""
    at = _utc(now())
    words = env.get("SSH_ORIGINAL_COMMAND", "").split()
    account = words[0] if len(words) == 1 else None
    if account not in STORES:
        # Never echo what was sent: the reply stays one of the fixed results.
        return {"result": "refused", "account": None, "at_utc": at}
    data_dir = env.get("SIW_DATA_DIR", "").strip()
    store_class = STORES[account]
    if not data_dir or not (Path(data_dir) / store_class.database_name).is_file():
        # Opening a store creates its ledger; a missing one means the wrong host or path.
        return {"result": "failed", "account": account, "at_utc": at, "error": "no ledger"}
    try:
        store = store_class(Path(data_dir))
        if store.status()["halted"]:
            return {"result": "already_on", "account": account, "at_utc": at}
        client = env.get("SSH_CLIENT", "").split()
        origin = f"{SOURCE} from {client[0]}" if client else SOURCE
        store.halt(REASON, source=origin)
        if not store.status()["halted"]:
            return {"result": "failed", "account": account, "at_utc": at, "error": "not halted"}
    except Exception as exc:  # the caller only needs to know it did not hold
        return {
            "result": "failed",
            "account": account,
            "at_utc": at,
            "error": type(exc).__name__,
        }
    return {"result": "engaged", "account": account, "at_utc": at}


def main() -> int:
    reply = turn_on(os.environ)
    print(json.dumps(reply, separators=(",", ":")))
    return EXIT_CODES[reply["result"]]


if __name__ == "__main__":
    sys.exit(main())
