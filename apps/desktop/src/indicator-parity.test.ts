import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { describe, expect, it } from "vitest";

import {
  INDICATOR_BY_ID,
  INDICATORS,
  type OhlcvBar,
  type PriceSource,
  type Series,
  withSource,
} from "./indicators";

interface ParityFixture {
  time_zone: string;
  source_indicators: string[];
  bars: OhlcvBar[];
  cases: {
    id: string;
    params: Record<string, number>;
    source?: PriceSource;
    outputs: Record<string, Series>;
  }[];
}

const fixture = JSON.parse(
  readFileSync(
    resolve(
      import.meta.dirname,
      "../../../tests/fixtures/indicators/parity.json",
    ),
    "utf8",
  ),
) as ParityFixture;

describe("indicator parity with the backtest engine", () => {
  it("covers every chart indicator", () => {
    // A chart-only indicator would be missing from the backtest engine: add it to
    // services/backtest/indicators.py, then run scripts/indicator_parity_fixture.py.
    expect([...new Set(fixture.cases.map((item) => item.id))].sort()).toEqual(
      INDICATORS.map((item) => item.id).sort(),
    );
  });

  it("offers a source on the same indicators as the backtest engine", () => {
    expect(
      INDICATORS.filter((item) => item.sourceInput)
        .map((item) => item.id)
        .sort(),
    ).toEqual(fixture.source_indicators);
  });

  it.each(
    fixture.cases.map(
      (item) =>
        [item.source ? `${item.id} (${item.source})` : item.id, item] as const,
    ),
  )("%s reproduces the shared fixture", (_id, item) => {
    const definition = INDICATOR_BY_ID.get(item.id);
    if (!definition) throw new Error(item.id);
    const defaults = Object.fromEntries(
      definition.inputs.map((input) => [input.key, input.default]),
    );
    const outputs = definition.compute(
      withSource(fixture.bars, item.source),
      { ...defaults, ...item.params },
      { timeZone: fixture.time_zone },
    );
    for (const [key, expected] of Object.entries(item.outputs)) {
      const actual = outputs[key];
      expect(actual, key).toHaveLength(expected.length);
      expected.forEach((value, i) => {
        if (value === null) expect(actual[i], `${key}[${i}]`).toBeNull();
        else expect(actual[i], `${key}[${i}]`).toBeCloseTo(value, 9);
      });
    }
  });
});
