"""Rebuild the shared indicator parity fixture from the backtest engine.

`tests/fixtures/indicators/parity.json` holds bars, one case per built-in indicator
(its id and settings) and the expected outputs. The outputs come from
`services/backtest/indicators.py`; `apps/desktop/src/indicators.ts` must reproduce them
(tolerance 1e-9, ADR 0021). This script keeps the bars and the cases, recomputes every
output and adds a default-settings case for any engine indicator the fixture lacks. A
case may name a `source` (ADR 0039); `source_indicators` lists the indicators that take
one, which the chart's `sourceInput` must match.

After adding or changing an indicator in both files:

    .venv/bin/python scripts/indicator_parity_fixture.py
    pnpm exec prettier --write tests/fixtures/indicators/parity.json
    pnpm --filter @siw/desktop exec vitest run src/indicator-parity.test.ts

`--check` rewrites nothing and exits 1 when the fixture is out of date.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.backtest.indicators import (  # noqa: E402
    INDICATORS,
    SOURCE_INDICATORS,
    Bar,
    compute,
)

FIXTURE = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "indicators" / "parity.json"


def build(fixture: dict[str, Any]) -> dict[str, Any]:
    """The fixture with every case's outputs recomputed, plus missing indicators."""
    bars = [Bar(**bar) for bar in fixture["bars"]]
    # Keep each case's output order so a rebuild only changes what changed.
    cases = [
        {
            "id": case["id"],
            "params": case["params"],
            **({"source": case["source"]} if "source" in case else {}),
            "outputs": dict.fromkeys(case["outputs"]),
        }
        for case in fixture["cases"]
    ]
    known = {case["id"] for case in cases}
    unknown = known - set(INDICATORS)
    if unknown:
        raise ValueError(f"fixture cases for unknown indicators: {', '.join(sorted(unknown))}")
    cases += [{"id": name, "params": {}, "outputs": {}} for name in INDICATORS if name not in known]
    for case in cases:
        source = case.get("source", "close")
        outputs = compute(case["id"], bars, case["params"], fixture["time_zone"], source)
        order = [key for key in case["outputs"] if key in outputs]
        order += [key for key in INDICATORS[case["id"]].outputs if key not in order]
        case["outputs"] = {key: outputs[key] for key in order}
    return {**fixture, "source_indicators": sorted(SOURCE_INDICATORS), "cases": cases}


def main(argv: list[str]) -> int:
    current = json.loads(FIXTURE.read_text())
    rebuilt = build(current)
    if "--check" in argv:
        if rebuilt != current:
            print(f"{FIXTURE} is out of date: run {Path(__file__).name}", file=sys.stderr)
            return 1
        return 0
    FIXTURE.write_text(json.dumps(rebuilt, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
