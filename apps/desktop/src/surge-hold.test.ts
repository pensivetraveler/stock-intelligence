import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import type { SurgeHoldSeries } from "@siw/contracts/types";
import { describe, expect, it } from "vitest";
import { INDICATOR_BY_ID, INDICATORS, type OhlcvBar } from "./indicators";
import {
  SURGE_HOLD_COLORS,
  SURGE_HOLD_ID,
  SURGE_HOLD_INDICATOR,
  surgeHoldLevels,
} from "./surge-hold";

const fixture = JSON.parse(
  readFileSync(
    resolve(
      import.meta.dirname,
      "../../../tests/fixtures/contracts/valid/surge-hold-series.json",
    ),
    "utf8",
  ),
) as SurgeHoldSeries;

/** A daily bar starting at the regular open (14:30Z in November) of `day`. */
function bar(day: string, close = 5): OhlcvBar {
  return {
    time: Date.parse(`${day}T14:30:00Z`) / 1000,
    open: close,
    high: close,
    low: close,
    close,
    volume: 1000,
  };
}

const DAYS = [
  "2026-11-06",
  "2026-11-09",
  "2026-11-10",
  "2026-11-11",
  "2026-11-12",
];

describe("시세 유지선·피보나치", () => {
  it("is a chart indicator outside the backtest catalog", () => {
    expect(INDICATOR_BY_ID.get(SURGE_HOLD_ID)).toBe(SURGE_HOLD_INDICATOR);
    expect(INDICATORS.some((item) => item.id === SURGE_HOLD_ID)).toBe(false);
  });

  it("draws the API levels inside the window only, on daily charts", () => {
    const levels = surgeHoldLevels(fixture);
    const bars = DAYS.map((day) => bar(day));
    const result = SURGE_HOLD_INDICATOR.compute(
      bars,
      {},
      {
        timeZone: "America/New_York",
        timeframe: "1d",
        surgeHold: levels,
      },
    );
    // 11-06 is the session before D0: nothing drawn.
    expect(result.hold).toEqual([null, 4, 4, 4, 4]);
    expect(result.high).toEqual([null, 6.4, 6.8, 6.8, 6.8]);
    expect(result.f500[4]).toBeCloseTo(5.4);
    expect(result.f618[4]).toBeCloseTo(6.8 - 0.618 * 2.8);
    // D0 starts a new line: transparent, so it does not join an earlier window.
    const colors = SURGE_HOLD_COLORS.get(result)!;
    expect(colors.hold).toEqual([null, "rgba(0, 0, 0, 0)", null, null, null]);

    const intraday = SURGE_HOLD_INDICATOR.compute(
      bars,
      {},
      {
        timeZone: "America/New_York",
        timeframe: "5m",
        surgeHold: levels,
      },
    );
    expect(intraday.hold.every((value) => value === null)).toBe(true);
  });

  it("highlights the short-covering window on the high line", () => {
    const bars = DAYS.map((day) => bar(day));
    const context = (document: SurgeHoldSeries) => ({
      timeZone: "America/New_York",
      timeframe: "1d",
      surgeHold: surgeHoldLevels(document),
    });
    const result = SURGE_HOLD_INDICATOR.compute(bars, {}, context(fixture));
    // D0 11-09 and a new high on 11-10 (day 1 again), then days 2 and 3.
    expect(result.cover).toEqual([null, 6.4, 6.8, 6.8, 6.8]);
    expect(SURGE_HOLD_COLORS.get(result)!.cover).toEqual([
      null,
      "rgba(0, 0, 0, 0)",
      null,
      null,
      null,
    ]);
    // Days outside a covering window are not drawn; a later run starts its own line.
    const gap = structuredClone(fixture);
    const levels = gap.windows[0].levels;
    levels[1].cover_day = null;
    levels[2].cover_day = null;
    levels[3].cover_day = 1;
    const split = SURGE_HOLD_INDICATOR.compute(bars, {}, context(gap));
    expect(split.cover).toEqual([null, 6.4, null, null, 6.8]);
    expect(SURGE_HOLD_COLORS.get(split)!.cover[4]).toBe("rgba(0, 0, 0, 0)");
  });
});
