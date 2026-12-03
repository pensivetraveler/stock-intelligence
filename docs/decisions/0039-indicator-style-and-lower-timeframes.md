# ADR 0039 — Indicator settings like TradingView, and indicators on smaller timeframes

- **Status:** accepted
- **Date:** 2026-10-24

## Context

The user asked for two changes.

- **Settings:** change indicators' colours and other settings, ideally with TradingView's indicator settings as the model. Until now the settings held lengths and a timeframe only. Colours came from the catalog.
- **Smaller timeframes:** use a smaller timeframe's indicator on a larger chart, for example the 60 EMA of 1-minute bars on a 5-minute chart. Indicators could already be computed on larger timeframes (ADR 0027, ADR 0034).

## Decision

### Settings dialog: "Inputs" and "Style" tabs

- **Inputs:**
  - The lengths and the timeframe, as before. Formula indicators also keep their formula fields here; "Apply" takes the formula.
  - **Source**, for indicators that read closes only: SMA, EMA, WMA, HMA, Bollinger Bands, Envelope, RSI, MACD, Stochastic RSI, Momentum, ROC, BB width and %B. The choices are close, open, high, low, (H+L)/2, (H+L+C)/3 and (O+H+L+C)/4. The source replaces each bar's close before the formula runs. Indicators that read highs, lows or volume get no source, since replacing their close would change their meaning.
- **Style:**
  - **Each output:** visible, colour, width (1–4 px) and line style (solid, dashed, dotted). Histograms take visibility and colour; signed histograms keep their up and down colours.
  - **Levels:** oscillators in their own pane take guide levels (value, colour, visible). Levels can be added (up to 10) or removed. Until a level is changed, the catalog's levels (e.g. RSI 30/70) are shown.
  - "Reset style" goes back to the catalog's look.
- **Applying changes:** every change applies at once and is saved with the layout.
- **Stored per indicator:** `source` and `style`. Unknown fields and bad values are dropped when a layout is read. Layouts without them look as before.
- **Not taken from TradingView:**
  - the "Visibility" tab (which timeframes show an indicator);
  - opacity;
  - price precision;
  - plotting an output as anything other than its kind.

### Indicators on smaller timeframes

- **Choices:** an intraday chart offers 1m, 2m, 3m, 5m and 10m below its own timeframe. A choice must divide the chart's timeframe evenly, with at most 60 smaller bars per chart bar. A 5-minute chart offers 1m; a 60-minute chart offers 1m to 10m. Daily and weekly charts offer none, because that would mean too many minute bars.
- **Values:** the indicator is computed on the smaller bars. Each chart bar shows the value of the last smaller bar available by the chart bar's end, using the same alignment as larger timeframes (`alignToChart`). On a 5-minute chart, a 1-minute EMA shows the EMA at the 1-minute bar that closes the 5 minutes. No value from after a chart bar's end is used, so replay and look-ahead rules hold.
- **Data:**
  - The smaller bars are fetched one session at a time, for the chart's sessions plus warm-up sessions, as for larger intraday timeframes (ADR 0034).
  - Bars loaded later with "older bars" get no smaller-timeframe values.
  - Python indicators still run on the chart's own bars only.

### Chart fix found on the way

The indicator settings opened under the drawing layer, so drawings showed through them. The legend (and its popovers) now sits above the drawing layer. The legend lets pointer events through, so drawing is unaffected.

### Amendment 2026-10-24: visibility, opacity, precision

At the user's request, the parts first left out were added.

- **"Visibility" tab:** minutes (1–59), hours (1–24), days (1–366) and weeks (1–52), each on or off with a range.
  - A chart timeframe falls in one group: 45m in minutes, 120m in hours 2, 1d in days, 1w in weeks.
  - An indicator outside its range is not drawn, and its legend says "hidden on this timeframe".
  - Only groups that differ from "all" are stored (`visibility`).
- **Opacity:** a 0–100 % slider beside each output's colour. The colour is drawn as rgba.
- **Precision:** default, or 0 to 8 decimals, for the legend and the indicator's price scale.

### Amendment 2026-12-03: the source in backtest rules

