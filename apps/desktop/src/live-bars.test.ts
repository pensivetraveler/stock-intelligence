import { describe, expect, it } from "vitest";
import type { PriceBar, SessionWindow } from "@siw/contracts/types";
import {
  applyLiveBar,
  dropForming,
  LIVE_BARS_KEPT,
  liveOverlay,
  type LiveBarEvent,
} from "./live-bars";

// 2026-12-02: pre 09:00Z, regular 14:30Z-21:00Z, post until 01:00Z.
const SESSION: SessionWindow = {
  kind: "session_window",
  schema_version: "0.1",
  calendar_id: "xnys",
  session_date: "2026-12-02",
  is_trading_day: true,
  is_early_close: false,
  pre_open_utc: "2026-12-02T09:00:00Z",
  regular_open_utc: "2026-12-02T14:30:00Z",
  regular_close_utc: "2026-12-02T21:00:00Z",
  post_close_utc: "2026-12-03T01:00:00Z",
  calendar_version: "v1",
  extended_hours_policy_version: "v1",
};

function live(
  start: string,
  close: string,
  state: "forming" | "closed" = "closed",
  extra: Partial<LiveBarEvent> = {},
): LiveBarEvent {
  const begin = Date.parse(start);
  return {
    kind: "realtime_event",
    schema_version: "0.1",
    event: "live_bar",
    source_id: "alpaca-sip-stream",
    feed: "sip",
    symbol: "SPY",
    instrument_id: "us:spy:arcx:2026",
    timeframe: "1m",
    interval_start_utc: start,
    interval_end_utc: new Date(begin + 60_000)
      .toISOString()
      .replace(".000Z", "Z"),
    open: "600",
    high: "601",
    low: "599",
    close,
    volume: "100",
    trade_count: 3,
    state,
    origin: state === "forming" ? "trades" : "bar",
    stream_since_utc: "2026-12-02T15:00:10.000Z",
    received_at_utc: start,
    ...extra,
  };
}

function rest(start: string, minutes: number, final: boolean): PriceBar {
  const begin = Date.parse(start);
  return {
    kind: "price_bar",
    schema_version: "0.1",
    instrument_id: "us:spy:arcx:2026",
    timeframe: `${minutes}m`,
    interval_start_utc: start,
    interval_end_utc: new Date(begin + minutes * 60_000)
      .toISOString()
      .replace(".000Z", "Z"),
    open: "590",
    high: "591",
    low: "589",
    close: "590",
    volume: "5",
    volume_unit: "shares",
    session: "regular",
    is_final: final,
    quality: final ? "complete" : "provisional",
    lineage: {
      kind: minutes === 1 ? "provider" : "aggregated_1m",
      source_timeframe: "1m",
      expected_source_bar_count: minutes,
      observed_source_bar_count: minutes,
      source_dataset_revision: null,
      calendar_id: "xnys",
      calendar_version: "v1",
    },
    adjustment: "raw",
    source_id: "alpaca-sip",
    source_feed_scope: "alpaca-sip",
    dataset_revision: "alpaca-sip-raw-r1",
    available_at_utc: start,
  };
}

const LATER = Date.parse("2026-12-02T16:00:00Z");

describe("applyLiveBar", () => {
  it("keeps one bar per minute, closed over forming, updates over closed", () => {
    let state = applyLiveBar(
      {},
      live("2026-12-02T15:01:00Z", "600.1", "forming"),
    );
    state = applyLiveBar(state, live("2026-12-02T15:00:00Z", "600.0"));
    expect(state.SPY.map((bar) => bar.interval_start_utc)).toEqual([
      "2026-12-02T15:00:00Z",
      "2026-12-02T15:01:00Z",
    ]);
    state = applyLiveBar(state, live("2026-12-02T15:01:00Z", "600.2"));
    // A forming update arriving after the closed bar must not undo it.
    const after = applyLiveBar(
      state,
      live("2026-12-02T15:01:00Z", "600.9", "forming"),
    );
    expect(after).toBe(state);
    state = applyLiveBar(
      state,
      live("2026-12-02T15:01:00Z", "600.3", "closed", {
        origin: "updated_bar",
      }),
    );
    expect(state.SPY[1].close).toBe("600.3");
  });

  it("keeps a bounded number of minutes", () => {
    let state: Record<string, LiveBarEvent[]> = {};
    const start = Date.parse("2026-12-02T09:00:00Z");
    for (let index = 0; index < LIVE_BARS_KEPT + 5; index += 1) {
      const at = new Date(start + index * 60_000)
        .toISOString()
        .replace(".000Z", "Z");
      state = applyLiveBar(state, live(at, "600"));
    }
    expect(state.SPY).toHaveLength(LIVE_BARS_KEPT);
  });

  it("drops only forming minutes when the stream disconnects", () => {
    const state = applyLiveBar(
      applyLiveBar({}, live("2026-12-02T15:00:00Z", "600")),
      live("2026-12-02T15:01:00Z", "601", "forming"),
    );
    expect(dropForming(state).SPY.map((bar) => bar.state)).toEqual(["closed"]);
    const closedOnly = dropForming(state);
    expect(dropForming(closedOnly)).toBe(closedOnly);
  });
});

