import type { MarketBarsResponse, PriceBar } from "@siw/contracts/types";
import { MarketApiError, type BarsRequest, type MarketApi } from "./market-api";
import { isDailyTimeframe } from "./timeframes";
import { US_ZONE, zoneFormat, type MarketZone } from "./market-zone";

import { translateDynamic, translator, type Translate } from "./i18n";
import { DECK } from "./theme";

export interface CandlePoint {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  color?: string;
  borderColor?: string;
  wickColor?: string;
}

export interface VolumePoint {
  time: number;
  value: number;
  color: string;
}

export const COLORS = {
  up: DECK.up,
  down: DECK.down,
  uncertain: "#8a94a6",
  volumeUp: "rgba(63, 182, 139, 0.35)",
  volumeDown: "rgba(229, 86, 107, 0.35)",
  volumeUncertain: "rgba(138, 148, 166, 0.35)",
  // The US day market (Blue Ocean, ADR 0030): its own hues, never mistaken for SIP bars.
  dayUp: "#5b8def",
  dayDown: "#a77bd6",
  // The pre-market on daily charts (ADR 0041): see-through amber behind the day.
  preUp: "rgba(240, 180, 41, 0.5)",
  preDown: "rgba(232, 121, 58, 0.5)",
  preWick: "rgba(240, 180, 41, 0.8)",
  preUncertain: "rgba(138, 148, 166, 0.45)",
  preLine: "#f0b429",
  // Live bars from Alpaca's SIP stream (ADR 0063): never mistaken for REST bars.
  liveUp: DECK.up,
  liveDown: DECK.down,
  liveUpFill: "rgba(63, 182, 139, 0.35)",
  liveDownFill: "rgba(229, 86, 107, 0.35)",
};

/** How opaque daily candle bodies are while the pre-market is shown behind them. */
export const SEE_THROUGH_ALPHA = 0.55;

/** `#rrggbb` or `rgb(a)(...)` with at most `alpha` opacity; other forms are kept. */
export function seeThrough(color: string, alpha = SEE_THROUGH_ALPHA): string {
  const hex = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(color);
  if (hex) {
    const [r, g, b] = hex.slice(1).map((part) => parseInt(part, 16));
    return `rgba(${r}, ${g}, ${b}, ${alpha})`;
  }
  const rgb =
    /^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([\d.]+)\s*)?\)$/i.exec(
      color,
    );
  if (rgb) {
    const own = rgb[4] === undefined ? 1 : Number(rgb[4]);
    return `rgba(${rgb[1]}, ${rgb[2]}, ${rgb[3]}, ${Math.min(own, alpha)})`;
  }
  return color;
}

/**
 * Daily candles whose own colour (not final, Pine `barcolor()`) gets a see-through body
 * so the pre-market candle behind stays visible (ADR 0041). Wicks keep the full colour.
 */
export function seeThroughCandles(
  points: CandlePoint[],
  on: boolean,
): CandlePoint[] {
  if (!on) return points;
  return points.map((point) =>
    point.color
      ? {
          ...point,
          color: seeThrough(point.color),
          wickColor: point.wickColor ?? point.color,
        }
      : point,
  );
}

/** Day-market candles; bars not yet final stay grey like any other. */
export function toDayMarketCandles(bars: PriceBar[]): CandlePoint[] {
  return toSeries(bars).candles;
}

function epochSeconds(utc: string): number {
  return Math.floor(Date.parse(utc) / 1000);
}

/** Bars that are not final (partial or provisional) are drawn grey, never as settled. */
export function isUncertain(bar: PriceBar): boolean {
  return !bar.is_final || bar.quality !== "complete";
}

/**
 * Chart series for display only. Prices become JS numbers here for rendering;
 * calculations elsewhere keep the contract's decimal strings.
 */