Until now the source existed only on the chart. A rule operand always read the close, so an RSI viewed on (H+L)/2 became a close-based RSI when it was written as a rule, without any warning. The SIW 전략·기법 session agreed to this order ([요청 #ind-1]), and the user approved it ("B1 시작").

- **Engine:** `compute(..., source=)` in `services/backtest/indicators.py` replaces each close with the source price before the formula runs, as the chart's `withSource` does. `SOURCE_INDICATORS` lists the same 13 indicators as the chart's `sourceInput`. Any other indicator, or an unknown source, is refused.
- **Rules:** an indicator operand may carry `source`. If it is absent or `close`, the source is left out of the stored definition, so older strategies keep their meaning and SHA-256. Python indicator operands (`py:`) take no source.
- **Editor:** the rule builder shows a source choice for those indicators.
- **Pine template:** the source replaces `close` in the indicator's Pine expression, so `ta.rsi(hl2, 14)` is written instead of a silent close.
- **Parity:** `parity.json` holds source cases (sma open, rsi hl2, macd hlc3, bb ohlc4, stochrsi low, roc high) and `source_indicators`. Both TypeScript and Python check them.
- **Not yet:**
  - The Pine → rules conversion prompt (`services/assistant/conversion.py`) does not write `source`. Its owning session follows up.
  - The technique card script conversion (`script_rules.py`) writes `source` when a condition slot carries one (2026-12-04): close or none is left out, and a source on an indicator outside `SOURCE_INDICATORS` (or on a price) leaves the item unscripted. The card schema (v2) has no `source` slot yet, so the extractor never fills it; adding one is a strict-schema change waiting for the user's decision.
  - The Claude review tool (`services/review/tools.py`) and `ctx.indicator` in Python strategies and indicators still compute on the close.

### Amendment 2026-12-04: larger timeframes in backtest rules (B3)

ADR 0027 and ADR 0034 left one point open: backtests could not use larger-timeframe indicators. A weekly SMA seen on a daily chart had to be written as a rule on daily bars. The SIW 전략·기법 session agreed to larger timeframes only, after B1 ([회신 #ind-1]). Smaller timeframes and formula indicators (B2) stay out. The user approved it ("B3 시작").

- **Rules:** a built-in indicator operand may carry `timeframe`: 15m, 30m, 60m, 120m, 240m, 1d or 1w. If it is absent, the operand uses the run's own bars, so older strategies keep their SHA-256. Python indicator operands and prices take no timeframe. When a run starts, the timeframe must be larger than the run's, as on the chart (`higherChoices`). Otherwise the run fails with a message. `source`, `offset` and `mult` work as before. `offset` counts the run's bars: it is the value a bar earlier on the run's timeframe saw.
- **Data:** for each larger timeframe in use, the run loads those bars through the same bar service as the chart (`services/backtest/data.py` `load_higher`).
  - The range is the run's first to last bar, plus warm-up. The warm-up is three times the longest look-back plus five larger bars, at most 1,000. The look-back is the sum of the operand's whole-number settings, over every walk-forward variant.
  - Weeks are read whole, Monday to Sunday. A week cut by the range is otherwise aggregated as complete, and would look final.
  - Larger intraday buckets are read per session, at most 120 sessions with the run included. The warm-up is shortened to fit. A run longer than 120 sessions is refused.
  - The bars are pinned in the run's `inputs[].higher_timeframes`: range, sources, revisions, count, warm-up count and SHA-256.
- **No look-ahead:** the chart's rule (ADR 0027), in `visible_index`.
  - Only final larger bars are used.
  - A run bar sees the latest one whose publication time, `max(interval end, available_at)`, is no later than the run bar's own end.
  - A week published after Friday's close is first seen on the next session. A week published at Friday's close is seen on that Friday's bar.
  - A week shortened by a holiday ends on its last session, as on the chart (`aggregate_weekly`). Tests cover each case.
- **Editor:** the rule builder offers a timeframe for built-in indicators: the run's own, or a larger one.
- **Pine template:** writes `request.security(syminfo.tickerid, "W", ..., lookahead = barmerge.lookahead_off)`. Pine shows a larger bar once it closes. The engine also waits for `available_at`, so after a delayed publication the engine may step one bar later. DMI, whose outputs come from one tuple, is listed as unsupported on another timeframe.
- **Not yet:**
  - The review tools (`services/review/tools.py`, `whatif.py`) and paper or live signals (`services/paper_trading`) load no larger bars. A rule with `timeframe` fails there with "bars were not loaded" and never uses a wrong value.
  - The technique card and Pine → rules conversions do not write `timeframe`.

## Alternatives considered

- **A full copy of TradingView's indicator engine (Pine-like inputs and plots):** much larger than asked. The catalog and the formula indicators already cover the inputs.
- **Smaller-timeframe values as arrays per chart bar (TradingView's `request.security_lower_tf`):** needs a way to plot arrays. The last value in each chart bar is what a moving average on a smaller timeframe usually means.

## Revisit when

- Indicators should show only on some timeframes, or need opacity or precision settings.
- Smaller-timeframe indicators are wanted on daily charts.
