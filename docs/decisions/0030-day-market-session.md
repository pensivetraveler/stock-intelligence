# ADR 0030 — US day market (overnight session) from Alpaca's BOATS feed

- **Status:** accepted
- **Date:** 2026-10-22

## Context

The user asked whether Alpaca serves day-market quotes. In the US this session is called overnight; Korean brokers call it 주간거래 (day market). It trades on Blue Ocean ATS from 20:00 to 04:00 New York time. The user then asked for an ADR and an implementation.

Alpaca's documentation names two feeds: `boats` (Blue Ocean ATS) and `overnight` (derived from BOATS, 15 minutes delayed and adjusted to the bid-ask spread). Read-only checks with the user's paid key on 2026-10-22 (AAPL, 1-minute bars):

- **`feed=boats`:** answered 200 with 160 bars, every one between 20:00 and 04:00 New York time. The newest bar started one minute before the request, so the feed is real time on this plan.
- **`feed=overnight`:** refused with 400 "invalid feed: overnight".
- **`feed=sip`:** no bars between 20:00 and 04:00 New York time.

Until now:

- **Calendar:** every session (pre-market 04:00–09:30, regular, after-hours 16:00–20:00 New York time) lies inside one local date. Coverage, minute aggregation, caches and every broker adapter depend on that.
- **Kiwoom sync:** day-market orders were skipped (`time_unresolved`, 1,119 orders over five years; ADR 0029).

## Decision

### The session

- **Name:** `overnight`, shown as "Day market" / "데이마켓". US listings only.
- **When it runs:** the overnight session of US trading day D runs from 20:00 New York time on the previous calendar day to 04:00 on D, and belongs to D. Monday's session starts on Sunday evening. When D is not a trading day, there is no session into D.
- **Policy version:** `us-overnight-boats-v1-2026-10-22`.
- **Holidays and early closes (checked 2026-10-22):** Toss's market calendar (`GET /v1/market/broker-calendar`, its `dayMarket` sessions) agreed with this policy on all 86 dates read around the holidays and early closes of 2025–2026 and both DST changes. Examples: no session into Thanksgiving, Christmas or 2026-07-03; a normal 20:00–04:00 session into the day after Thanksgiving (an early close); the session after an early close starts at the usual 20:00 of the evening before the next trading day. The policy version stays `v1`.
- **Blue Ocean's own calendar (checked 2026-10-23):** Blue Ocean's holiday notice (blueocean-tech.io/trading-updates) lists the evenings it is closed for 2025–2027. All 30 closed evenings agree with this policy: each one starts the session into a US holiday. The dates are fixed as regression tests. Blue Ocean lists no early closes.
- **One date the notice does not list:** 2025-01-09, the national day of mourning on which NYSE closed. The policy has no session into it. Checked on 2026-10-24: BOATS printed no AAPL, TSLA or NVDA minute bar in that session, but hundreds on the nights before and after. So Blue Ocean was closed too, and a regression test fixes it.

### A separate data stream, not merged into the existing bars

- **Where the bars come from:** day-market bars come only from Alpaca `feed=boats`, through the new `GET /v1/market/overnight-bars?instrument_id=&timeframe=&from_date=&to_date=`. It covers at most 14 session dates per call.
- **Labels:** each bar has `session: overnight`, `source_id`/`source_feed_scope` `alpaca-boats` and dataset revision `alpaca-boats-raw-r1`.
- **SIP overnight minutes (2026-12-31, ADR 0057 §3):** `get_overnight_bars(..., feed="sip")` reads the same window from the adapter's own feed. Those bars keep `session: overnight` but carry the SIP labels (`alpaca-sip`, `alpaca-sip-raw-r1`). Only the stage 3 flow watch uses them; `/v1/market/overnight-bars` still serves BOATS. On the same days BOATS held 1-4% of the SIP overnight volume.
- **Never mixed:** day-market bars are never stored in the SIP cache or merged into `/v1/market/bars`. The pre, regular and post sessions, their coverage, daily bars, weekly bars and backtests do not change. Mixing would join two venues' prints under one source label.
- **Bar sizes:** `1m`, or `Nm` buckets counted from the session's 20:00 start (the last bucket ends at 04:00), built from the 1-minute bars of that response. Daily bars do not include the day market.
- **Coverage:** one entry for every expected bucket. Buckets without trades are listed as missing, with `provider_no_bar` once final and `not_yet_final` before that. The day market trades thinly, so most minutes have no bar.
- **Timing:**
  - Publication delay is 0, as checked live.
  - Finality and `as_of_utc` work as for Alpaca SIP bars, so replay never shows a bar before its estimated availability.
