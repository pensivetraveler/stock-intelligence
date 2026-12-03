/**
 * 시세 유지선·피보나치 되돌림 (2026-12-04 사용자 결정, ADR 0057 "급등 뒤 시세 유지 구간").
 *
 * The values do not come from the chart's bars: the API reads the condition record
 * (SIW_당일급등주 regular-hours entries) and the daily bars, and returns, for each
 * session of each hold window, the hold line and the retracement from the window's
 * running high (`GET /v1/screening/surge-hold/series`). A session's levels use no later
 * bar. Drawn only on daily charts and only inside windows.
 */
import type { SurgeHoldSeries } from "@siw/contracts/types";
import type { IndicatorDefinition, Series } from "./indicators";

export const SURGE_HOLD_ID = "surge_hold";

/** Output key per retracement ratio of the API (0 = window high, 1 = hold line). */
const RATIO_OUTPUTS: Record<string, string> = {
  "0": "high",
  "0.236": "f236",
  "0.382": "f382",
  "0.5": "f500",
  "0.618": "f618",
  "0.786": "f786",
  "1": "hold",
};

/** One session's levels by output key; `start` marks a window's first session (D0). */
export type SurgeHoldLevels = Map<
  string,
  { values: Record<string, number>; start: boolean }
>;

/** Per-bar colours: a window's first bar is transparent so its line does not join the
 * window before (the renderer skips empty values and would draw across the gap). */
export const SURGE_HOLD_COLORS = new WeakMap<
  Record<string, Series>,
  Record<string, (string | null)[]>
>();

/** The API document as levels per session date (YYYY-MM-DD). Where two windows share a
 * session (one ends on the day the next one starts), the later window wins. */
export function surgeHoldLevels(document: SurgeHoldSeries): SurgeHoldLevels {
  const levels: SurgeHoldLevels = new Map();
  for (const window of document.windows) {
    window.levels.forEach((level, index) => {
      const values: Record<string, number> = {};
      for (const item of level.fib) {
        const key = RATIO_OUTPUTS[item.ratio];
        if (key) values[key] = Number(item.price);
      }
      values.hold = Number(level.hold_line);
      levels.set(level.session_date, { values, start: index === 0 });
    });
  }
  return levels;
}

const dayFormats = new Map<string, Intl.DateTimeFormat>();
function sessionDate(time: number, timeZone: string): string {
  let format = dayFormats.get(timeZone);
  if (!format) {
    format = new Intl.DateTimeFormat("en-CA", {
      timeZone,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    });
    dayFormats.set(timeZone, format);
  }
  return format.format(new Date(time * 1000));
}

export const SURGE_HOLD_INDICATOR: IndicatorDefinition = {
  id: SURGE_HOLD_ID,
  name: { en: "Surge hold line & Fibonacci", ko: "시세 유지선·피보나치" },
  short: "유지선",
  category: "trend",
  pane: "price",
  inputs: [],
  outputs: [
    { key: "hold", label: "시세 유지선", color: "#e5566b" },
    { key: "high", label: "고점(0)", color: "#8b95a5" },
    { key: "f236", label: "0.236", color: "#a777e8" },
    { key: "f382", label: "0.382", color: "#4f8ff7" },
    { key: "f500", label: "0.5", color: "#2bb5a5" },
    { key: "f618", label: "0.618", color: "#f39c3d" },
    { key: "f786", label: "0.786", color: "#3fb68b" },
  ],
  compute(bars, _p, context) {
    const levels = context?.surgeHold;
    const daily = context?.timeframe === "1d";
    const keys = SURGE_HOLD_INDICATOR.outputs.map((output) => output.key);
    const result: Record<string, Series> = Object.fromEntries(
      keys.map((key) => [
        key,
        new Array<number | null>(bars.length).fill(null),
      ]),
    );
    if (!levels || !daily) return result;
    const zone = context?.timeZone ?? "America/New_York";
    const colors = new Array<string | null>(bars.length).fill(null);
    bars.forEach((bar, index) => {
      const level = levels.get(sessionDate(bar.time, zone));
      if (!level) return;
      for (const key of keys) result[key][index] = level.values[key] ?? null;
      if (level.start) colors[index] = "rgba(0, 0, 0, 0)";
    });
    SURGE_HOLD_COLORS.set(
      result,
      Object.fromEntries(keys.map((key) => [key, colors])),
    );
    return result;
  },
};