describe("liveOverlay", () => {
  it("draws 1m live candles after the REST bars and lets final REST bars win", () => {
    const overlay = liveOverlay(
      [
        rest("2026-12-02T15:00:00Z", 1, true),
        rest("2026-12-02T15:01:00Z", 1, false),
      ],
      [
        live("2026-12-02T15:00:00Z", "600.5"),
        live("2026-12-02T15:01:00Z", "600.7"),
        live("2026-12-02T15:02:00Z", "600.9", "forming"),
      ],
      1,
      SESSION,
      "extended",
      LATER,
    );
    const at = (utc: string) => Date.parse(utc) / 1000;
    expect(overlay.candles.map((point) => point.time)).toEqual([
      at("2026-12-02T15:01:00Z"),
      at("2026-12-02T15:02:00Z"),
    ]);
    // The provisional REST 15:01 is replaced on screen; the final 15:00 stays REST.
    expect([...overlay.replaced]).toEqual([at("2026-12-02T15:01:00Z")]);
    // Closed: outline only. Forming: see-through body.
    expect(overlay.candles[0].color).toBe("transparent");
    expect(overlay.candles[1].color).not.toBe("transparent");
    expect(overlay.volume.map((point) => point.value)).toEqual([100, 100]);
  });

  it("folds minutes into session-aligned buckets the stream saw whole", () => {
    const bars = [
      // 15:00-15:05: the subscription began at 15:00:10, Alpaca's 15:00 bar is complete.
      live("2026-12-02T15:00:00Z", "600.1", "closed", { high: "602" }),
      live("2026-12-02T15:03:00Z", "600.4", "closed", { low: "598" }),
      live("2026-12-02T15:05:00Z", "600.6", "forming"),
    ];
    const overlay = liveOverlay(
      [rest("2026-12-02T15:00:00Z", 5, false)],
      bars,
      5,
      SESSION,
      "regular",
      LATER,
    );
    expect(overlay.candles).toMatchObject([
      {
        time: Date.parse("2026-12-02T15:00:00Z") / 1000,
        open: 600,
        high: 602,
        low: 598,
        close: 600.4,
      },
      { time: Date.parse("2026-12-02T15:05:00Z") / 1000, close: 600.6 },
    ]);
    expect(overlay.volume[0].value).toBe(200);
    // Regular-session buckets start at 14:30, so 15:00 is a bucket start.
    expect(overlay.replaced.size).toBe(1);
  });

  it("skips a bucket the stream joined late, or that a reconnect cut", () => {
    const joinedLate = live("2026-12-02T15:02:00Z", "600", "closed", {
      stream_since_utc: "2026-12-02T15:01:30.000Z",
    });
    const overlay = liveOverlay([], [joinedLate], 5, SESSION, "regular", LATER);
    expect(overlay.candles).toEqual([]);
    // In a 1m chart the same minute is whole.
    expect(
      liveOverlay([], [joinedLate], 1, SESSION, "regular", LATER).candles,
    ).toHaveLength(1);
  });

  it("is forming until the bucket ends, and hides minutes outside the chart's hours", () => {
    const overlay = liveOverlay(
      [],
      [
        live("2026-12-02T14:00:00Z", "600"), // pre-market
        live("2026-12-02T15:00:00Z", "600"),
      ],
      5,
      SESSION,
      "regular",
      Date.parse("2026-12-02T15:01:30Z"),
    );
    expect(overlay.candles).toHaveLength(1);
    expect(overlay.candles[0].color).not.toBe("transparent");
  });

  it("draws nothing without bars or for daily charts", () => {
    expect(
      liveOverlay([], undefined, 1, SESSION, "regular", LATER).candles,
    ).toEqual([]);
    expect(
      liveOverlay(
        [],
        [live("2026-12-02T15:00:00Z", "600")],
        null,
        SESSION,
        "regular",
        LATER,
      ).candles,
    ).toEqual([]);
  });
});