- **Keys:** the endpoint uses the first enabled Alpaca key on the Keys screen, whichever provider serves the charts. Without one it answers 404 `quote_source_unavailable`.

### Chart

- **Session option:** at first a third choice, "+ Day market", next to "Regular / Extended" (US charts only). Since 2026-10-24, at the user's request, the day market is on by default. Extended hours on a US chart always include it, and the choice reads "Extended + day market". "Regular" shows the regular session only. Layouts saved with "+ Day market" open the same view. The main bars load as for Extended. The day market of each shown session date (up to the newest 14) is drawn as a second candle series in its own colors.
- **Indicators, markers and backtests:** they keep using the main bars only. Mixing venues inside one indicator series is the merging this ADR avoids.
- **Replay:** day-market candles are cut at the replay time like the others.

### Kiwoom day-market orders

- **Evidence:** live data from 2026-03-02 to 2026-07-09 (account suffix 2859). On 23 order dates with unplaced fills, every such fill's Seoul time was between 09:00 and 17:59. On every one of them (38 of 38 dates checked), the order numbers came before the date's first order placed in the 04:00–20:00 window. Kiwoom therefore files a day-market order under the US trading day that follows it, matching the session definition above.
- **Rule:** a time that does not fall in 04:00–20:00 New York time on `ord_dt` is placed in the overnight session of `ord_dt` when exactly one Seoul date puts it there. Otherwise it stays `time_unresolved`. Running the sync again stores these orders; already stored orders are unchanged.

## Alternatives considered

- **Adding `overnight` to the shared calendar's trading minutes:** every provider (Kiwoom, KIS, Toss, Meritz, SIP) would then report eight missing hours each day. Aggregation buckets and caches keyed by local session dates would also need a redesign. Too wide for a change on one venue.
- **`feed=overnight`:** refused by the API for this account.
- **Merging day-market bars into the main series:** one series, but two venues under one coverage manifest, and indicators computed across both without saying so.

## Remaining risks

- **Unannounced closures:** the schedule matches Toss's calendar and Blue Ocean's published holidays. One-off closures (such as 2025-01-09) follow the NYSE calendar, which Blue Ocean may not match.
- **Thin trading:** AAPL showed about 80 bars per eight-hour night, so most buckets have no bar.
- **Plan:** BOATS access depends on the Alpaca plan. Another key may be refused (502 `provider_auth_failed`).
- **Shown range:** the chart shows the day market for the newest 14 session dates only.

## Revisit when

- Day-market bars should feed indicators or backtests: decide on a combined series with its own lineage and source labels.
- Alpaca's `overnight` feed, or a broker's day-market quotes, become available and should be compared with BOATS.
- Blue Ocean publishes a holiday schedule that differs from this policy.

## Tonight's session on today's chart (2026-11-04)

- **Problem:** the session that opens at 20:00 New York belongs to the next trading date, so a chart of today, the date the app opens on, did not show it until midnight New York (14:00 in Seoul, 13:00 in summer).
- **Change:** from 20:00 New York, a chart of today also asks for the next date's day market. Any other date, and any replay, asks for its own date only.
- **Checked live 2026-11-04 03:37 UTC:** SPY 5-minute day-market bars to `2026-11-04` reached 03:35 UTC, while to `2026-11-03` they stopped at 08:50 UTC the day before.
- **Limit:** the chart decides when it loads. One left open across 20:00 New York shows the new session after it reloads.
