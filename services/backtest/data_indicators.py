"""Rule operands whose values come from outside the run's bars (ADR 0057).

`surge_hold` (시세 유지선·피보나치, 2026-12-04 사용자 결정): the hold line and the
Fibonacci retracement from the window's running high, per session, inside each surge hold
window found from the condition record (`services.screening.surge_hold`). A session's
values use that session and earlier ones only. They exist only where the condition record
does (from 2026-11-20) and only on daily runs.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

SURGE_HOLD = "surge_hold"
#: Output key per retracement ratio (0 = the window high, 1 = the hold line).
SURGE_HOLD_RATIOS: dict[str, str] = {
    "0": "high",
    "0.236": "f236",
    "0.382": "f382",
    "0.5": "f500",
    "0.618": "f618",
    "0.786": "f786",
    "1": "hold",
}
#: `cover`: the window high, only on the sessions of a short-covering window (5 trading
#: days from the latest new high, ADR 0057); absent elsewhere, so a condition on it holds
#: only inside such a window.
SURGE_HOLD_OUTPUTS = ("hold", "high", "f236", "f382", "f500", "f618", "f786", "cover")
DATA_INDICATORS: dict[str, tuple[str, ...]] = {SURGE_HOLD: SURGE_HOLD_OUTPUTS}
#: The run timeframe a data indicator needs.
DATA_TIMEFRAME = "1d"


def _operands(condition: Any) -> Iterator[dict[str, Any]]:
    if not isinstance(condition, dict):
        return
    for group in ("all", "any"):
        if group in condition:
            for item in condition[group]:
                yield from _operands(item)
            return
    for side in ("left", "right"):
        operand = condition.get(side)
        # `mult` and `offset` sit beside the operand's own fields; nothing nests deeper.
        if isinstance(operand, dict):
            yield operand


def data_indicators_used(definition: dict[str, Any]) -> set[str]:
    """The data indicators a rules definition reads (entry, exit or setup conditions)."""
    setup = definition.get("setup")
    conditions = (
        (definition.get("entry"), definition.get("exit"))
        if not isinstance(setup, dict)
        else (setup.get("base"), setup.get("breakout"))
    )
    return {
        str(operand["indicator"])
        for condition in conditions
        for operand in _operands(condition)
        if operand.get("indicator") in DATA_INDICATORS
    }