export function toSeries(bars: PriceBar[]): {
  candles: CandlePoint[];
  volume: VolumePoint[];
} {
  const candles: CandlePoint[] = [];
  const volume: VolumePoint[] = [];
  for (const bar of bars) {
    const time = epochSeconds(bar.interval_start_utc);
    const open = Number(bar.open);
    const close = Number(bar.close);
    const rising = close >= open;
    const uncertain = isUncertain(bar);
    const candle: CandlePoint = {
      time,
      open,
      high: Number(bar.high),
      low: Number(bar.low),
      close,
    };
    if (uncertain) {
      candle.color = COLORS.uncertain;
      candle.borderColor = COLORS.uncertain;
      candle.wickColor = COLORS.uncertain;
    }
    candles.push(candle);
    volume.push({
      time,
      value: Number(bar.volume),
      color: uncertain
        ? COLORS.volumeUncertain
        : rising
          ? COLORS.volumeUp
          : COLORS.volumeDown,
    });
  }
  return { candles, volume };
}

export interface ResponseSummary {
  coverage: MarketBarsResponse["coverage"]["coverage_status"];
  intervals: string;
  missing: string[];
  quality: string;
  sessions: string;
  lineage: string;
}

const TIME_OPTIONS: Intl.DateTimeFormatOptions = {
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
};

/** "09:30 ET" or "09:00 KST": exchange-local time of an instant. */
export function exchangeTime(
  utc: string | number,
  zone: MarketZone = US_ZONE,
): string {
  const date = typeof utc === "number" ? new Date(utc * 1000) : new Date(utc);
  return `${zoneFormat(zone, "en-US", TIME_OPTIONS).format(date)} ${zone.label}`;
}

export function summarize(
  response: MarketBarsResponse,
  t: Translate = translator("en"),
  zone: MarketZone = US_ZONE,
): ResponseSummary {
  const { bars, coverage } = response;
  const counts = new Map<string, number>();
  const sessions = new Map<string, number>();
  for (const bar of bars) {
    if (isUncertain(bar)) {
      const quality = translateDynamic(
        t,
        `quality.${bar.quality}`,
        bar.quality,
      );
      const label = bar.is_final ? quality : t("summary.notFinal", { quality });
      counts.set(label, (counts.get(label) ?? 0) + 1);
    }
    sessions.set(bar.session, (sessions.get(bar.session) ?? 0) + 1);
  }
  const uncertain = [...counts].map(([label, count]) => `${count} ${label}`);
  return {
    coverage: coverage.coverage_status,
    intervals: t("summary.intervals", {
      observed: coverage.observed_interval_count,
      expected: coverage.expected_interval_count,
      timeframe: coverage.timeframe,
    }),
    missing: coverage.missing_intervals.map(
      (gap) =>
        `${exchangeTime(gap.start_utc, zone)}–${exchangeTime(gap.end_utc, zone)} (${translateDynamic(t, `reason.${gap.reason}`, gap.reason.replaceAll("_", " "))})`,
    ),
    quality: uncertain.length ? uncertain.join(", ") : t("summary.allFinal"),
    sessions:
      [...sessions]
        .map(
          ([session, count]) =>
            `${translateDynamic(t, `session.${session}`, session)} ${count}`,
        )
        .join(" · ") || t("summary.noBars"),
    lineage: `${coverage.source_id} · ${coverage.source_feed_scope} · ${coverage.adjustment} · ${coverage.dataset_revision} · ${coverage.verification_status}`,
  };
}

/**
 * A chart's bars. Daily and weekly prices are split-adjusted, or a split would read as a
 * crash to indicators and strategies; a source without adjusted prices gives them as traded.
 * `coverage.adjustment` of the answer says which it was.
 */
export async function chartPriceBars(
  api: Pick<MarketApi, "bars">,
  request: BarsRequest,
): Promise<MarketBarsResponse> {
  if (!isDailyTimeframe(request.timeframe)) return api.bars(request);
  try {
    return await api.bars({ ...request, adjustment: "split_adjusted" });
  } catch (error) {
    if (
      error instanceof MarketApiError &&
      error.code === "invalid_market_data_query"
    ) {
      return api.bars(request);
    }
    throw error;
  }
}
