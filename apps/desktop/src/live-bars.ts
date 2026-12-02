import type {
  PriceBar,
  RealtimeEvent,
  SessionWindow,
} from "@siw/contracts/types";
import { COLORS, type CandlePoint, type VolumePoint } from "./chart-data";
import type { SessionScope } from "./workspace-state";

/**
 * Live 1m bars from Alpaca's SIP stream for the last candle of a chart (ADR 0063).
 * Display only: they never join the REST bars that indicators, markers, candle clicks,
 * backtests and Agents read, and nothing here is stored.
 */
export type LiveBarEvent = Extract<RealtimeEvent, { event: "live_bar" }>;

/** Minutes kept per symbol: more than one extended session (960 minutes). */
export const LIVE_BARS_KEPT = 1_000;

/**
 * The symbol's live bars after one event, oldest first, one per minute. A closed bar
 * (Alpaca's minute bar) replaces the forming one; a later forming update never
 * replaces a closed bar; an updated bar replaces the closed bar it amends.
 */
export function applyLiveBar(
  previous: Record<string, LiveBarEvent[]>,
  event: LiveBarEvent,
): Record<string, LiveBarEvent[]> {
  const list = previous[event.symbol] ?? [];
  const index = list.findIndex(
    (item) => item.interval_start_utc === event.interval_start_utc,
  );
  if (index >= 0) {
    if (list[index].state === "closed" && event.state === "forming") {
      return previous;
    }
    const next = [...list];
    next[index] = event;
    return { ...previous, [event.symbol]: next };
  }
  const next = [...list, event]
    .sort((a, b) => a.interval_start_utc.localeCompare(b.interval_start_utc))
    .slice(-LIVE_BARS_KEPT);
  return { ...previous, [event.symbol]: next };
}

/**
 * After the stream drops, minutes that were still forming will never be completed by
 * this connection: they are removed, and REST fills them on the next refresh.
 */
export function dropForming(
  previous: Record<string, LiveBarEvent[]>,
): Record<string, LiveBarEvent[]> {
  let changed = false;
  const next: Record<string, LiveBarEvent[]> = {};
  for (const [symbol, list] of Object.entries(previous)) {
    const kept = list.filter((item) => item.state !== "forming");
    changed ||= kept.length !== list.length;
    next[symbol] = kept;
  }
  return changed ? next : previous;
}

export interface LiveOverlay {
  candles: CandlePoint[];
  volume: VolumePoint[];
  /** Times of provisional REST candles the live candles replace on screen. */
  replaced: Set<number>;
}

const EMPTY: LiveOverlay = { candles: [], volume: [], replaced: new Set() };
const MINUTE = 60_000;

function segments(
  session: SessionWindow,
  scope: SessionScope,
): Array<[number, number]> {
  const at = (value: string | null) => (value ? Date.parse(value) : null);
  const pre = at(session.pre_open_utc);
  const open = at(session.regular_open_utc);
  const close = at(session.regular_close_utc);
  const post = at(session.post_close_utc);
  if (!session.is_trading_day || open === null || close === null) return [];
  if (scope === "regular") return [[open, close]];
  // Buckets restart at each session part, like the API's aggregation.
  const parts: Array<[number, number]> = [];
  if (pre !== null) parts.push([pre, open]);
  parts.push([open, close]);
  if (post !== null) parts.push([close, post]);
  return parts;
}

interface Bucket {
  start: number;
  end: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  forming: boolean;
  since: number;
}

/**
 * Live candles for a chart of `minutes`-minute bars, on the chart's session parts.
 *
 * - A bucket is drawn only when the stream saw it whole: from the minute the latest
 *   subscription of its bars began (Alpaca's own bar for that minute is complete).
 * - A final REST bar always wins; a provisional one is replaced on screen by the live
 *   candle of the same time, which is newer.
 * - A bucket is forming while any of its minutes is, or until it ends.
 */
export function liveOverlay(
  rest: PriceBar[],
  live: LiveBarEvent[] | undefined,
  minutes: number | null,
  session: SessionWindow,
  scope: SessionScope,
  now: number,
): LiveOverlay {
  if (!live || live.length === 0 || minutes === null) return EMPTY;
  const parts = segments(session, scope);
  const size = minutes * MINUTE;
  const buckets = new Map<number, Bucket>();
  for (const bar of live) {
    const time = Date.parse(bar.interval_start_utc);
    const part = parts.find(([start, end]) => start <= time && time < end);
    if (!part) continue;
    const start = part[0] + Math.floor((time - part[0]) / size) * size;
    const end = Math.min(start + size, part[1]);
    const since =
      Math.floor(Date.parse(bar.stream_since_utc) / MINUTE) * MINUTE;
    const open = Number(bar.open);
    const high = Number(bar.high);
    const low = Number(bar.low);
    const close = Number(bar.close);
    const volume = Number(bar.volume);
    const forming = bar.state === "forming";
    const current = buckets.get(start);
    if (!current) {
      buckets.set(start, {
        start,
        end,
        open,
        high,
        low,
        close,
        volume,
        forming,
        since,
      });
      continue;
    }
    // `live` is oldest first, so the open stays and the close moves on.
    current.high = Math.max(current.high, high);
    current.low = Math.min(current.low, low);
    current.close = close;
    current.volume += volume;
    current.forming ||= forming;
    current.since = Math.max(current.since, since);
  }
  const restByTime = new Map(
    rest.map((bar) => [Date.parse(bar.interval_start_utc), bar] as const),
  );
  const overlay: LiveOverlay = { candles: [], volume: [], replaced: new Set() };
  for (const bucket of [...buckets.values()].sort(
    (a, b) => a.start - b.start,
  )) {
    if (bucket.start < bucket.since) continue;
    const restBar = restByTime.get(bucket.start);
    if (restBar?.is_final) continue;
    const time = bucket.start / 1000;
    if (restBar) overlay.replaced.add(time);
    const forming = bucket.forming || bucket.end > now;
    const rising = bucket.close >= bucket.open;
    const hue = rising ? COLORS.liveUp : COLORS.liveDown;
    overlay.candles.push({
      time,
      open: bucket.open,
      high: bucket.high,
      low: bucket.low,
      close: bucket.close,
      // Forming: see-through body; closed but not yet in REST: outline only.
      color: forming
        ? rising
          ? COLORS.liveUpFill
          : COLORS.liveDownFill
        : "transparent",
      borderColor: hue,
      wickColor: hue,
    });
    overlay.volume.push({
      time,
      value: bucket.volume,
      color: rising ? COLORS.liveUpFill : COLORS.liveDownFill,
    });
  }
  return overlay;
}
