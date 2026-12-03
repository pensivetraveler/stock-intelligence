import type {
  CustomIndicator,
  CustomIndicatorResult,
  BacktestResults,
  BacktestRun,
  ImportBatch,
  BrokerOrderExecution,
  RealtimeEvent,
  ImportedExecution,
  ImportedLedgerResponse,
  ImportPreviewResponse,
  ManualExecution,
  MarketBarsResponse,
  MarketInstrumentsResponse,
  ScenarioDefinition,
  SessionWindow,
  TradeReconciliationResponse,
} from "@siw/contracts/types";
import {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it, vi } from "vitest";

import {
  MarketApiError,
  type BarsRequest,
  type ManualExecutionRequest,
  type MarketApi,
  type ScenarioRequest,
} from "./market-api";
import type { AgentApi } from "./agent-api";
import type { BacktestApi } from "./backtest-api";
import type { CustomIndicatorApi } from "./custom-indicator-api";
import { todayIn, US_ZONE } from "./market-zone";
import type { RankingRequest } from "./rankings";
import { Workspace } from "./Workspace";
import { LIBRARY_STORAGE_KEY } from "./workspace-library";
import { DEFAULT_WORKSPACE, WORKSPACE_STORAGE_KEY } from "./workspace-state";

// The real chart draws on canvas, which jsdom does not implement.
const onChart = { selector: '[data-testid^="chart-"]' };
vi.mock("./PriceChart", () => ({
  PriceChart: ({
    chartId,
    candles,
    markers = [],
    premarketBars = [],
    onCandleClick,
  }: {
    chartId: string;
    candles: { time: number }[];
    markers?: { text: string }[];
    premarketBars?: { time: number; high: number; final: boolean }[];
    onCandleClick?: (time: number) => void;
  }) => (
    <div data-testid={`chart-${chartId}`}>
      {candles.length} candles ·{" "}
      {markers.map((marker) => marker.text).join(", ") || "no markers"}
      {premarketBars.length > 0
        ? ` · PM ${premarketBars
            .map((item) => `${item.high}${item.final ? "" : "?"}`)
            .join(", ")}`
        : ""}
      <button type="button" onClick={() => onCandleClick?.(candles[0].time)}>
        click first candle of {chartId}
      </button>
    </div>
  ),
}));

vi.mock("./BacktestChart", () => ({
  BacktestChart: () => <div data-testid="backtest-chart" />,
}));

const fixtures = resolve(
  import.meta.dirname,
  "../../../tests/fixtures/contracts/valid",
);
const fixture = <T,>(name: string): T =>
  JSON.parse(readFileSync(resolve(fixtures, name), "utf8")) as T;

function fakeApi(
  options: { journalOff?: boolean; history?: boolean } = {},
): MarketApi & {
  sessionCalendars: string[];
  realtime: {
    symbols: string[][];
    sources: (string | undefined)[];
    push: (event: RealtimeEvent) => void;
  };
  quoteSources: (string | undefined)[];
  researchCalls: {
    dataset: string;
    key: string | null;
    params: Record<string, string>;
  }[];
  rankingCalls: RankingRequest[];
  barsCalls: BarsRequest[];
  sessionsCalls: { endDate: string; count: number }[];
  manualRequests: ManualExecutionRequest[];
  scenarioRequests: ScenarioRequest[];
  importRequests: { decisions: Record<string, string> }[];
} {
  const session = fixture<SessionWindow>("session-window-early-close.json");
  const barsCalls: BarsRequest[] = [];
  const sessionsCalls: { endDate: string; count: number }[] = [];
  const manualRequests: ManualExecutionRequest[] = [];
  const scenarioRequests: ScenarioRequest[] = [];
  const importRequests: { decisions: Record<string, string> }[] = [];
  const researchCalls: {
    dataset: string;
    key: string | null;
    params: Record<string, string>;
  }[] = [];
  const rankingCalls: RankingRequest[] = [];
  const manual: ManualExecution[] = [];
  const imported: ImportedExecution[] = [];
  const broker: BrokerOrderExecution[] = [];
  const sessionCalendars: string[] = [];
  const quoteSources: (string | undefined)[] = [];
  const realtime = {
    symbols: [] as string[][],
    sources: [] as (string | undefined)[],
    // Replaced when the workspace opens the relay.
    push: (() => {}) as (event: RealtimeEvent) => void,
  };
  const scenarios: ScenarioDefinition[] = [];
  const off = () =>
    Promise.reject(
      new MarketApiError("Set SIW_DATA_DIR", "journal_storage_unconfigured"),
    );
  return {
    barsCalls,
    sessionsCalls,
    manualRequests,
    scenarioRequests,
    importRequests,
    realtime,
    quoteSources,
    openRealtime: (onEvent, source) => {
      realtime.sources.push(source);
      realtime.push = (event) => act(() => onEvent(event));
      return {
        setSymbols: (symbols) => realtime.symbols.push(symbols),
        close: () => {},
      };
    },
    researchCalls,
    research: (dataset, key, params) => {
      researchCalls.push({ dataset, key, params });
      return Promise.resolve({
        kind: "research_table",
        schema_version: "0.1",
        source_id: "toss-us",
        dataset: dataset as "rankings",
        key,
        params,
        observed_at_utc: "2026-10-20T12:30:00Z",
        as_of_utc: "2026-10-20T12:27:42Z",
        next_cursor: dataset === "rankings" ? null : "2026-10-16",
        columns: ["rank", "symbol", "price.changeRate"],
        rows: [["1", "SOXL", "-0.0566"]],
      });
    },
    rankingCalls,
    rankings: (request) => {
      rankingCalls.push(request);
      const investor = request.ranking === "NET_BUY";
      return Promise.resolve({
        kind: "stock_rankings_response",
        schema_version: "0.1",
        source_id: investor ? "toss-kr" : "toss-us",
        ranking: request.ranking,
        market: request.market,
        duration: request.duration ?? null,
        investor: request.investor ?? null,
        exclude_caution: request.excludeCaution ?? false,
        observed_at_utc: "2026-11-04T12:30:00Z",
        ranked_at_utc: "2026-11-04T12:27:42Z",
        rows: investor
          ? [
              {
                rank: 1,
                symbol: "005930",
                currency: "KRW",
                last_price: null,
                base_price: null,
                change_rate: null,
                trading_volume: null,
                trading_amount: null,
                net_amount: "386487682000",
                listing: null,
                name: null,
                local_name: null,
              },
            ]
          : [
              {
                rank: 1,
                symbol: "NVDA",
                currency: "USD",
                last_price: "131.38",
                base_price: "128.45",
                change_rate: "0.0228",
                trading_volume: "342100",
                trading_amount: "44942580",
                net_amount: null,
                listing: {
                  instrument: {
                    kind: "instrument_ref",
                    schema_version: "0.1",
                    instrument_id: "us:nvda:xnas:2026",
                    symbol: "NVDA",
                    venue: "XNAS",
                    asset_class: "us_equity",
                    currency: "USD",
                    identity_as_of: "2026-01-01T00:00:00Z",
                    identity_source: "alpaca-sip-assets",
                  },
                  source_id: "alpaca-sip",
                  dataset_revision: "alpaca-sip-assets-2026-10-20",
                  session_dates: [],
                },
                name: "NVIDIA Corporation Common Stock",
                local_name: "엔비디아",
              },
              {
                rank: 2,
                symbol: "SOXL",
                currency: "USD",
                last_price: "93.06",
                base_price: "98.65",
                change_rate: "-0.0566",
                trading_volume: "5806983",
                trading_amount: "729711095863",
                net_amount: null,
                listing: null,
                name: null,
                local_name: null,
              },
            ],
      });
    },
    instruments: () =>
      Promise.resolve(
        fixture<MarketInstrumentsResponse>("market-instruments-response.json")
          .instruments,
      ),
    stockInfo: (instrumentId) =>
      Promise.resolve({
        kind: "stock_info",
        schema_version: "0.1",
        instrument_id: instrumentId,
        symbol: "SYNTH",
        source_id: "toss-us",
        observed_at_utc: "2026-10-20T15:00:00Z",
        name: "신스",
        english_name: "Synth Corp",
        isin: "US0000000001",
        market: "NASDAQ",
        security_type: "STOCK",
        is_common_share: true,
        status: "ACTIVE",
        currency: "USD",
        list_date: "2001-01-02",
        delist_date: null,
        shares_outstanding: "1000000",
        leverage_factor: null,
        warnings: [
          {
            type: "VI_STATIC",
            exchange: "NASDAQ",
            start_date: "2026-10-20",
            end_date: null,
          },
        ],
      }),
    exchangeRate: () =>
      Promise.resolve({
        kind: "exchange_rate",
        schema_version: "0.1",
        source_id: "toss-us",
        observed_at_utc: "2026-10-20T15:00:00Z",
        base_currency: "USD",
        quote_currency: "KRW",
        rate: "1331.27",
        mid_rate: "1330.77",
        basis_point: "4",
        change: "DOWN",
        valid_from_utc: "2026-10-20T11:21:52Z",
        valid_until_utc: "2026-10-20T11:26:51Z",
      }),
    brokerCalendar: () =>
      Promise.resolve({
        kind: "broker_market_calendar",
        schema_version: "0.1",
        source_id: "toss-us",
        market: "US",
        observed_at_utc: "2026-10-20T15:00:00Z",
        days: [
          {
            role: "today",
            date: "2026-10-20",
            sessions: [
              {
                name: "regular",
                start_utc: "2026-10-20T13:30:00Z",
                end_utc: "2026-10-20T20:00:00Z",
                local_start_utc: "2026-10-20T13:30:00Z",
                local_end_utc: "2026-10-20T20:00:00Z",
                agrees: true,
              },
              {
                name: "after_market",
                start_utc: "2026-10-20T20:00:00Z",
                end_utc: "2026-10-20T23:50:00Z",
                local_start_utc: "2026-10-20T20:00:00Z",
                local_end_utc: "2026-10-21T00:00:00Z",
                agrees: false,
              },
            ],
          },
        ],
      }),
    liveQuote: (instrumentId, source) => {
      quoteSources.push(source);
      return Promise.resolve({
        kind: "market_quote",
        schema_version: "0.1",
        instrument_id: instrumentId,
        symbol: "SYNTH",
        source_id: "toss-us",
        currency: "USD",
        observed_at_utc: "2026-10-20T15:00:00Z",
        last: { price: "252.31", at_utc: "2026-10-20T14:59:58.120Z" },
        orderbook: {
          at_utc: "2026-10-20T14:59:59Z",
          asks: [{ price: "252.33", volume: "120" }],
          bids: [{ price: "252.30", volume: "80" }],
        },
        trades: [
          { price: "252.31", volume: "15", at_utc: "2026-10-20T14:59:58.120Z" },
        ],
        price_limits: null,
      });
    },
    searchSymbols: (query) =>
      Promise.resolve({
        kind: "symbol_search_response",
        schema_version: "0.1",
        query,
        source_id: "alpaca-sip",
        fetched_at_utc: "2026-10-20T01:00:00Z",
        stale: false,
        results:
          query === "삼성"
            ? [
                {
                  name: "삼성전자",
                  local_name: null,
                  listing: {
                    instrument: {
                      kind: "instrument_ref",
                      schema_version: "0.1",
                      instrument_id: "kr:005930:xkrx:2026",
                      symbol: "005930",
                      venue: "XKRX",
                      asset_class: "kr_equity",
                      currency: "KRW",
                      identity_as_of: "2026-01-01T00:00:00Z",
                      identity_source: "toss-kr-assets",
                    },
                    source_id: "toss-kr",
                    dataset_revision: "toss-kr-assets-2026-10-20",
                    session_dates: [],
                  },
                },
              ]
            : "NVIDIA".startsWith(query.toUpperCase())
              ? [
                  {
                    name: "NVIDIA Corporation Common Stock",
                    local_name: "엔비디아",
                    listing: {
                      instrument: {
                        kind: "instrument_ref",
                        schema_version: "0.1",
                        instrument_id: "us:nvda:xnas:2026",
                        symbol: "NVDA",
                        venue: "XNAS",
                        asset_class: "us_equity",
                        currency: "USD",
                        identity_as_of: "2026-01-01T00:00:00Z",
                        identity_source: "alpaca-sip-assets",
                      },
                      source_id: "alpaca-sip",
                      dataset_revision: "alpaca-sip-assets-2026-10-20",
                      session_dates: [],
                    },
                  },
                ]
              : [],
      }),
    quote: (instrumentId, sessionDate) =>
      Promise.resolve(
        instrumentId === "us:aapl:xnas:2026"
          ? {
              instrumentId,
              sessionDate,
              open: "200.00",
              last: "202.50",
              lastFinal: true,
            }
          : null,
      ),
    // Earlier sessions only when asked for, so other tests load just the chart's day.
    sessions: (endDate, count) => {
      sessionsCalls.push({ endDate, count });
      return Promise.resolve(
        options.history
          ? Array.from({ length: count }, (_, index) => ({
              ...session,
              session_date: `2026-09-${String(index + 1).padStart(2, "0")}`,
            }))
          : [],
      );
    },
    sessionCalendars,
    session: (sessionDate, calendarId) => {
      sessionCalendars.push(calendarId ?? "XNAS");
      return Promise.resolve(
        sessionDate === "2026-11-26"
          ? fixture<SessionWindow>("session-window-holiday.json")
          : session,
      );
    },
    // An Alpaca key answers with an empty night unless a test sets bars.
    filingSplits: () =>
      Promise.resolve({
        kind: "filing_splits_response",
        schema_version: "0.1",
        instrument_id: "us:test:xnas:2026",
        status: "unavailable",
        filings_from: null,
        as_of: null,
        rows: [],
        compared_with: null,
        differences: [],
        events: [],
      }),
    overnightBars: () => {
      const response = fixture<MarketBarsResponse>(
        "market-bars-response-aggregated.json",
      );
      return Promise.resolve({ ...response, bars: [] });
    },
    bars: (request) => {
      barsCalls.push(request);
      const response = fixture<MarketBarsResponse>(
        "market-bars-response-aggregated.json",
      );
      // Serve the requested instrument, as the real API does.
      return Promise.resolve({
        ...response,
        bars: response.bars.map((bar) => ({
          ...bar,
          instrument_id: request.instrumentId,
        })),
        coverage: { ...response.coverage, instrument_id: request.instrumentId },
      });
    },
    manualLedger: () =>
      options.journalOff
        ? off()
        : Promise.resolve({
            kind: "manual_ledger_response",
            schema_version: "0.1",
            ledger: "manual_actual",
            executions: [...manual],
            positions: [],
          }),
    scenarioLedger: () =>
      options.journalOff
        ? off()
        : Promise.resolve({
            kind: "scenario_ledger_response",
            schema_version: "0.1",
            ledger: "hypothetical",
            scenarios: scenarios.map((scenario) => ({
              scenario,
              gross_pnl: "10",
              costs: "1",
              net_pnl: "9",
            })),
          }),
    importedLedger: () =>
      options.journalOff
        ? off()
        : Promise.resolve({
            ...fixture<ImportedLedgerResponse>("imported-ledger-response.json"),
            executions: [...imported],
            positions: [],
            batches: [],
          }),
    brokerLedger: () =>
      options.journalOff
        ? off()
        : Promise.resolve({
            kind: "broker_ledger_response",
            schema_version: "0.1",
            ledger: "broker_api",
            executions: broker,
            positions: [],
          }),
    reconciliation: () =>
      options.journalOff
        ? off()
        : Promise.resolve(
            fixture<TradeReconciliationResponse>(
              "trade-reconciliation-response.json",
            ),
          ),
    brokerAccount: () =>
      Promise.resolve({
        kind: "broker_account_snapshot",
        schema_version: "0.1",
        broker_id: "toss",
        observed_at_utc: "2026-10-20T13:00:00Z",
        accounts: [
          {
            account_ref: "toss-abc-1",
            account_seq: 1,
            account_suffix: "8901",
            account_type: "BROKERAGE",
            summary: null,
            holdings: [
              {
                symbol: "AAPL",
                name: "Apple Inc.",
                market_country: "US",
                currency: "USD",
                quantity: "10",
                last_price: "178.5",
                average_purchase_price: "155.3",
                purchase_amount: "1553",
                market_value: "1785",
                profit_loss: "232",
                profit_loss_rate: "0.1494",
                daily_profit_loss: "25",
                commission: "3.57",
                tax: "10",
              },
            ],
            buying_power: { usd: "5000.5", krw: null },
            commission_rates: [],
            open_orders: [],
            open_conditional_orders: [],
            errors: [],
          },
        ],
      }),
    sellableQuantity: (accountSeq, symbol) =>
      Promise.resolve({
        kind: "broker_sellable_quantity",
        schema_version: "0.1",
        broker_id: "toss",
        account_ref: `toss-abc-${accountSeq}`,
        symbol,
        sellable_quantity: "7",
        observed_at_utc: "2026-10-20T13:00:00Z",
      }),
    // No Meritz key unless a test registers one.
    meritzAccount: () =>
      Promise.reject(
        new MarketApiError("register a Meritz key", "quote_source_unavailable"),
      ),
    syncMeritz: () => Promise.reject(new Error("not in this test")),
    syncKiwoomDomestic: () => Promise.reject(new Error("not in this test")),
    kiwoomConditions: () =>
      Promise.resolve({
        kind: "broker_condition_list",
        schema_version: "0.1",
        broker: "kiwoom",
        market: "US",
        source_id: "kiwoom-us-conditions",
        fetched_at_utc: "2026-11-04T01:30:00Z",
        conditions: [
          { seq: "1", name: "SIW_전일신고거래량" },
          { seq: "3", name: "SIW_전일급등주" },
        ],
        missing: ["SIW_당일급등주"],
      }),
    runKiwoomCondition: (name) =>
      Promise.resolve({
        kind: "broker_condition_result",
        schema_version: "0.1",
        broker: "kiwoom",
        market: "US",
        source_id: "kiwoom-us-conditions",
        fetched_at_utc: "2026-11-04T01:30:00Z",
        condition: { seq: "3", name },
        complete: true,
        rows: ["NVDA", "ZZZQ"].map((symbol) => ({
          symbol,
          name: symbol === "NVDA" ? "엔비디아" : "모르는 종목",
          kiwoom_exchange: "ND",
          sector: null,
          listing:
            symbol === "NVDA"
              ? {
                  instrument: {
                    kind: "instrument_ref",
                    schema_version: "0.1",
                    instrument_id: "us:nvda:xnas:2026",
                    symbol: "NVDA",
                    venue: "XNAS",
                    asset_class: "us_equity",
                    currency: "USD",
                    identity_as_of: "2026-01-01T00:00:00Z",
                    identity_source: "alpaca-sip-assets",
                  },
                  source_id: "alpaca-sip",
                  dataset_revision: "alpaca-sip-assets-2026-10-20",
                  session_dates: [],
                }
              : null,
          last: "5.1600",
          change: symbol === "NVDA" ? "0.9400" : "-0.0265",
          change_percent: symbol === "NVDA" ? "22.27" : "-14.19",
          volume: "9011562",
          open: "4.7100",
          high: "5.2000",
          low: "4.7100",
        })),
      }),
    syncKiwoomFees: () => Promise.reject(new Error("not in this test")),
    syncKiwoom: () =>
      Promise.resolve({
        kind: "broker_sync_result",
        schema_version: "0.1",
        broker_id: "kiwoom",
        synced_at_utc: "2026-10-20T13:00:00Z",
        accounts: 1,
        orders_seen: 0,
        stored_new: 0,
        already_stored: 0,
        skipped: {
          not_filled: 0,
          unsupported_currency: 0,
          unknown_instrument: 0,
          time_unresolved: 0,
        },
        conflicts: [],
      }),
    syncBroker: () => {
      broker.push({
        kind: "broker_order_execution",
        schema_version: "0.1",
        execution_id: "toss-exec-1",
        instrument_id: "us:aapl:xnas:2026",
        symbol: "AAPL",
        side: "buy",
        quantity: "10",
        price: "250.10",
        fees: "0.25",
        commission: "0.25",
        tax: "0",
        currency: "USD",
        executed_at_utc: "2026-10-16T13:30:05Z",
        time_meaning: "reported_last_fill",
        granularity: "order_aggregate",
        order_type: "LIMIT",
        order_status: "FILLED",
        ordered_at_utc: "2026-10-16T13:30:01Z",
        settlement_date: "2026-10-19",
        broker_id: "toss",
        broker_account_ref: "toss-abc-1",
        broker_order_id: "o-aapl",
        verification_status: "broker_api_reported",
        synced_at_utc: "2026-10-20T13:00:00Z",
      });
      return Promise.resolve({
        kind: "broker_sync_result",
        schema_version: "0.1",
        broker_id: "toss",
        synced_at_utc: "2026-10-20T13:00:00Z",
        accounts: 1,
        orders_seen: 2,
        stored_new: 1,
        already_stored: 0,
        skipped: {
          not_filled: 1,
          unsupported_currency: 0,
          unknown_instrument: 0,
        },
        conflicts: [],
      });
    },
    previewImport: () =>
      Promise.resolve(
        fixture<ImportPreviewResponse>("import-preview-response.json"),
      ),
    commitImport: (request) => {
      importRequests.push(request);
      imported.push(
        ...fixture<ImportedLedgerResponse>(
          "imported-ledger-response.json",
        ).executions.map((item) => ({
          ...item,
          instrument_id: "us:synth:xnas:2026",
          // Inside the single bar the fake serves, so the marker is drawn.
          executed_at_utc: "2026-10-09T13:31:00Z",
        })),
      );
      return Promise.resolve(fixture<ImportBatch>("import-batch.json"));
    },
    recordManual: (request) => {
      manualRequests.push(request);
      const record: ManualExecution = {
        kind: "manual_execution",
        schema_version: "0.1",
        execution_id: request.execution_id,
        instrument_id: request.instrument_id,
        side: request.side,
        quantity: request.quantity,
        price: request.price,
        currency: "USD",
        asserted_at_utc: "2026-10-12T00:00:00Z",
        time_precision: request.time_precision,
        executed_at_utc: "2026-10-09T13:31:00Z",
        selected_interval_start_utc: request.selected_interval_start_utc,
        selected_interval_end_utc: request.selected_interval_end_utc,
        evidence_status: "unverified",
        fees: request.fees,
        memo: request.memo,
      };
      manual.push(record);
      return Promise.resolve(record);
    },
    recordScenario: (request) => {
      scenarioRequests.push(request);
      const record: ScenarioDefinition = {
        kind: "scenario_definition",
        schema_version: "0.1",
        scenario_id: request.scenario_id,
        version: 1,
        instrument_id: request.instrument_id,
        origin: "hypothetical",
        direction: request.direction,
        entry_price: request.entry_price,
        exit_price: request.exit_price,
        quantity: request.quantity,
        currency: "USD",
        fee_assumption: request.fee_assumption,
        slippage_assumption: request.slippage_assumption,
        entry_interval_start_utc: request.entry_interval_start_utc,
        exit_interval_start_utc: "2026-10-09T13:34:00Z",
        created_at_utc: "2026-10-12T00:00:00Z",
      };
      scenarios.push(record);
      return Promise.resolve(record);
    },
  };
}

function memoryStorage(): Storage {
  const values = new Map<string, string>();
  return {
    get length() {
      return values.size;
    },
    clear: () => values.clear(),
    getItem: (key) => values.get(key) ?? null,
    key: () => null,
    removeItem: (key) => void values.delete(key),
    setItem: (key, value) => void values.set(key, value),
  };
}

/** Storage with the two-chart layout on, for tests that need both charts. */
function splitStorage(): Storage {
  const storage = memoryStorage();
  storage.setItem("siw.chartSplit", "1");
  return storage;
}

function openWorkspaceMenu() {
  fireEvent.click(screen.getByRole("button", { name: /^Workspace: / }));
}

// Old rail names → sidebar item and the tab inside that panel (디자인-siw-1 r4 정리안 A).
const PANEL_ROUTE: Record<string, [string, string | null]> = {
  Watchlist: ["Watchlist", null],
  "Live quote": ["Symbol", "Live quote"],
  "Stock info": ["Symbol", "Stock info"],
  "Condition search": ["Discovery", "Condition search"],
  Research: ["Discovery", "Research"],
  Rankings: ["Discovery", "Rankings"],
  // Account and the journal now share one panel: open it, never toggle it shut.
  Account: ["Account & ledger", ""],
  "Trade journal": ["Account & ledger", ""],
  Backtest: ["Strategy lab", "Backtest"],
  "Technique cards": ["Strategy lab", "Technique cards"],
  "Trade review": ["Trade review", null],
  "Review Agent": ["Chart AI notes", null],
};

function openPanel(name: string) {
  const [item, tab] = PANEL_ROUTE[name] ?? [name, null];
  const nav = screen.getByRole("navigation", { name: "Panels" });
  const button = within(nav).getByRole("button", { name: item });
  if (tab === null) {
    // A sidebar item without tabs toggles its panel, as the old rail button did.
    fireEvent.click(button);
    return;
  }
  // Clicking an open item again would close it, so only open it when it is closed.
  if (button.getAttribute("aria-pressed") !== "true") fireEvent.click(button);
  if (!tab) return;
  // A panel with one source shows no tabs (e.g. the strategy lab without technique cards).
  const tabButton = screen.queryByRole("tab", { name: tab });
  if (tabButton) fireEvent.click(tabButton);
}

function pickTimeframe(value: string) {
  fireEvent.click(
    within(screen.getByRole("group", { name: "Timeframe" })).getByRole(
      "button",
      { name: value },
    ),
  );
}

function savedLayout(storage: Storage) {
  const library = JSON.parse(storage.getItem(LIBRARY_STORAGE_KEY) ?? "{}");
  return library.workspaces.find(
    (item: { id: string }) => item.id === library.activeId,
  ).layout;
}

describe("chart workspace", () => {
  it("renders two charts with their own settings, coverage and lineage", async () => {
    const api = fakeApi();
    render(<Workspace api={api} storage={splitStorage()} />);

    expect(await screen.findByTestId("chart-chart-1")).toHaveTextContent(
      "1 candles",
    );
    expect(await screen.findByTestId("chart-chart-2")).toBeInTheDocument();
    expect(api.barsCalls.map((call) => call.timeframe)).toEqual(["5m", "1m"]);
    const first = screen.getByRole("region", { name: /Chart 1/ });
    expect(within(first).getByText("1 partial, not final")).toBeInTheDocument();
    expect(first.querySelector(".lineage")).toHaveTextContent(
      /fake-market-data/,
    );
    expect(within(first).getByText(/early close/)).toBeInTheDocument();
  });

  it("draws the US day market by default with extended hours, from its own request", async () => {
    const api = fakeApi();
    const response = fixture<MarketBarsResponse>(
      "market-bars-response-aggregated.json",
    );
    const overnight = vi.fn(async () => ({
      ...response,
      bars: response.bars.map((bar) => ({
        ...bar,
        session: "overnight" as const,
      })),
    }));
    api.overnightBars = overnight;
    render(<Workspace api={api} storage={splitStorage()} />);
    await screen.findByTestId("chart-chart-2");
    // No separate switch: chart 1 shows extended hours, so the day market comes too.
    expect(
      screen.getByRole("button", { name: "Extended + day market" }),
    ).toHaveAttribute("aria-pressed", "true");

    const chart = screen.getByRole("region", { name: /Chart 1/ });
    expect(
      await within(chart).findByText(
        /Day market \(Blue Ocean via Alpaca BOATS\): 1 bars/,
      ),
    ).toBeInTheDocument();
    expect(overnight).toHaveBeenCalledWith(
      expect.objectContaining({
        instrumentId: "us:synth:xnas:2026",
        timeframe: "5m",
        toDate: "2026-10-09",
      }),
    );
    // The main bars are still the extended-hours ones, from the usual request.
    expect(api.barsCalls.some((call) => call.timeframe === "5m")).toBe(true);
  });

  it("changes one chart without touching the other and saves the layout", async () => {
    const api = fakeApi();
    const storage = splitStorage();
    render(<Workspace api={api} storage={storage} />);
    await screen.findByTestId("chart-chart-2");

    // The toolbar acts on the active chart, which is chart 1 at first.
    pickTimeframe("1h");
    await screen.findByRole("region", { name: /Chart 1: .* 60m/ });

    const saved = savedLayout(storage);
    expect(saved.charts[0].timeframe).toBe("60m");
    expect(saved.charts[1]).toEqual(DEFAULT_WORKSPACE.charts[1]);
    expect(api.barsCalls.at(-1)?.timeframe).toBe("60m");
  });

  it("shows the pre-market as candles on a US daily chart from its own requests", async () => {
    const api = fakeApi();
    const served = api.bars;
    const day = (date: string) => ({
      ...fixture<SessionWindow>("session-window-early-close.json"),
      session_date: date,
      is_early_close: false,
      pre_open_utc: `${date}T08:00:00Z`,
      regular_open_utc: `${date}T13:30:00Z`,
      regular_close_utc: `${date}T20:00:00Z`,
      post_close_utc: `${date}T23:59:00Z`,
    });
    api.sessions = (endDate, count) => {
      api.sessionsCalls.push({ endDate, count });
      return Promise.resolve([day("2026-10-07"), day("2026-10-08")]);
    };
    const premarket: Record<string, [string, boolean]> = {
      "2026-10-07": ["11.50", true],
      "2026-10-08": ["13.25", false],
    };
    api.bars = (request) =>
      served(request).then((response) => {
        const template = response.bars[0];
        if (request.timeframe === "1d") {
          return {
            ...response,
            bars: ["2026-10-07", "2026-10-08"].map((date) => ({
              ...template,
              timeframe: "1d",
              interval_start_utc: `${date}T13:30:00Z`,
              interval_end_utc: `${date}T20:00:00Z`,
              available_at_utc: `${date}T20:15:00Z`,
              open: "10",
              high: "12",
              low: "9",
              close: "11",
              is_final: true,
            })),
          };
        }
        if (request.timeframe !== "960m") return response;
        const date = request.startUtc.slice(0, 10);
        const [high, final] = premarket[date];
        return {
          ...response,
          bars: [
            {
              ...template,
              timeframe: "960m",
              session: "pre" as const,
              interval_start_utc: request.startUtc,
              interval_end_utc: request.endUtc,
              high,
              is_final: final,
            },
          ],
        };
      });
    const storage = memoryStorage();
    storage.setItem(
      WORKSPACE_STORAGE_KEY,
      JSON.stringify({
        ...DEFAULT_WORKSPACE,
        charts: [
          { ...DEFAULT_WORKSPACE.charts[0], timeframe: "1d" },
          DEFAULT_WORKSPACE.charts[1],
        ],
      }),
    );
    render(<Workspace api={api} storage={storage} />);
    const chart = await screen.findByTestId("chart-chart-1");
    expect(chart).toHaveTextContent("2 candles");
    expect(api.barsCalls.some((call) => call.timeframe === "960m")).toBe(false);

    fireEvent.click(screen.getByRole("button", { name: "Pre-market" }));

    // One pre-market window per session, never merged into the daily bars.
    await waitFor(() =>
      expect(chart).toHaveTextContent(
        "2 candles · no markers · PM 11.5, 13.25?",
      ),
    );
    expect(
      api.barsCalls
        .filter((call) => call.timeframe === "960m")
        .map((call) => [call.startUtc, call.endUtc])
        .sort(),
    ).toEqual([
      ["2026-10-07T08:00:00Z", "2026-10-07T13:30:00Z"],
      ["2026-10-08T08:00:00Z", "2026-10-08T13:30:00Z"],
    ]);
    const region = screen.getByRole("region", { name: /Chart 1/ });
    expect(region.querySelector(".legend-premarket")).toHaveTextContent(
      /^Pre-market O \S+ H 13\.25 L \S+ C \S+ \(not final\)$/,
    );
    expect(
      within(region).getByText(/Pre-market \(04:00.*: 2 of the newest 60/),
    ).toBeInTheDocument();
    expect(savedLayout(storage).charts[0].premarketHigh).toBe(true);

    // Intraday charts have no such switch.
    pickTimeframe("5m");
    expect(screen.queryByRole("button", { name: "Pre-market" })).toBeNull();
  });

  it("marks a split on the chart and says where it came from", async () => {
    const api = fakeApi();
    const served = api.bars;
    let first = "";
    let ready: () => void = () => undefined;
    const barsServed = new Promise<void>((resolve) => {
      ready = resolve;
    });
    api.bars = (request) =>
      served(request).then((response) => {
        first ||= response.bars[0]?.interval_start_utc.slice(0, 10) ?? "";
        ready();
        return response;
      });
    api.filingSplits = async (instrumentId) => {
      await barsServed;
      return {
        kind: "filing_splits_response",
        schema_version: "0.1",
        instrument_id: instrumentId,
        status: "unavailable",
        filings_from: null,
        as_of: null,
        rows: [],
        compared_with: "alpaca-corporate-actions",
        differences: [],
        events: [
          {
            kind: "not_compared",
            filing: null,
            provider: { on: first, numerator: 10, denominator: 1 },
          },
        ],
      };
    };
    render(<Workspace api={api} storage={memoryStorage()} />);
    const chart = await screen.findByTestId("chart-chart-1");
    await waitFor(() => expect(chart).toHaveTextContent("Split 10:1"));
  });

  it("labels filing split readings under a daily chart, and hides them in a replay", async () => {
    const api = fakeApi();
    const asked = vi.fn();
    api.filingSplits = (instrumentId) => {
      asked(instrumentId);
      return Promise.resolve({
        kind: "filing_splits_response",
        schema_version: "0.1",
        instrument_id: instrumentId,
        status: "found",
        filings_from: "2021-11-02",
        as_of: "2026-11-01",
        rows: [
          {
            effective: "2025-05-19",
            numerator: 1,
            denominator: 15,
            status: "confirmed",
          },
          {
            effective: "2025-01-24",
            numerator: 1,
            denominator: 100,
            status: "conflict",
          },
        ],
        compared_with: "alpaca-corporate-actions",
        differences: [
          {
            kind: "filing_unconfirmed",
            filing: null,
            provider: { on: "2025-01-27", numerator: 1, denominator: 100 },
          },
        ],
        events: [],
      });
    };
    const storage = memoryStorage();
    storage.setItem(
      WORKSPACE_STORAGE_KEY,
      JSON.stringify({
        ...DEFAULT_WORKSPACE,
        charts: [
          { ...DEFAULT_WORKSPACE.charts[0], timeframe: "1d" },
          DEFAULT_WORKSPACE.charts[1],
        ],
      }),
    );
    render(<Workspace api={api} storage={storage} />);
    const note = await screen.findByText(/Splits read from filings/);
    expect(note).toHaveTextContent("not cross-checked: 2025-05-19 1:15.");
    expect(note).toHaveTextContent("Unresolved readings: 1.");
    expect(note).toHaveTextContent("does not say which is wrong");

    fireEvent.click(screen.getByRole("button", { name: /Replay/ }));
    // The chart's candles may still be loading when the note shows (flaky in CI): wait for
    // the candle button rather than expecting it at once.
    fireEvent.click(
      await screen.findByRole("button", {
        name: "click first candle of chart-1",
      }),
    );
    await waitFor(() =>
      expect(screen.queryByText(/Splits read from filings/)).toBeNull(),
    );
  });

  it("keeps the other pre-market candles when one session fails", async () => {
    const api = fakeApi();
    const served = api.bars;
    const session = (date: string): SessionWindow => ({
      ...fixture<SessionWindow>("session-window-early-close.json"),
      session_date: date,
      is_early_close: false,
      pre_open_utc: `${date}T08:00:00Z`,
      regular_open_utc: `${date}T13:30:00Z`,
      regular_close_utc: `${date}T20:00:00Z`,
      post_close_utc: `${date}T23:59:00Z`,
    });
    api.sessions = () =>
      Promise.resolve([session("2026-10-07"), session("2026-10-08")]);
    api.bars = (request) => {
      if (request.timeframe !== "960m") return served(request);
      if (request.startUtc.startsWith("2026-10-07")) {
        return Promise.reject(new Error("cache trouble"));
      }
      return served(request).then((response) => ({
        ...response,
        bars: [
          {
            ...response.bars[0],
            timeframe: "960m",
            session: "pre" as const,
            interval_start_utc: request.startUtc,
            interval_end_utc: request.endUtc,
            high: "104",
            is_final: true,
          },
        ],
      }));
    };
    const storage = memoryStorage();
    storage.setItem(
      WORKSPACE_STORAGE_KEY,
      JSON.stringify({
        ...DEFAULT_WORKSPACE,
        charts: [
          {
            ...DEFAULT_WORKSPACE.charts[0],
            timeframe: "1d",
            premarketHigh: true,
          },
          DEFAULT_WORKSPACE.charts[1],
        ],
      }),
    );
    render(<Workspace api={api} storage={storage} />);
    expect(
      await screen.findByText(/1 sessions could not be loaded/),
    ).toBeInTheDocument();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("scales pre-market candles to split-adjusted daily candles", async () => {
    const api = fakeApi();
    const served = api.bars;
    const date = "2026-10-08";
    api.sessions = () =>
      Promise.resolve([
        {
          ...fixture<SessionWindow>("session-window-early-close.json"),
          session_date: date,
          is_early_close: false,
          pre_open_utc: `${date}T08:00:00Z`,
          regular_open_utc: `${date}T13:30:00Z`,
          regular_close_utc: `${date}T20:00:00Z`,
          post_close_utc: `${date}T23:59:00Z`,
        },
      ]);
    api.bars = (request) =>
      served(request).then((response) => {
        const template = response.bars[0];
        if (request.timeframe === "1d") {
          const adjusted = request.adjustment === "split_adjusted";
          return {
            ...response,
            coverage: {
              ...response.coverage,
              adjustment: adjusted ? "split_adjusted" : "raw",
            },
            bars: [
              {
                ...template,
                timeframe: "1d",
                interval_start_utc: `${date}T13:30:00Z`,
                interval_end_utc: `${date}T20:00:00Z`,
                available_at_utc: `${date}T20:15:00Z`,
                close: adjusted ? "25" : "100",
                is_final: true,
              },
            ],
          };
        }
        if (request.timeframe !== "960m") return response;
        return {
          ...response,
          bars: [
            {
              ...template,
              timeframe: "960m",
              session: "pre" as const,
              interval_start_utc: request.startUtc,
              interval_end_utc: request.endUtc,
              high: "104",
              is_final: true,
            },
          ],
        };
      });
    const storage = memoryStorage();
    storage.setItem(
      WORKSPACE_STORAGE_KEY,
      JSON.stringify({
        ...DEFAULT_WORKSPACE,
        charts: [
          {
            ...DEFAULT_WORKSPACE.charts[0],
            timeframe: "1d",
            premarketHigh: true,
          },
          DEFAULT_WORKSPACE.charts[1],
        ],
      }),
    );
    render(<Workspace api={api} storage={storage} />);
    const chart = await screen.findByTestId("chart-chart-1");
    await waitFor(() => expect(chart).toHaveTextContent("PM 26"));
    const region = screen.getByRole("region", { name: /Chart 1/ });
    expect(
      within(region).getByText(/scaled by that day's split ratio/),
    ).toBeInTheDocument();
  });

  it("says a chart request timed out in the user's words", async () => {
    const api = fakeApi();
    api.bars = () =>
      Promise.reject(
        new MarketApiError(
          "The local API did not answer in time. Try again.",
          "request_timeout",
        ),
      );
    render(<Workspace api={api} storage={memoryStorage()} />);
    const alerts = await screen.findAllByText(/did not answer in time/);
    expect(alerts[0]).toHaveTextContent(/data source may be slow/);
  });

  it("explains a closed day instead of drawing an empty chart", async () => {
    const storage = memoryStorage();
    storage.setItem(
      WORKSPACE_STORAGE_KEY,
      JSON.stringify({
        ...DEFAULT_WORKSPACE,
        charts: [
          { ...DEFAULT_WORKSPACE.charts[0], sessionDate: "2026-11-26" },
          DEFAULT_WORKSPACE.charts[1],
        ],
      }),
    );

    render(<Workspace api={fakeApi()} storage={storage} />);

    expect(
      await screen.findByText("2026-11-26 is not a trading day."),
    ).toBeInTheDocument();
  });

  it("persists the sync toggle", async () => {
    const storage = memoryStorage();
    render(<Workspace api={fakeApi()} storage={storage} />);
    await screen.findByTestId("chart-chart-1");

    openWorkspaceMenu();
    fireEvent.click(screen.getByLabelText("Sync visible time range"));

    expect(savedLayout(storage).syncTimeRange).toBe(false);
  });

  it("applies a template to both charts explicitly and can undo it", async () => {
    const api = fakeApi();
    render(<Workspace api={api} storage={splitStorage()} newId={sequence()} />);
    await screen.findByTestId("chart-chart-1");

    openWorkspaceMenu();
    fireEvent.change(screen.getByLabelText("Layout template"), {
      target: { value: "review" },
    });
    fireEvent.click(
      screen.getByRole("button", { name: "Apply to both charts" }),
    );

    expect(
      await screen.findByRole("region", { name: /Chart 1: .* 5m/ }),
    ).toBeInTheDocument();
    expect(
      await screen.findByRole("region", { name: /Chart 2: .* 60m/ }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Sync visible time range")).toBeChecked();

    fireEvent.click(screen.getByRole("button", { name: "Undo" }));

    expect(
      await screen.findByRole("region", { name: /Chart 2: .* 1m/ }),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Undo" })).toBeDisabled();
  });

  it("saves, switches, renames and deletes named workspaces", async () => {
    const storage = memoryStorage();
    render(<Workspace api={fakeApi()} storage={storage} newId={sequence()} />);
    await screen.findByTestId("chart-chart-1");

    openWorkspaceMenu();
    fireEvent.click(screen.getByRole("button", { name: "Save as…" }));
    fireEvent.change(screen.getByLabelText("New workspace name"), {
      target: { value: "default" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(screen.getByRole("alert")).toHaveTextContent("already exists");

    fireEvent.change(screen.getByLabelText("New workspace name"), {
      target: { value: "Scalping" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    pickTimeframe("30m");
    await screen.findByRole("region", { name: /Chart 1: .* 30m/ });

    fireEvent.change(screen.getByLabelText("Workspace"), {
      target: { value: "id-1" },
    });
    expect(
      await screen.findByRole("region", { name: /Chart 1: .* 5m/ }),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Rename" }));
    fireEvent.change(screen.getByLabelText("Workspace name"), {
      target: { value: "Main" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save name" }));
    expect(screen.getByRole("option", { name: "Main" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Delete" }));
    expect(
      await screen.findByRole("region", { name: /Chart 1: .* 30m/ }),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Delete" })).toBeDisabled();
    const library = JSON.parse(storage.getItem(LIBRARY_STORAGE_KEY) ?? "{}");
    expect(
      library.workspaces.map((item: { name: string }) => item.name),
    ).toEqual(["Scalping"]);
  });

  it("records an actual execution from a candle without treating the candle as the fill", async () => {
    const api = fakeApi();
    render(<Workspace api={api} storage={splitStorage()} newId={sequence()} />);
    fireEvent.click(
      await screen.findByRole("button", {
        name: "click first candle of chart-1",
      }),
    );

    const form = screen.getByRole("form", { name: "Trade entry" });
    expect(within(form).getByText(/Context only/)).toBeInTheDocument();
    expect(within(form).getByLabelText("Fill price (USD)")).toHaveValue("");
    fireEvent.change(within(form).getByLabelText("Quantity"), {
      target: { value: "10" },
    });
    fireEvent.change(within(form).getByLabelText("Fill price (USD)"), {
      target: { value: "250.20" },
    });
    fireEvent.change(within(form).getByLabelText("Fill time (ET)"), {
      target: { value: "09:31" },
    });
    fireEvent.click(
      within(form).getByRole("button", { name: "Record actual execution" }),
    );

    // Both charts show the same instrument and day, so both carry the marker.
    expect(await screen.findAllByText(/M buy 10/, onChart)).toHaveLength(2);
    expect(api.manualRequests[0]).toMatchObject({
      price: "250.20",
      executed_date_et: "2026-10-09",
      executed_time_et: "09:31",
      selected_interval_start_utc: "2026-10-09T13:30:00Z",
    });
    openPanel("Trade journal");
    const actual = screen.getByRole("region", { name: "Trade journal" });
    expect(within(actual).getByText("250.20")).toBeInTheDocument();
    expect(
      within(actual).getByText("No hypothetical scenarios yet."),
    ).toBeInTheDocument();
    // The reconciliation view sits under the ledgers in the same panel.
    const reconciliation = await screen.findByRole("region", {
      name: /^Reconciliation/,
    });
    expect(
      await within(reconciliation).findByText("2 matched"),
    ).toBeInTheDocument();
  });

  it("keeps hypothetical scenarios in their own ledger", async () => {
    const api = fakeApi();
    render(
      <Workspace api={api} storage={memoryStorage()} newId={sequence()} />,
    );
    fireEvent.click(
      await screen.findByRole("button", {
        name: "click first candle of chart-1",
      }),
    );

    const form = screen.getByRole("form", { name: "Trade entry" });
    fireEvent.click(
      within(form).getByRole("tab", { name: "Hypothetical scenario" }),
    );
    fireEvent.change(within(form).getByLabelText("Quantity"), {
      target: { value: "5" },
    });
    fireEvent.change(within(form).getByLabelText("Entry price"), {
      target: { value: "250" },
    });
    fireEvent.change(within(form).getByLabelText("Exit price"), {
      target: { value: "251" },
    });
    fireEvent.change(within(form).getByLabelText(/Exit time/), {
      target: { value: "09:34" },
    });
    fireEvent.click(
      within(form).getByRole("button", { name: "Save hypothetical scenario" }),
    );

    await waitFor(() => expect(api.scenarioRequests).toHaveLength(1));
    openPanel("Trade journal");
    expect(
      await screen.findByText(/9 USD \(gross 10, costs 1\)/),
    ).toBeInTheDocument();
    expect(api.manualRequests).toEqual([]);
    expect(api.scenarioRequests[0]).toMatchObject({
      entry_interval_start_utc: "2026-10-09T13:30:00Z",
      exit_time_et: "09:34",
    });
    expect(
      screen.getByText(
        "No actual executions recorded. Click a candle to add one.",
      ),
    ).toBeInTheDocument();
  });

  it("says plainly when the journal is off", async () => {
    render(
      <Workspace
        api={fakeApi({ journalOff: true })}
        storage={memoryStorage()}
      />,
    );

    await screen.findByTestId("chart-chart-1");
    openPanel("Trade journal");
    expect(await screen.findByText(/Trade journal is off/)).toBeInTheDocument();
  });

  it("previews a statement, requires a duplicate decision and adds a third ledger", async () => {
    const api = fakeApi();
    render(
      <Workspace api={api} storage={memoryStorage()} newId={sequence()} />,
    );
    await screen.findByTestId("chart-chart-1");

    // The statement import sits at the bottom of the journal panel.
    openPanel("Trade journal");
    fireEvent.click(screen.getByText("Import broker statement (CSV or Excel)"));
    const csv = new File(["Date/Time,Symbol\n"], "without_ids.csv", {
      type: "text/csv",
    });
    fireEvent.change(screen.getByLabelText("CSV or .xlsx file"), {
      target: { files: [csv] },
    });
    fireEvent.change(screen.getByLabelText(/Broker label/), {
      target: { value: "Example Broker" },
    });
    const preview = screen.getByRole("button", { name: "Preview" });
    await waitFor(() => expect(preview).toBeEnabled());
    fireEvent.click(preview);

    expect(await screen.findByText("Possible duplicate")).toBeInTheDocument();
    expect(screen.getByText(/matches row 1/)).toBeInTheDocument();
    const commit = screen.getByRole("button", { name: "Commit import" });
    expect(commit).toBeDisabled();
    fireEvent.change(screen.getByLabelText("Decision for row 2"), {
      target: { value: "import" },
    });
    fireEvent.click(commit);

    expect(
      await screen.findByText(/Imported 3 of 3 rows from without_ids.csv/),
    ).toBeInTheDocument();
    expect(api.importRequests[0].decisions).toEqual({ "2": "import" });
    expect(
      await screen.findByText(/kept after duplicate review/),
    ).toBeInTheDocument();
    expect(
      (await screen.findAllByText(/I buy/, onChart)).length,
    ).toBeGreaterThan(0);
    expect(
      screen.getByText(
        "No actual executions recorded. Click a candle to add one.",
      ),
    ).toBeInTheDocument();
  });

  it("shows the watchlist and puts a picked symbol in the active chart", async () => {
    const storage = splitStorage();
    render(<Workspace api={fakeApi()} storage={storage} />);
    const watchlist = await screen.findByRole("complementary", {
      name: "Watchlist",
    });
    await screen.findByTestId("chart-chart-2");
    expect(await within(watchlist).findByText("202.50")).toBeInTheDocument();
    expect(within(watchlist).getByText("+1.25%")).toBeInTheDocument();
    expect(await within(watchlist).findByText("no bars")).toBeInTheDocument();

    // Chart 2 becomes active by interacting with it; the pick goes there.
    const second = screen.getByRole("region", { name: /Chart 2/ });
    fireEvent.pointerDown(second);
    fireEvent.click(
      within(watchlist).getByRole("button", {
        name: "Show AAPL in the active chart",
      }),
    );
    await screen.findByRole("region", { name: /Chart 2: AAPL/ });
    expect(savedLayout(storage).charts[1].instrumentId).toBe(
      "us:aapl:xnas:2026",
    );
    expect(savedLayout(storage).charts[0].instrumentId).toBe(
      "us:synth:xnas:2026",
    );
  });

  it("opens the symbol search when a letter is typed or on Ctrl+K", async () => {
    render(<Workspace api={fakeApi()} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    fireEvent.keyDown(document.body, { key: "a" });
    const search = within(
      screen.getByRole("dialog", { name: "Search symbol" }),
    ).getByRole("textbox", { name: "Search symbol" });
    expect(search).toHaveValue("A");
    // Typing into the search box itself is not taken as a shortcut.
    fireEvent.keyDown(search, { key: "Escape" });
    expect(
      screen.queryByRole("dialog", { name: "Search symbol" }),
    ).not.toBeInTheDocument();
    fireEvent.keyDown(document.body, { key: "k", ctrlKey: true });
    expect(
      within(screen.getByRole("dialog", { name: "Search symbol" })).getByRole(
        "textbox",
      ),
    ).toHaveValue("");
  });

  it("opens on today at the exchange, or its last session when closed", async () => {
    const api = fakeApi();
    const today = todayIn(US_ZONE);
    const storage = memoryStorage();
    api.sessions = vi.fn(async (endDate: string) =>
      endDate === today
        ? [
            {
              ...fixture<SessionWindow>("session-window-early-close.json"),
              session_date: "2026-10-23",
            },
          ]
        : [],
    );
    render(<Workspace api={api} storage={storage} openOnToday />);
    await screen.findByTestId("chart-chart-1");
    await waitFor(() =>
      expect(savedLayout(storage).charts[0].sessionDate).toBe("2026-10-23"),
    );
    expect(api.sessions).toHaveBeenCalledWith(today, 1, "XNAS");
  });

  it("searches symbols and steps the session date", async () => {
    const storage = memoryStorage();
    render(<Workspace api={fakeApi()} storage={storage} />);
    await screen.findByTestId("chart-chart-1");

    fireEvent.click(screen.getByRole("button", { name: "Instrument" }));
    const popover = screen.getByRole("dialog", { name: "Search symbol" });
    const search = within(popover).getByRole("textbox", {
      name: "Search symbol",
    });
    fireEvent.change(search, { target: { value: "aa" } });
    expect(
      within(popover).queryByRole("button", { name: /SYNTH/ }),
    ).not.toBeInTheDocument();
    fireEvent.keyDown(search, { key: "Enter" });
    await screen.findByRole("region", { name: /Chart 1: AAPL/ });

    fireEvent.click(screen.getByRole("button", { name: "Next day" }));
    expect(savedLayout(storage).charts[0].sessionDate).toBe("2026-10-10");
  });

  it("finds any US stock by ticker or name, charts it and keeps it", async () => {
    const api = fakeApi();
    const storage = memoryStorage();
    const { unmount } = render(<Workspace api={api} storage={storage} />);
    await screen.findByTestId("chart-chart-1");

    fireEvent.click(screen.getByRole("button", { name: "Instrument" }));
    const popover = screen.getByRole("dialog", { name: "Search symbol" });
    fireEvent.change(
      within(popover).getByRole("textbox", { name: "Search symbol" }),
      { target: { value: "nvid" } },
    );
    expect(within(popover).getByText("Searching all US stocks…")).toBeVisible();
    fireEvent.click(
      await within(popover).findByRole("button", {
        name: /NVDA.*NVIDIA Corporation Common Stock · XNAS/,
      }),
    );

    await screen.findByRole("region", { name: /Chart 1: NVDA/ });
    await waitFor(() =>
      expect(
        api.barsCalls.some((call) => call.instrumentId === "us:nvda:xnas:2026"),
      ).toBe(true),
    );
    // Added to the watchlist, removable there, and remembered on this device.
    expect(
      screen.getByRole("button", { name: "Remove NVDA from the watchlist" }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Remove AAPL from the watchlist" }),
    ).not.toBeInTheDocument();
    unmount();

    render(<Workspace api={fakeApi()} storage={storage} />);
    await screen.findByRole("region", { name: /Chart 1: NVDA/ });
    fireEvent.click(
      screen.getByRole("button", { name: "Remove NVDA from the watchlist" }),
    );
    expect(
      screen.queryByRole("button", { name: "Show NVDA in the active chart" }),
    ).not.toBeInTheDocument();
  });

  it("shows the live quote of the active chart and explains a missing Toss key", async () => {
    const api = fakeApi();
    const { unmount } = render(
      <Workspace api={api} storage={memoryStorage()} />,
    );
    await screen.findByTestId("chart-chart-1");
    openPanel("Live quote");
    const panel = await screen.findByRole("region", { name: "Live quote" });
    // The last price and the latest trade.
    expect(await within(panel).findAllByText("252.31")).toHaveLength(2);
    expect(within(panel).getByText("252.33")).toBeInTheDocument();
    expect(within(panel).getByText("10:59:58 ET")).toBeInTheDocument();
    unmount();

    const offline = fakeApi();
    offline.liveQuote = () =>
      Promise.reject(new MarketApiError("no key", "quote_source_unavailable"));
    render(<Workspace api={offline} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    openPanel("Live quote");
    // A missing key is a setting to make, not an error: a status notice, titled.
    const notice = await screen.findByText(
      /register an enabled real-account Toss key/,
    );
    expect(notice.closest('[role="status"]')).toHaveTextContent(
      "Toss key needed",
    );
  });

  it("shows stock info, the reference rate and market-hour differences", async () => {
    render(<Workspace api={fakeApi()} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    openPanel("Stock info");
    const panel = await screen.findByRole("region", { name: "Stock info" });
    expect(await within(panel).findByText("신스 (Synth Corp)")).toBeVisible();
    expect(within(panel).getByText("VI_STATIC")).toBeVisible();
    expect(
      within(panel).getByText(/USD\/KRW reference rate 1331.27/),
    ).toBeVisible();
    expect(within(panel).getByText("Charts use 16:00 – 20:00")).toBeVisible();
  });

  it("runs a connected Kiwoom condition and charts a matched ticker", async () => {
    const api = fakeApi();
    render(<Workspace api={api} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    openPanel("Condition search");
    const panel = await screen.findByRole("region", {
      name: "Kiwoom condition search",
    });
    // A connected condition that is not saved in 영웅문Global is named, not offered.
    expect(
      await within(panel).findByText(
        /Not saved in 영웅문Global: SIW_당일급등주/,
      ),
    ).toBeVisible();
    expect(
      within(panel).queryByRole("button", { name: "SIW_당일급등주" }),
    ).not.toBeInTheDocument();
    fireEvent.click(
      within(panel).getByRole("button", { name: "SIW_전일급등주" }),
    );
    expect(
      await within(panel).findByText(/2 rows · SIW_전일급등주/),
    ).toBeVisible();
    expect(
      within(panel).getByRole("button", { name: "SIW_전일급등주" }),
    ).toHaveAttribute("aria-pressed", "true");
    expect(within(panel).getByText("-14.19%")).toHaveClass("legend-down");
    // A ticker the app does not know is shown but cannot be opened.
    expect(
      within(panel).queryByRole("button", { name: /ZZZQ/ }),
    ).not.toBeInTheDocument();
    fireEvent.click(within(panel).getByRole("button", { name: /NVDA/ }));
    await waitFor(() =>
      expect(
        api.barsCalls.some((call) => call.instrumentId === "us:nvda:xnas:2026"),
      ).toBe(true),
    );
  });

  it("reads Toss research tables with their documented options", async () => {
    const api = fakeApi();
    render(<Workspace api={api} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    openPanel("Research");
    const panel = await screen.findByRole("region", { name: "Research" });
    expect(await within(panel).findByText("SOXL")).toBeVisible();
    expect(api.researchCalls[0]).toEqual({
      dataset: "rankings",
      key: null,
      params: {
        type: "MARKET_TRADING_AMOUNT",
        marketCountry: "US",
        duration: "1d",
      },
    });

    // Korean trading trends need a KRX code before anything is requested.
    fireEvent.change(within(panel).getByLabelText("Table"), {
      target: { value: "stock_short_selling" },
    });
    expect(within(panel).getByText(/Korean stocks only/)).toBeVisible();
    const calls = api.researchCalls.length;
    fireEvent.change(within(panel).getByLabelText("Korean stock code"), {
      target: { value: "005930" },
    });
    await waitFor(() => expect(api.researchCalls.length).toBe(calls + 1));
    expect(api.researchCalls.at(-1)?.key).toBe("005930");
    fireEvent.click(
      await within(panel).findByRole("button", { name: "Older rows" }),
    );
    await waitFor(() =>
      expect(api.researchCalls.at(-1)?.params.until).toBe("2026-10-16"),
    );
  });

  it("lists Toss rankings and opens a ranked stock in the active chart", async () => {
    const api = fakeApi();
    render(<Workspace api={api} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    openPanel("Rankings");
    const panel = await screen.findByRole("region", { name: "Rankings" });
    expect(await within(panel).findByText("엔비디아")).toBeVisible();
    expect(api.rankingCalls[0]).toEqual({
      ranking: "MARKET_TRADING_AMOUNT",
      market: "US",
      duration: "1d",
      excludeCaution: false,
      count: 50,
    });
    // Exact digits, grouped; the change rate as a percentage.
    expect(within(panel).getByText("729,711,095,863")).toBeVisible();
    expect(within(panel).getByText("-5.66%")).toBeVisible();
    // A symbol the symbol list does not know cannot be opened.
    expect(
      within(panel).queryByRole("button", {
        name: "Show SOXL in the active chart",
      }),
    ).not.toBeInTheDocument();

    // Gainers have no realtime ranking: the option is offered disabled.
    fireEvent.change(within(panel).getByLabelText("Ranking"), {
      target: { value: "TOP_GAINERS" },
    });
    expect(
      within(panel).getByRole("option", { name: "Realtime" }),
    ).toBeDisabled();
    fireEvent.change(within(panel).getByLabelText("Period"), {
      target: { value: "1w" },
    });
    await waitFor(() =>
      expect(api.rankingCalls.at(-1)).toMatchObject({
        ranking: "TOP_GAINERS",
        duration: "1w",
      }),
    );

    fireEvent.click(
      await within(panel).findByRole("button", {
        name: "Show NVDA in the active chart",
      }),
    );
    await screen.findByRole("region", { name: /Chart 1: NVDA/ });
    await waitFor(() =>
      expect(
        api.barsCalls.some((call) => call.instrumentId === "us:nvda:xnas:2026"),
      ).toBe(true),
    );

    // Investor rankings are Korean only and take an investor instead of a period.
    fireEvent.change(within(panel).getByLabelText("Ranking"), {
      target: { value: "NET_BUY" },
    });
    expect(within(panel).getByLabelText("Market")).toBeDisabled();
    fireEvent.change(within(panel).getByLabelText("Investor"), {
      target: { value: "institution" },
    });
    await waitFor(() =>
      expect(api.rankingCalls.at(-1)).toEqual({
        ranking: "NET_BUY",
        market: "KR",
        investor: "institution",
        count: 50,
      }),
    );
    expect(await within(panel).findByText("386,487,682,000")).toBeVisible();
  });

  it("shows the Toss account read-only and syncs fills into the journal", async () => {
    render(<Workspace api={fakeApi()} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    openPanel("Account");
    const panel = await screen.findByRole("region", {
      name: "Broker accounts",
    });
    expect(
      await within(panel).findByText("Account ****8901 (BROKERAGE)"),
    ).toBeVisible();
    expect(within(panel).getByText(/Read-only/)).toBeVisible();
    fireEvent.click(within(panel).getByRole("button", { name: "Check" }));
    expect(await within(panel).findByText("7")).toBeVisible();

    fireEvent.click(
      within(panel).getByRole("button", { name: "Sync fills to the journal" }),
    );
    expect(await within(panel).findByRole("status")).toHaveTextContent(
      "1 new, 0 already stored, 1 without fills",
    );
    openPanel("Trade journal");
    const heading = await screen.findByText(
      "Broker API executions (Toss, Kiwoom, Meritz)",
    );
    const ledger = heading.closest(".ledger") as HTMLElement;
    expect(await within(ledger).findByText("250.10")).toBeVisible();
    expect(within(ledger).getByText("0.25")).toBeVisible();
  });

  it("shows the Meritz account and syncs its fills", async () => {
    const api = fakeApi();
    api.meritzAccount = () =>
      Promise.resolve({
        kind: "broker_account_snapshot",
        schema_version: "0.1",
        broker_id: "meritz",
        observed_at_utc: "2026-10-20T13:00:00Z",
        accounts: [
          {
            account_ref: "meritz-abc",
            account_seq: 1,
            account_suffix: null,
            account_type: "해외주식",
            summary: null,
            holdings: [
              {
                symbol: "AAPL",
                name: "애플",
                market_country: "US",
                currency: "USD",
                quantity: "10",
                last_price: "309.6",
                average_purchase_price: "247.1084",
                purchase_amount: "2471.084",
                market_value: "3096",
                profit_loss: "624.92",
                profit_loss_rate: "25.29",
                daily_profit_loss: null,
                commission: null,
                tax: null,
              },
            ],
            buying_power: { usd: "13233.19", krw: null },
            commission_rates: [],
            open_orders: [],
            open_conditional_orders: [],
            errors: [],
          },
        ],
      });
    const since: (string | undefined)[] = [];
    api.syncMeritz = (from) => {
      since.push(from);
      return Promise.resolve({
        kind: "broker_sync_result",
        schema_version: "0.1",
        broker_id: "meritz",
        synced_at_utc: "2026-10-20T13:00:00Z",
        accounts: 1,
        orders_seen: 3,
        stored_new: 2,
        already_stored: 0,
        skipped: {
          not_filled: 0,
          unsupported_currency: 0,
          unknown_instrument: 0,
          time_unresolved: 1,
        },
        conflicts: [],
      });
    };
    render(<Workspace api={api} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    openPanel("Account");
    const panel = await screen.findByRole("region", {
      name: "Broker accounts",
    });
    const heading = await within(panel).findByText("Meritz account (해외주식)");
    const account = heading.closest(".ledger") as HTMLElement;
    expect(within(account).getByText("309.6")).toBeVisible();
    // The sellable check is a Toss query; Meritz rows have none.
    expect(within(account).queryByRole("button", { name: "Check" })).toBeNull();
    // Kiwoom and Meritz syncs sit behind the sync button's menu (디자인-siw-4 A1).
    fireEvent.click(
      within(panel).getByRole("button", { name: "Other broker syncs" }),
    );
    fireEvent.change(within(panel).getByLabelText("From (Kiwoom, Meritz)"), {
      target: { value: "2026-01-02" },
    });
    fireEvent.click(
      within(panel).getByRole("button", { name: "Sync Meritz US fills" }),
    );
    expect(await within(panel).findByRole("status")).toHaveTextContent(
      /2 new.*Meritz: 1 orders whose time falls in no US session/,
    );
    expect(since).toEqual(["2026-01-02"]);
  });

  it("switches the live quote and the relay to Meritz and remembers it", async () => {
    const api = fakeApi();
    const storage = memoryStorage();
    render(<Workspace api={api} storage={storage} />);
    await screen.findByTestId("chart-chart-1");
    openPanel("Live quote");
    const panel = await screen.findByRole("region", { name: "Live quote" });
    await waitFor(() => expect(api.quoteSources).toContain("toss"));
    expect(api.realtime.sources).toEqual(["toss"]);
    fireEvent.change(within(panel).getByLabelText("Source"), {
      target: { value: "meritz" },
    });
    await waitFor(() => expect(api.quoteSources.at(-1)).toBe("meritz"));
    expect(api.realtime.sources.at(-1)).toBe("meritz");
    // The new socket is told the symbols again.
    expect(api.realtime.symbols.at(-1)).toEqual(["SYNTH"]);
    expect(storage.getItem("siw.liveSource")).toBe("meritz");
  });

  function liveBarsApi() {
    const base = fakeApi();
    const liveBars = {
      symbols: [] as string[][],
      push: (() => {}) as (event: RealtimeEvent) => void,
    };
    const api: MarketApi = {
      ...base,
      // Today's chart served by Alpaca SIP is the only kind that draws live bars.
      bars: (request) =>
        base.bars(request).then((response) => ({
          ...response,
          coverage: { ...response.coverage, source_id: "alpaca-sip" },
        })),
      openLiveBars: (onEvent) => {
        liveBars.push = (event) => act(() => onEvent(event));
        return {
          setSymbols: (symbols) => liveBars.symbols.push(symbols),
          close: () => {},
        };
      },
    };
    return { api, liveBars };
  }

  it("subscribes live bars only for today's Alpaca chart, apart from the broker relay", async () => {
    const { api, liveBars } = liveBarsApi();
    const storage = memoryStorage();
    storage.setItem(
      WORKSPACE_STORAGE_KEY,
      JSON.stringify({
        ...DEFAULT_WORKSPACE,
        charts: [
          { ...DEFAULT_WORKSPACE.charts[0], sessionDate: todayIn(US_ZONE) },
          DEFAULT_WORKSPACE.charts[1],
        ],
      }),
    );
    render(<Workspace api={api} storage={storage} />);
    await screen.findByTestId("chart-chart-1");
    await waitFor(() => expect(liveBars.symbols.at(-1)).toEqual(["SYNTH"]));
    liveBars.push({
      kind: "realtime_event",
      schema_version: "0.1",
      event: "status",
      connected: true,
      detail: null,
      subscribed: ["SYNTH"],
      rejected: [],
    });
    expect(
      await screen.findByText("Live · alpaca-sip-stream · not final"),
    ).toBeVisible();
    liveBars.push({
      kind: "realtime_event",
      schema_version: "0.1",
      event: "status",
      connected: false,
      detail: "ConnectionError: dropped",
      subscribed: [],
      rejected: [],
    });
    expect(await screen.findByText("Live disconnected")).toBeVisible();
  });

  it("asks for no live bars for a past day", async () => {
    const { api, liveBars } = liveBarsApi();
    render(<Workspace api={api} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    await screen.findAllByText(/alpaca-sip/);
    expect(liveBars.symbols.flat()).toEqual([]);
    expect(screen.queryByText(/alpaca-sip-stream/)).toBeNull();
  });

  it("shows pushed trades live and announces order updates", async () => {
    const api = fakeApi();
    render(<Workspace api={api} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    await waitFor(() => expect(api.realtime.symbols.at(-1)).toEqual(["SYNTH"]));
    openPanel("Live quote");
    const panel = await screen.findByRole("region", { name: "Live quote" });
    await within(panel).findAllByText("252.31");
    api.realtime.push({
      kind: "realtime_event",
      schema_version: "0.1",
      event: "status",
      connected: true,
      detail: null,
      subscribed: [],
      rejected: [],
    });
    api.realtime.push({
      kind: "realtime_event",
      schema_version: "0.1",
      event: "trade",
      source_id: "toss-us",
      symbol: "SYNTH",
      instrument_id: "us:synth:xnas:2026",
      price: "253.00",
      volume: "3",
      currency: "USD",
      exchange_time_utc: "2026-10-20T15:00:01.000Z",
      received_at_utc: "2026-10-20T15:00:01.050Z",
    });
    expect(await within(panel).findAllByText("253.00")).toHaveLength(2);
    expect(within(panel).getByText(/live/)).toBeVisible();

    api.realtime.push({
      kind: "realtime_event",
      schema_version: "0.1",
      event: "order",
      broker_id: "toss",
      account_ref: "toss-abc-1",
      order_event: "FILL",
      symbol: "AAPL",
      side: "BUY",
      status: "FILLED",
      filled_quantity: "10",
    });
    expect(
      await screen.findByText(/Order update: AAPL BUY FILLED/),
    ).toBeVisible();
  });

  it("shows a Korean stock in Korean time on the KRX calendar", async () => {
    const api = fakeApi();
    render(<Workspace api={api} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    expect(screen.getByText(/ ET$/)).toBeInTheDocument(); // US clock first

    fireEvent.click(screen.getByRole("button", { name: "Instrument" }));
    const popover = screen.getByRole("dialog", { name: "Search symbol" });
    fireEvent.change(
      within(popover).getByRole("textbox", { name: "Search symbol" }),
      { target: { value: "삼성" } },
    );
    fireEvent.click(
      await within(popover).findByRole("button", { name: /005930.*삼성전자/ }),
    );
    await screen.findByRole("region", { name: /Chart 1: 005930/ });
    await waitFor(() => expect(api.sessionCalendars.at(-1)).toBe("XKRX"));
    expect(screen.getByText(/ KST$/)).toBeInTheDocument();
    expect(
      api.barsCalls.some((call) => call.instrumentId === "kr:005930:xkrx:2026"),
    ).toBe(true);
  });

  it("shows the latest bar in the legend", async () => {
    render(<Workspace api={fakeApi()} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    const first = screen.getByRole("region", { name: /Chart 1/ });
    const legend = first.querySelector(".chart-legend");
    expect(legend).not.toBeNull();
    expect(legend).toHaveTextContent(/SYNTH · 5m · fake-market-data/);
    expect(legend).toHaveTextContent("not final");
  });

  it("starts a new profile on an offered instrument, not SYNTH", async () => {
    const api = fakeApi();
    const listing = fixture<MarketInstrumentsResponse>(
      "market-instruments-response.json",
    ).instruments[0];
    const spy = {
      ...listing,
      instrument: {
        ...listing.instrument,
        instrument_id: "us:spy:arcx:2026",
        symbol: "SPY",
      },
    };
    api.instruments = () => Promise.resolve([spy]);
    render(<Workspace api={api} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    await waitFor(() =>
      expect(api.barsCalls.map((call) => call.instrumentId)).toContain(
        "us:spy:arcx:2026",
      ),
    );
    expect(
      screen.queryByText(/not offered by the current data provider/),
    ).toBeNull();
    expect(api.barsCalls.map((call) => call.instrumentId)).not.toContain(
      "us:synth:xnas:2026",
    );
  });

  it("explains an instrument the current provider does not offer", async () => {
    const api = fakeApi();
    const storage = memoryStorage();
    storage.setItem(
      WORKSPACE_STORAGE_KEY,
      JSON.stringify({
        ...DEFAULT_WORKSPACE,
        charts: [
          { ...DEFAULT_WORKSPACE.charts[0], instrumentId: "us:old:xnas:2026" },
          DEFAULT_WORKSPACE.charts[1],
        ],
      }),
    );
    storage.setItem("siw.chartSplit", "1");
    render(<Workspace api={api} storage={storage} />);

    expect(
      await screen.findByText(/not offered by the current data provider/),
    ).toBeInTheDocument();
    await screen.findByTestId("chart-chart-2");
    expect(api.barsCalls.map((call) => call.instrumentId)).not.toContain(
      "us:old:xnas:2026",
    );
  });
});

function sequence(): () => string {
  let next = 0;
  return () => `id-${++next}`;
}

describe("terminal layout", () => {
  it("shows one chart by default and splits into two on request", async () => {
    const storage = memoryStorage();
    render(<Workspace api={fakeApi()} storage={storage} />);
    await screen.findByTestId("chart-chart-1");
    expect(screen.queryByTestId("chart-chart-2")).not.toBeInTheDocument();

    fireEvent.click(
      screen.getByRole("button", { name: "Two charts side by side" }),
    );
    expect(await screen.findByTestId("chart-chart-2")).toBeInTheDocument();
    expect(savedLayout(storage).layoutMode).toBe("2");

    fireEvent.click(screen.getByRole("button", { name: "Four charts" }));
    expect(await screen.findByTestId("chart-chart-4")).toBeInTheDocument();
    expect(savedLayout(storage).layoutMode).toBe("4");

    fireEvent.click(screen.getByRole("button", { name: "One chart" }));
    expect(screen.queryByTestId("chart-chart-2")).not.toBeInTheDocument();
    expect(savedLayout(storage).layoutMode).toBe("1");
  });

  it("offers the replay control and the drawing tools", async () => {
    render(<Workspace api={fakeApi()} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    const tools = screen.getByRole("toolbar", { name: "Chart tools" });
    expect(
      within(tools).getByRole("button", { name: "Trend line" }),
    ).toBeEnabled();
    const magnet = within(tools).getByRole("button", {
      name: "Magnet: snap crosshair to OHLC",
    });
    fireEvent.click(magnet);
    expect(magnet).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("button", { name: /Replay/ })).toBeEnabled();
  });

  it("closes and reopens side panels from the right rail", async () => {
    render(<Workspace api={fakeApi()} storage={memoryStorage()} />);
    await screen.findByRole("complementary", { name: "Watchlist" });
    openPanel("Watchlist");
    expect(
      screen.queryByRole("complementary", { name: "Watchlist" }),
    ).not.toBeInTheDocument();
    openPanel("Watchlist");
    expect(
      screen.getByRole("complementary", { name: "Watchlist" }),
    ).toBeInTheDocument();
  });
});

describe("floating watchlist", () => {
  it("pops out, moves, docks and remembers its window", async () => {
    const storage = memoryStorage();
    render(<Workspace api={fakeApi()} storage={storage} />);
    await screen.findByRole("complementary", { name: "Watchlist" });

    fireEvent.click(
      screen.getByRole("button", {
        name: "Open the watchlist in a floating window",
      }),
    );
    const floating = screen.getByRole("dialog", { name: "Watchlist" });
    expect(
      screen.queryByRole("complementary", { name: "Watchlist" }),
    ).not.toBeInTheDocument();
    expect(await within(floating).findByText("202.50")).toBeInTheDocument();

    // Drag the title bar 40px right and 20px down.
    const title = within(floating).getByText("Watchlist");
    fireEvent.pointerDown(title, { button: 0, clientX: 200, clientY: 100 });
    fireEvent.pointerMove(title, { clientX: 240, clientY: 120 });
    fireEvent.pointerUp(title, { clientX: 240, clientY: 120 });
    const saved = JSON.parse(storage.getItem("siw.watchlistWindow") ?? "{}");
    expect(saved).toMatchObject({ open: true, geometry: { x: 160, y: 110 } });

    fireEvent.click(
      within(floating).getByRole("button", {
        name: "Dock the watchlist in the side panel",
      }),
    );
    expect(
      screen.queryByRole("dialog", { name: "Watchlist" }),
    ).not.toBeInTheDocument();
    expect(
      screen.getByRole("complementary", { name: "Watchlist" }),
    ).toBeInTheDocument();
  });

  it("reopens floating after a reload and closes from the rail", async () => {
    const storage = memoryStorage();
    storage.setItem(
      "siw.watchlistWindow",
      JSON.stringify({
        open: true,
        geometry: { x: 10, y: 10, width: 300, height: 200 },
      }),
    );
    render(<Workspace api={fakeApi()} storage={storage} />);
    expect(
      await screen.findByRole("dialog", { name: "Watchlist" }),
    ).toBeInTheDocument();

    openPanel("Watchlist");
    expect(
      screen.queryByRole("dialog", { name: "Watchlist" }),
    ).not.toBeInTheDocument();
    expect(
      JSON.parse(storage.getItem("siw.watchlistWindow") ?? "{}").open,
    ).toBe(false);
  });
});

describe("watchlist quotes", () => {
  it("waits for the chart's bars before requesting quotes", async () => {
    const api = fakeApi();
    const serve = api.bars;
    let release = () => {};
    const gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    let barsRequested = false;
    api.bars = async (request) => {
      barsRequested = true;
      await gate;
      return serve(request);
    };
    const quote = vi.spyOn(api, "quote");
    render(<Workspace api={api} storage={memoryStorage()} />);
    const panel = await screen.findByRole("complementary", {
      name: "Watchlist",
    });
    await waitFor(() => expect(barsRequested).toBe(true));
    expect(quote).not.toHaveBeenCalled();

    release();
    expect(await within(panel).findByText("202.50")).toBeInTheDocument();
    expect(api.barsCalls).toHaveLength(1);
    expect(quote).toHaveBeenCalled();
  });

  it("requests each quote once for every watchlist view", async () => {
    const api = fakeApi();
    const quote = vi.spyOn(api, "quote");
    const storage = memoryStorage();
    storage.setItem(
      "siw.watchlistWindow",
      JSON.stringify({
        open: true,
        geometry: { x: 10, y: 10, width: 300, height: 200 },
      }),
    );
    render(<Workspace api={api} storage={storage} />);
    const floating = await screen.findByRole("dialog", { name: "Watchlist" });
    expect(await within(floating).findByText("202.50")).toBeInTheDocument();
    // Reopened floating after a reload, the watchlist is not also in the side panel.
    expect(
      screen.queryByRole("complementary", { name: "Watchlist" }),
    ).not.toBeInTheDocument();
    const instruments = (await api.instruments()).length;
    expect(quote).toHaveBeenCalledTimes(instruments);

    // Docking shows the quotes already loaded instead of requesting them again.
    fireEvent.click(
      within(floating).getByRole("button", {
        name: "Dock the watchlist in the side panel",
      }),
    );
    const panel = screen.getByRole("complementary", { name: "Watchlist" });
    expect(within(panel).getByText("202.50")).toBeInTheDocument();
    expect(quote).toHaveBeenCalledTimes(instruments);
  });

  it("asks for no watchlist quotes while its stacked section is folded, and keeps the fold", async () => {
    const api = fakeApi();
    const quote = vi.spyOn(api, "quote");
    const liveQuote = vi.spyOn(api, "liveQuote");
    const brokerAccount = vi.spyOn(api, "brokerAccount");
    const storage = memoryStorage();
    storage.setItem(
      "siw.sideStack",
      JSON.stringify({ watch: false, quote: false, account: false }),
    );
    render(<Workspace api={api} storage={storage} />);
    const panel = await screen.findByRole("complementary", {
      name: "Watchlist",
    });
    const toggle = within(panel).getByRole("button", { name: "Watchlist" });
    expect(toggle).toHaveAttribute("aria-expanded", "false");
    // Only the symbol band asks, and only for the chart's own instrument.
    await waitFor(() => expect(quote).toHaveBeenCalledTimes(1));
    const active = quote.mock.calls[0][0];
    expect(within(panel).queryByText("202.50")).not.toBeInTheDocument();
    // Folded live-quote and account sections ask their brokers nothing.
    expect(liveQuote).not.toHaveBeenCalled();
    expect(brokerAccount).not.toHaveBeenCalled();

    fireEvent.click(toggle);
    expect(await within(panel).findByText("202.50")).toBeInTheDocument();
    const instruments = (await api.instruments()).length;
    expect(quote).toHaveBeenCalledTimes(1 + instruments);
    expect(quote.mock.calls.slice(1).map((call) => call[0])).toContain(active);
    expect(JSON.parse(storage.getItem("siw.sideStack") ?? "{}")).toEqual({
      watch: true,
      quote: false,
      account: false,
    });

    // Opening the live-quote section starts its own requests; the watchlist's stay as they were.
    fireEvent.click(within(panel).getByRole("button", { name: /Live quote/ }));
    await waitFor(() => expect(liveQuote).toHaveBeenCalled());
    expect(quote).toHaveBeenCalledTimes(1 + instruments);
  });
});

describe("indicators", () => {
  it("computes an indicator on daily bars when set to a larger timeframe", async () => {
    const api = fakeApi();
    const intraday = api.bars;
    // Two final daily bars published before the chart's day: SMA(2) of 10 and 12.
    api.bars = (request) =>
      request.timeframe !== "1d"
        ? intraday(request)
        : intraday(request).then((response) => ({
            ...response,
            bars: [
              ["2026-10-07", "10"],
              ["2026-10-08", "12"],
            ].map(([day, close]) => ({
              ...response.bars[0],
              timeframe: "1d",
              interval_start_utc: `${day}T13:30:00Z`,
              interval_end_utc: `${day}T20:00:00Z`,
              available_at_utc: `${day}T20:15:00Z`,
              open: close,
              high: close,
              low: close,
              close,
              is_final: true,
            })),
          }));
    const storage = memoryStorage();
    render(<Workspace api={api} storage={storage} newId={sequence()} />);
    await screen.findByTestId("chart-chart-1");
    fireEvent.click(screen.getByRole("button", { name: /Indicators/ }));
    const dialog = screen.getByRole("dialog", { name: "Indicators" });
    fireEvent.change(within(dialog).getByRole("textbox"), {
      target: { value: "simple" },
    });
    fireEvent.click(
      within(dialog).getByRole("button", { name: /Moving Average Simple/ }),
    );
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Close indicators" }),
    );
    const legend = screen.getByRole("list", {
      name: "Indicators on this chart",
    });
    fireEvent.click(
      within(legend).getByRole("button", { name: "SMA settings" }),
    );
    const settings = screen.getByRole("dialog", { name: "SMA settings" });
    fireEvent.change(within(settings).getByLabelText("Timeframe"), {
      target: { value: "1d" },
    });
    await waitFor(() =>
      expect(api.barsCalls.some((call) => call.timeframe === "1d")).toBe(true),
    );
    expect(legend).toHaveTextContent("SMA 9 · 1D");
    // The value is drawn once the daily bars arrive (not left empty).
    fireEvent.change(within(settings).getByRole("spinbutton"), {
      target: { value: "2" },
    });
    await waitFor(() => expect(legend).toHaveTextContent("SMA 2 · 1D11"));
    expect(savedLayout(storage).charts[0].indicators[0]).toMatchObject({
      type: "sma",
      timeframe: "1d",
    });
  });

  it("loads the sessions before the shown history on request", async () => {
    const api = fakeApi({ history: true });
    render(<Workspace api={api} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    const chart = screen.getByRole("region", { name: /Chart 1/ });
    const button = within(chart).getByRole("button", { name: "◀ Older bars" });
    await waitFor(() => expect(button).toBeEnabled());
    const before = api.sessionsCalls.length;
    fireEvent.click(button);
    // The next batch ends the day before the earliest history session shown.
    await waitFor(() =>
      expect(api.sessionsCalls.slice(before)).toContainEqual(
        expect.objectContaining({ endDate: "2026-08-31" }),
      ),
    );
    // The fake API answers every session with the same bar: nothing is earlier, so
    // nothing is added twice and the chart says there is no more.
    expect(
      await within(chart).findByRole("button", { name: "No older bars" }),
    ).toBeDisabled();
  });

  it("loads older bars with the space bar only while the clicked chart has focus", async () => {
    const api = fakeApi({ history: true });
    render(<Workspace api={api} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    const chart = screen.getByRole("region", { name: /Chart 1/ });
    const button = within(chart).getByRole("button", { name: "◀ Older bars" });
    await waitFor(() => expect(button).toBeEnabled());
    const before = api.sessionsCalls.length;
    const olderAsked = () =>
      api.sessionsCalls
        .slice(before)
        .some((call) => call.endDate === "2026-08-31");

    // A field keeps its space bar: typing there never loads bars.
    const field = screen.getAllByLabelText("Session date")[0];
    fireEvent.pointerDown(field);
    field.focus();
    fireEvent.keyDown(field, { key: " ", code: "Space" });
    // Without a click the chart has no focus: nothing is asked either.
    fireEvent.keyDown(document.body, { key: " ", code: "Space" });
    await new Promise((resolve) => setTimeout(resolve, 50));
    expect(olderAsked()).toBe(false);

    fireEvent.pointerDown(screen.getByTestId("chart-chart-1"));
    expect(chart).toHaveFocus();
    fireEvent.keyDown(chart, { key: " ", code: "Space" });
    await waitFor(() => expect(olderAsked()).toBe(true));
  });

  it("styles an indicator like TradingView and computes it on 1m bars", async () => {
    const api = fakeApi({ history: true });
    const storage = memoryStorage();
    render(<Workspace api={api} storage={storage} newId={sequence()} />);
    await screen.findByTestId("chart-chart-1");
    fireEvent.click(screen.getByRole("button", { name: /Indicators/ }));
    const dialog = screen.getByRole("dialog", { name: "Indicators" });
    fireEvent.change(within(dialog).getByRole("textbox"), {
      target: { value: "exponential" },
    });
    fireEvent.click(
      within(dialog).getByRole("button", {
        name: /Moving Average Exponential/,
      }),
    );
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Close indicators" }),
    );
    const legend = screen.getByRole("list", {
      name: "Indicators on this chart",
    });
    fireEvent.click(
      within(legend).getByRole("button", { name: "EMA settings" }),
    );
    const settings = screen.getByRole("dialog", { name: "EMA settings" });
    // Inputs: source and a smaller timeframe.
    fireEvent.change(within(settings).getByLabelText("Source"), {
      target: { value: "hl2" },
    });
    fireEvent.change(within(settings).getByLabelText("Timeframe"), {
      target: { value: "1m" },
    });
    await waitFor(() =>
      expect(api.barsCalls.some((call) => call.timeframe === "1m")).toBe(true),
    );
    // Style: colour, width and line style of the line.
    fireEvent.click(within(settings).getByRole("tab", { name: "Style" }));
    fireEvent.change(within(settings).getByLabelText("EMA colour"), {
      target: { value: "#ff0000" },
    });
    fireEvent.change(within(settings).getByLabelText("EMA width"), {
      target: { value: "3" },
    });
    fireEvent.change(within(settings).getByLabelText("EMA line style"), {
      target: { value: "dashed" },
    });
    const [saved] = savedLayout(storage).charts[0].indicators;
    expect(saved).toMatchObject({
      type: "ema",
      source: "hl2",
      timeframe: "1m",
      style: {
        outputs: { value: { color: "#ff0000", width: 3, line: "dashed" } },
      },
    });
    expect(legend).toHaveTextContent("EMA 9 · 1M");
    fireEvent.click(
      within(settings).getByRole("button", { name: "Reset style" }),
    );
    expect(savedLayout(storage).charts[0].indicators[0].style).toBeUndefined();
    // Opacity and precision, then hide it on minute charts (this chart is 5m).
    fireEvent.change(within(settings).getByLabelText("EMA opacity"), {
      target: { value: "50" },
    });
    fireEvent.change(within(settings).getByLabelText("Precision"), {
      target: { value: "3" },
    });
    expect(savedLayout(storage).charts[0].indicators[0].style).toEqual({
      outputs: { value: { opacity: 50 } },
      precision: 3,
    });
    fireEvent.click(within(settings).getByRole("tab", { name: "Visibility" }));
    fireEvent.click(within(settings).getByLabelText("Minutes"));
    expect(savedLayout(storage).charts[0].indicators[0].visibility).toEqual({
      minutes: false,
    });
    expect(legend).toHaveTextContent("hidden on this timeframe");
    fireEvent.click(within(settings).getByLabelText("Minutes"));
    expect(
      savedLayout(storage).charts[0].indicators[0].visibility,
    ).toBeUndefined();
  });

  it("fetches larger intraday bars session by session for a 60m indicator", async () => {
    const api = fakeApi({ history: true });
    render(
      <Workspace api={api} storage={memoryStorage()} newId={sequence()} />,
    );
    await screen.findByTestId("chart-chart-1");
    fireEvent.click(screen.getByRole("button", { name: /Indicators/ }));
    const dialog = screen.getByRole("dialog", { name: "Indicators" });
    fireEvent.change(within(dialog).getByRole("textbox"), {
      target: { value: "simple" },
    });
    fireEvent.click(
      within(dialog).getByRole("button", { name: /Moving Average Simple/ }),
    );
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Close indicators" }),
    );
    const legend = screen.getByRole("list", {
      name: "Indicators on this chart",
    });
    fireEvent.click(
      within(legend).getByRole("button", { name: "SMA settings" }),
    );
    const settings = screen.getByRole("dialog", { name: "SMA settings" });
    const timeframe = within(settings).getByLabelText("Timeframe");
    // A 5m chart offers 1m below it, and 15m to 240m, daily and weekly above.
    expect(
      within(timeframe)
        .getAllByRole("option")
        .map((option) => option.getAttribute("value")),
    ).toEqual(["", "1m", "15m", "30m", "60m", "120m", "240m", "1d", "1w"]);
    fireEvent.change(timeframe, { target: { value: "60m" } });
    await waitFor(() =>
      expect(
        api.barsCalls.filter((call) => call.timeframe === "60m").length,
      ).toBeGreaterThan(1),
    );
    // One request per session: none spans more than a day.
    for (const call of api.barsCalls.filter((c) => c.timeframe === "60m")) {
      expect(
        Date.parse(call.endUtc) - Date.parse(call.startUtc),
      ).toBeLessThanOrEqual(86_400_000);
    }
    expect(legend).toHaveTextContent("SMA 9 · 60M");
  });

  it("previews unsaved Python code on the active chart and shows the failing line", async () => {
    const preview = vi
      .fn<CustomIndicatorApi["preview"]>()
      .mockResolvedValueOnce({
        kind: "custom_indicator_preview",
        schema_version: "0.1",
        name: "Close vs SMA (%)",
        inputs: [{ key: "length", default: 20 }],
        pane: "separate",
        times: [1, 2, 3],
        outputs: { value: [null, 1.5, -0.25] },
      })
      .mockRejectedValueOnce(
        new Error("ZeroDivisionError: division by zero (line 16)"),
      );
    const customApi: CustomIndicatorApi = {
      list: () => Promise.resolve([]),
      save: vi.fn(),
      preview,
      compute: vi.fn(),
    };
    render(
      <Workspace
        api={fakeApi()}
        storage={memoryStorage()}
        customApi={customApi}
      />,
    );
    await screen.findByTestId("chart-chart-1");
    fireEvent.click(screen.getByRole("button", { name: /Indicators/ }));
    fireEvent.click(screen.getByRole("button", { name: "Python" }));
    fireEvent.click(
      screen.getByRole("button", { name: /New Python indicator/ }),
    );
    const editor = screen.getByRole("dialog", { name: "Python indicator" });
    fireEvent.click(
      within(editor).getByRole("button", { name: "Preview on this chart" }),
    );
    expect(
      await within(editor).findByText(/nothing saved/),
    ).toBeInTheDocument();
    expect(preview.mock.calls[0][2].length).toBeGreaterThan(0);
    expect(within(editor).getByText("—, 1.5, -0.25")).toBeInTheDocument();
    expect(customApi.save).not.toHaveBeenCalled();

    fireEvent.click(
      within(editor).getByRole("button", { name: "Preview on this chart" }),
    );
    const alert = await within(editor).findByRole("alert");
    expect(alert).toHaveTextContent("Line 16:");
    expect(alert).toHaveTextContent("average = ctx.indicator");
  });

  it("moves a chart's Python indicator to its newer version from the legend", async () => {
    const v1 = fixture<CustomIndicator>("custom-indicator.json");
    const v2: CustomIndicator = {
      ...v1,
      version: 2,
      versions: [1, 2],
      type: `py:${v1.indicator_id}@2`,
      inputs: [
        ...v1.inputs,
        { key: "low", default: 30 },
      ] as CustomIndicator["inputs"],
    };
    const customApi: CustomIndicatorApi = {
      list: () => Promise.resolve([v1, v2]),
      save: vi.fn(),
      preview: vi.fn(),
      compute: () => Promise.reject(new Error("not needed")),
    };
    const storage = memoryStorage();
    storage.setItem(
      WORKSPACE_STORAGE_KEY,
      JSON.stringify({
        ...DEFAULT_WORKSPACE,
        charts: DEFAULT_WORKSPACE.charts.map((chart, index) =>
          index === 0
            ? {
                ...chart,
                indicators: [
                  {
                    key: "py1",
                    type: v1.type,
                    params: { length: 9, high: 70 },
                  },
                ],
              }
            : chart,
        ),
      }),
    );
    render(
      <Workspace api={fakeApi()} storage={storage} customApi={customApi} />,
    );
    const upgrade = await screen.findByRole("button", {
      name: /Use RSI band v2/,
    });
    fireEvent.click(upgrade);
    expect(savedLayout(storage).charts[0].indicators[0]).toMatchObject({
      type: v2.type,
      params: { length: 9, high: 70, low: 30 },
    });
  });

  it("adds a formula indicator, refuses bad formulas and edits it from the legend", async () => {
    const storage = memoryStorage();
    render(<Workspace api={fakeApi()} storage={storage} newId={sequence()} />);
    await screen.findByTestId("chart-chart-1");
    fireEvent.click(screen.getByRole("button", { name: /Indicators/ }));
    const dialog = screen.getByRole("dialog", { name: "Indicators" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Formula" }));
    fireEvent.click(
      within(dialog).getByRole("button", { name: /New formula indicator/ }),
    );
    const editor = screen.getByRole("dialog", { name: "Formula indicator" });
    const formula = within(editor).getByLabelText("Formula");
    fireEvent.change(formula, { target: { value: "sma(close, " } });
    expect(within(editor).getByRole("alert")).toHaveTextContent("character");
    expect(
      within(editor).getByRole("button", { name: "Add to chart" }),
    ).toBeDisabled();
    fireEvent.change(formula, { target: { value: "close - sma(close, 3)" } });
    fireEvent.change(within(editor).getByLabelText("Name"), {
      target: { value: "Gap" },
    });
    fireEvent.click(
      within(editor).getByRole("button", { name: "Add to chart" }),
    );

    const legend = await screen.findByRole("list", {
      name: "Indicators on this chart",
    });
    expect(legend).toHaveTextContent("Gap");
    expect(savedLayout(storage).charts[0].indicators).toEqual([
      {
        key: expect.any(String),
        type: "formula",
        params: {},
        label: "Gap",
        formula: "close - sma(close, 3)",
        pane: "separate",
      },
    ]);
    fireEvent.click(
      within(legend).getByRole("button", { name: "Gap settings" }),
    );
    const settings = screen.getByRole("dialog", { name: "Gap settings" });
    fireEvent.change(within(settings).getByLabelText("Name"), {
      target: { value: "Gap 5" },
    });
    fireEvent.change(within(settings).getByLabelText("Formula"), {
      target: { value: "close - sma(close, 5)" },
    });
    fireEvent.click(within(settings).getByRole("button", { name: "Apply" }));
    expect(legend).toHaveTextContent("Gap 5");
    expect(savedLayout(storage).charts[0].indicators[0].formula).toBe(
      "close - sma(close, 5)",
    );
  });

  it("adds a formula with settings and several lines, and changes a setting", async () => {
    const storage = memoryStorage();
    render(<Workspace api={fakeApi()} storage={storage} newId={sequence()} />);
    await screen.findByTestId("chart-chart-1");
    fireEvent.click(screen.getByRole("button", { name: /Indicators/ }));
    const dialog = screen.getByRole("dialog", { name: "Indicators" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Formula" }));
    fireEvent.click(
      within(dialog).getByRole("button", { name: /New formula indicator/ }),
    );
    const editor = screen.getByRole("dialog", { name: "Formula indicator" });
    fireEvent.change(within(editor).getByLabelText("Formula"), {
      target: {
        value: `fast = input(3, "Fast length")
plot(sma(close, fast), "Fast", linewidth = 2)
plot(foo)`,
      },
    });
    expect(within(editor).getByRole("alert")).toHaveTextContent(
      'unknown name "foo"',
    );
    expect(within(editor).getByRole("alert")).toHaveTextContent("line 3");
    fireEvent.change(within(editor).getByLabelText("Formula"), {
      target: {
        value: `fast = input(3, "Fast length")
plot(sma(close, fast), "Fast", linewidth = 2)
plot(sma(close, 5), "Slow")
hline(100)`,
      },
    });
    fireEvent.change(within(editor).getByLabelText("Name"), {
      target: { value: "Two" },
    });
    fireEvent.click(
      within(editor).getByRole("button", { name: "Add to chart" }),
    );

    const legend = await screen.findByRole("list", {
      name: "Indicators on this chart",
    });
    expect(legend).toHaveTextContent("Two");
    expect(savedLayout(storage).charts[0].indicators[0]).toMatchObject({
      type: "formula",
      params: { fast: 3 },
      style: { outputs: { plot0: { width: 2 } } },
    });
    fireEvent.click(
      within(legend).getByRole("button", { name: "Two settings" }),
    );
    const settings = screen.getByRole("dialog", { name: "Two settings" });
    fireEvent.change(within(settings).getByLabelText("Fast length"), {
      target: { value: "4" },
    });
    expect(savedLayout(storage).charts[0].indicators[0].params).toEqual({
      fast: 4,
    });
  });

  it("adds a Pine Script indicator, points at errors and edits it from the legend", async () => {
    const storage = memoryStorage();
    render(<Workspace api={fakeApi()} storage={storage} newId={sequence()} />);
    await screen.findByTestId("chart-chart-1");
    fireEvent.click(screen.getByRole("button", { name: /Indicators/ }));
    const dialog = screen.getByRole("dialog", { name: "Indicators" });
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Pine Script" }),
    );
    fireEvent.click(
      within(dialog).getByRole("button", { name: /New Pine Script indicator/ }),
    );
    const editor = screen.getByRole("dialog", {
      name: "Pine Script indicator",
    });
    const code = within(editor).getByLabelText("Pine Script code");
    const example = (code as HTMLTextAreaElement).value;
    expect(
      within(editor).getByText(/EMA Cross — on the price chart/),
    ).toBeInTheDocument();
    fireEvent.change(code, {
      target: { value: 'indicator("X")\nplot(nope)' },
    });
    expect(within(editor).getByRole("alert")).toHaveTextContent("Line 2");
    expect(
      within(editor).getByRole("button", { name: "Add to chart" }),
    ).toBeDisabled();
    // plotshape has no formula yet, so this script stays Pine (ADR 0058).
    const script = `${example}plotshape(fast > slow)\n`;
    fireEvent.change(code, { target: { value: script } });
    fireEvent.click(
      within(editor).getByRole("button", { name: "Add to chart" }),
    );

    const legend = await screen.findByRole("list", {
      name: "Indicators on this chart",
    });
    expect(legend).toHaveTextContent("EMA Cross 9, 21, close");
    expect(savedLayout(storage).charts[0].indicators).toEqual([
      {
        key: expect.any(String),
        type: "pine",
        params: { fast_length: 9, slow_length: 21, source: 0 },
        pine: script,
        style: { outputs: { plot1: { width: 2 } } },
      },
    ]);
    fireEvent.click(
      within(legend).getByRole("button", { name: "EMA Cross settings" }),
    );
    const settings = screen.getByRole("dialog", {
      name: "EMA Cross settings",
    });
    expect(settings).toHaveTextContent(
      "Not converted to a formula: plotshape() is not converted yet (line 10)",
    );
    fireEvent.change(within(settings).getByLabelText("Source"), {
      target: { value: "1" },
    });
    expect(legend).toHaveTextContent("EMA Cross 9, 21, open");
    fireEvent.change(within(settings).getByLabelText("Pine Script code"), {
      target: { value: script.replace("input.int(9", "input.int(5") },
    });
    fireEvent.click(within(settings).getByRole("button", { name: "Apply" }));
    const saved = savedLayout(storage).charts[0].indicators[0];
    expect(saved.pine).toContain("input.int(5");
    // Values the user set survive an edit of the code.
    expect(saved.params).toEqual({
      fast_length: 9,
      slow_length: 21,
      source: 1,
    });
  });

  it("runs a Pine indicator that converts as a formula, and goes back and forth", async () => {
    const storage = memoryStorage();
    render(<Workspace api={fakeApi()} storage={storage} newId={sequence()} />);
    await screen.findByTestId("chart-chart-1");
    fireEvent.click(screen.getByRole("button", { name: /Indicators/ }));
    const dialog = screen.getByRole("dialog", { name: "Indicators" });
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Pine Script" }),
    );
    fireEvent.click(
      within(dialog).getByRole("button", { name: /New Pine Script indicator/ }),
    );
    const editor = screen.getByRole("dialog", {
      name: "Pine Script indicator",
    });
    const example = (
      within(editor).getByLabelText("Pine Script code") as HTMLTextAreaElement
    ).value;
    fireEvent.click(
      within(editor).getByRole("button", { name: "Add to chart" }),
    );

    const legend = await screen.findByRole("list", {
      name: "Indicators on this chart",
    });
    expect(legend).toHaveTextContent("EMA Cross");
    const saved = savedLayout(storage).charts[0].indicators[0];
    expect(saved).toMatchObject({
      type: "formula",
      label: "EMA Cross",
      pane: "price",
      params: { fastlength: 9, slowlength: 21, src: 3 },
      style: { outputs: { plot1: { width: 2 } } },
      converted: { pine: example, converter: "pine-formula/1" },
    });
    expect(saved.converted.bars).toBeGreaterThanOrEqual(600);

    fireEvent.click(
      within(legend).getByRole("button", { name: "EMA Cross settings" }),
    );
    let settings = screen.getByRole("dialog", { name: "EMA Cross settings" });
    expect(settings).toHaveTextContent("Converted from Pine Script");
    fireEvent.click(
      within(settings).getByRole("button", { name: "Back to the Pine Script" }),
    );
    expect(savedLayout(storage).charts[0].indicators[0]).toMatchObject({
      type: "pine",
      pine: example,
      params: { fast_length: 9, slow_length: 21, source: 0 },
    });
    settings = screen.getByRole("dialog", { name: "EMA Cross settings" });
    fireEvent.click(
      within(settings).getByRole("button", { name: "Convert to a formula" }),
    );
    expect(savedLayout(storage).charts[0].indicators[0]).toMatchObject({
      type: "formula",
      converted: { pine: example },
    });
  });

  it("runs a Pine strategy as a backtest under the chart", async () => {
    const storage = memoryStorage();
    render(<Workspace api={fakeApi()} storage={storage} newId={sequence()} />);
    await screen.findByTestId("chart-chart-1");
    fireEvent.click(screen.getByRole("button", { name: /Indicators/ }));
    const dialog = screen.getByRole("dialog", { name: "Indicators" });
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Pine Script" }),
    );
    fireEvent.click(
      within(dialog).getByRole("button", { name: /New Pine Script indicator/ }),
    );
    const editor = screen.getByRole("dialog", {
      name: "Pine Script indicator",
    });
    fireEvent.click(
      within(editor).getByRole("button", { name: "Strategy example" }),
    );
    expect(
      within(editor).getByText(/its backtest shows under the chart/),
    ).toBeInTheDocument();
    fireEvent.click(
      within(editor).getByRole("button", { name: "Add to chart" }),
    );
    const report = await screen.findByRole("region", {
      name: "Strategy backtest · EMA Cross Strategy",
    });
    expect(report).toHaveTextContent("not orders, and not saved to any ledger");
    expect(report).toHaveTextContent("Net profit");
    expect(savedLayout(storage).charts[0].indicators[0]).toMatchObject({
      type: "pine",
      pine: expect.stringContaining("strategy.entry"),
    });
  });

  it("writes a Python indicator, adds it and draws the API's values", async () => {
    const saved = fixture<CustomIndicator>("custom-indicator.json");
    const computed: { version: number; bars: number; params: object }[] = [];
    const customApi: CustomIndicatorApi = {
      list: () => Promise.resolve([]),
      save: vi.fn(() => Promise.resolve(saved)),
      preview: vi.fn(),
      compute: (_id, version, params, bars) => {
        computed.push({ version, bars: bars.length, params });
        return Promise.resolve({
          ...fixture<CustomIndicatorResult>("custom-indicator-result.json"),
          times: bars.map((bar) => bar.time),
          outputs: {
            rsi: bars.map(() => 55),
            over: bars.map(() => 0),
          },
        });
      },
    };
    render(
      <Workspace
        api={fakeApi()}
        storage={memoryStorage()}
        newId={sequence()}
        customApi={customApi}
      />,
    );
    await screen.findByTestId("chart-chart-1");
    fireEvent.click(screen.getByRole("button", { name: /Indicators/ }));
    const dialog = screen.getByRole("dialog", { name: "Indicators" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Python" }));
    fireEvent.click(
      within(dialog).getByRole("button", { name: /New Python indicator/ }),
    );
    const editor = screen.getByRole("dialog", { name: "Python indicator" });
    expect(
      (within(editor).getByLabelText("Indicator code") as HTMLTextAreaElement)
        .value,
    ).toContain("def update(ctx)");
    fireEvent.click(
      within(editor).getByRole("button", { name: "Save and add to chart" }),
    );
    await waitFor(() => expect(computed).toHaveLength(1));
    expect(computed[0]).toMatchObject({
      version: 1,
      params: { length: 14, high: 70 },
    });
    const legend = await screen.findByRole("list", {
      name: "Indicators on this chart",
    });
    expect(legend).toHaveTextContent("RSI band");
  });

  it("shows a failing Python indicator on the chart instead of drawing it", async () => {
    const saved = fixture<CustomIndicator>("custom-indicator.json");
    const customApi: CustomIndicatorApi = {
      list: () => Promise.resolve([saved]),
      save: vi.fn(),
      preview: vi.fn(),
      compute: () =>
        Promise.reject(
          new Error("IndexError: only bars up to the current one"),
        ),
    };
    const storage = memoryStorage();
    storage.setItem(
      WORKSPACE_STORAGE_KEY,
      JSON.stringify({
        ...DEFAULT_WORKSPACE,
        charts: DEFAULT_WORKSPACE.charts.map((chart, index) =>
          index === 0
            ? {
                ...chart,
                indicators: [
                  {
                    key: "py1",
                    type: saved.type,
                    params: { length: 14, high: 71 },
                  },
                ],
              }
            : chart,
        ),
      }),
    );
    render(
      <Workspace api={fakeApi()} storage={storage} customApi={customApi} />,
    );
    expect(
      await screen.findByText(
        /RSI band: IndexError: only bars up to the current one/,
      ),
    ).toBeInTheDocument();
  });

  it("adds an indicator to the active chart only, then hides and removes it", async () => {
    const storage = splitStorage();
    render(<Workspace api={fakeApi()} storage={storage} newId={sequence()} />);
    await screen.findByTestId("chart-chart-2");

    fireEvent.click(screen.getByRole("button", { name: /Indicators/ }));
    const dialog = screen.getByRole("dialog", { name: "Indicators" });
    expect(within(dialog).getByText("Adds to SYNTH · 5m")).toBeInTheDocument();
    fireEvent.change(within(dialog).getByRole("textbox"), {
      target: { value: "relative" },
    });
    fireEvent.click(
      within(dialog).getByRole("button", { name: /Relative Strength Index/ }),
    );
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Close indicators" }),
    );

    const first = screen.getByRole("region", { name: /Chart 1/ });
    const second = screen.getByRole("region", { name: /Chart 2/ });
    const legend = within(first).getByRole("list", {
      name: "Indicators on this chart",
    });
    expect(legend).toHaveTextContent("RSI 14");
    expect(
      within(second).queryByRole("list", { name: "Indicators on this chart" }),
    ).not.toBeInTheDocument();
    expect(savedLayout(storage).charts[0].indicators).toEqual([
      { key: "id-2", type: "rsi", params: { length: 14 } },
    ]);
    expect(savedLayout(storage).charts[1].indicators).toBeUndefined();

    fireEvent.click(
      within(legend).getByRole("button", { name: "RSI settings" }),
    );
    fireEvent.change(within(first).getByLabelText("Length"), {
      target: { value: "7" },
    });
    expect(legend).toHaveTextContent("RSI 7");

    fireEvent.click(within(legend).getByRole("button", { name: "Hide RSI" }));
    expect(savedLayout(storage).charts[0].indicators[0].hidden).toBe(true);
    fireEvent.click(within(legend).getByRole("button", { name: "Remove RSI" }));
    expect(
      within(first).queryByRole("list", { name: "Indicators on this chart" }),
    ).not.toBeInTheDocument();
  });

  it("filters the catalog by category", async () => {
    render(<Workspace api={fakeApi()} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    fireEvent.click(screen.getByRole("button", { name: /Indicators/ }));
    const dialog = screen.getByRole("dialog", { name: "Indicators" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Volume" }));
    expect(
      within(dialog).getByRole("button", { name: /On Balance Volume/ }),
    ).toBeInTheDocument();
    expect(
      within(dialog).queryByRole("button", { name: /Relative Strength Index/ }),
    ).not.toBeInTheDocument();
  });
});

describe("drawing tools", () => {
  it("toggles a tool, cancels it with Escape and keeps one tool at a time", async () => {
    render(<Workspace api={fakeApi()} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    const tools = screen.getByRole("toolbar", { name: "Chart tools" });
    const trend = within(tools).getByRole("button", { name: "Trend line" });
    const crosshair = within(tools).getByRole("button", { name: "Crosshair" });
    expect(crosshair).toHaveAttribute("aria-pressed", "true");

    fireEvent.click(trend);
    expect(trend).toHaveAttribute("aria-pressed", "true");
    expect(crosshair).toHaveAttribute("aria-pressed", "false");
    fireEvent.click(
      within(tools).getByRole("button", { name: "Fibonacci retracement" }),
    );
    expect(trend).toHaveAttribute("aria-pressed", "false");

    fireEvent.keyDown(window, { key: "Escape" });
    expect(crosshair).toHaveAttribute("aria-pressed", "true");
  });

  it("removes the active chart's drawings for its symbol and can undo it", async () => {
    const storage = memoryStorage();
    const trend = {
      id: "t1",
      kind: "trend",
      instrumentId: "us:synth:xnas:2026",
      points: [
        { time: 1, price: 50 },
        { time: 2, price: 51 },
      ],
    };
    const elsewhere = {
      id: "h1",
      kind: "hline",
      instrumentId: "us:aapl:xnas:2026",
      points: [{ time: 1, price: 200 }],
    };
    storage.setItem(
      WORKSPACE_STORAGE_KEY,
      JSON.stringify({
        ...DEFAULT_WORKSPACE,
        charts: [
          { ...DEFAULT_WORKSPACE.charts[0], drawings: [trend, elsewhere] },
          DEFAULT_WORKSPACE.charts[1],
        ],
      }),
    );
    render(<Workspace api={fakeApi()} storage={storage} />);
    await screen.findByTestId("chart-chart-1");
    const remove = screen.getByRole("button", { name: "Remove drawings" });
    expect(remove).toBeEnabled();

    fireEvent.click(remove);
    expect(savedLayout(storage).charts[0].drawings).toEqual([elsewhere]);
    expect(remove).toBeDisabled();

    fireEvent.click(screen.getByRole("button", { name: "Undo" }));
    expect(savedLayout(storage).charts[0].drawings).toEqual([trend, elsewhere]);
  });
});

describe("replay", () => {
  it("starts at a picked bar, hides the watchlist and exits cleanly", async () => {
    const api = fakeApi();
    render(<Workspace api={api} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    expect(await screen.findByText("202.50")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Replay/ }));
    const bar = screen.getByRole("toolbar", { name: "Replay controls" });
    expect(
      within(bar).getByText(/Click a bar on the active chart/),
    ).toBeInTheDocument();
    expect(screen.queryByText("202.50")).not.toBeInTheDocument();
    expect(screen.getByText(/Watchlist prices are hidden/)).toBeInTheDocument();

    // While choosing, a candle click picks the start; it does not open trade entry.
    fireEvent.click(
      screen.getByRole("button", { name: "click first candle of chart-1" }),
    );
    expect(screen.queryByRole("form", { name: "Trade entry" })).toBeNull();
    expect(within(bar).getByText(/ET$/)).toBeInTheDocument();
    expect(within(bar).getByRole("button", { name: "Play" })).toBeEnabled();
    // The chart asks the API for the session as of the replay time.
    await waitFor(() =>
      expect(api.barsCalls.some((call) => call.asOfUtc !== undefined)).toBe(
        true,
      ),
    );
    const asOfCall = api.barsCalls.find((call) => call.asOfUtc !== undefined);
    expect(asOfCall?.asOfUtc).toMatch(/^2026-10-09T\d{2}:\d{2}:00Z$/);
    // The only loaded bar has closed at its own end time, so it stays visible.
    expect(screen.getByTestId("chart-chart-1")).toHaveTextContent("1 candles");
    // Already at the last loaded bar: nothing further to step to.
    expect(
      within(bar).getByRole("button", { name: "Step forward" }),
    ).toBeDisabled();

    fireEvent.click(within(bar).getByRole("button", { name: "2x" }));
    expect(within(bar).getByRole("button", { name: "2x" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );

    fireEvent.click(within(bar).getByRole("button", { name: "Exit replay" }));
    expect(
      screen.queryByRole("toolbar", { name: "Replay controls" }),
    ).not.toBeInTheDocument();
    expect(await screen.findByText("202.50")).toBeInTheDocument();
  });

  it("leaves replay when the active chart moves to another day", async () => {
    render(<Workspace api={fakeApi()} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    fireEvent.click(screen.getByRole("button", { name: /Replay/ }));
    fireEvent.click(
      screen.getByRole("button", { name: "click first candle of chart-1" }),
    );
    fireEvent.click(screen.getByRole("button", { name: "Next day" }));
    expect(
      screen.queryByRole("toolbar", { name: "Replay controls" }),
    ).not.toBeInTheDocument();
  });
});

describe("indicator warm-up", () => {
  it("loads earlier sessions only when the chart has indicators", async () => {
    const plain = fakeApi({ history: true });
    const { unmount } = render(
      <Workspace api={plain} storage={memoryStorage()} />,
    );
    await screen.findByTestId("chart-chart-1");
    // The chart day plus six earlier sessions of history.
    await waitFor(() => expect(plain.barsCalls.length).toBe(7));
    const plainCalls = plain.barsCalls.length;
    unmount();

    const storage = memoryStorage();
    storage.setItem(
      WORKSPACE_STORAGE_KEY,
      JSON.stringify({
        ...DEFAULT_WORKSPACE,
        charts: [
          {
            ...DEFAULT_WORKSPACE.charts[0],
            indicators: [{ key: "r", type: "rsi", params: { length: 14 } }],
          },
          DEFAULT_WORKSPACE.charts[1],
        ],
      }),
    );
    const withRsi = fakeApi({ history: true });
    render(<Workspace api={withRsi} storage={storage} />);
    await screen.findByTestId("chart-chart-1");
    // Each fake session has one bar, so warm-up looks back through ten sessions.
    await waitFor(() => expect(withRsi.barsCalls.length).toBe(plainCalls + 10));
    // Warm-up starts once, before the earliest history session.
    expect(withRsi.sessionsCalls).toEqual([
      { endDate: "2026-10-08", count: 6 },
      { endDate: "2026-08-31", count: 10 },
    ]);
  });
});

describe("history and timeframes", () => {
  it("loads earlier sessions to reach about 1,200 candles", async () => {
    const api = fakeApi({ history: true });
    render(<Workspace api={api} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    // 5m extended has 192 bars a day: the chart day plus six earlier sessions.
    await waitFor(() =>
      expect(api.sessionsCalls).toContainEqual({
        endDate: "2026-10-08",
        count: 6,
      }),
    );
    await waitFor(() => expect(api.barsCalls.length).toBe(7));
    expect(new Set(api.barsCalls.map((call) => call.timeframe))).toEqual(
      new Set(["5m"]),
    );
    await waitFor(() =>
      expect(screen.getByTestId("chart-chart-1")).toHaveTextContent(
        "7 candles",
      ),
    );
  });

  it("shows favorite timeframes and lets the user star a preset", async () => {
    const storage = memoryStorage();
    render(<Workspace api={fakeApi()} storage={storage} />);
    await screen.findByTestId("chart-chart-1");
    const group = screen.getByRole("group", { name: "Timeframe" });
    expect(
      within(group)
        .getAllByRole("button")
        .map((item) => item.textContent),
    ).toEqual(["1m", "5m", "15m", "30m", "1h"]);

    fireEvent.click(screen.getByRole("button", { name: "More timeframes" }));
    fireEvent.click(
      screen.getByRole("button", { name: "Add 3m to favorites" }),
    );
    expect(
      JSON.parse(storage.getItem("siw.timeframeFavorites") ?? "[]"),
    ).toEqual(["1m", "3m", "5m", "15m", "30m", "60m"]);
    expect(
      within(group).getByRole("button", { name: "3m" }),
    ).toBeInTheDocument();

    fireEvent.click(
      screen.getByRole("button", { name: "Remove 1h from favorites" }),
    );
    expect(
      within(group).queryByRole("button", { name: "1h" }),
    ).not.toBeInTheDocument();
  });

  it("applies a custom timeframe in hours", async () => {
    const api = fakeApi();
    const storage = memoryStorage();
    render(<Workspace api={api} storage={storage} />);
    await screen.findByTestId("chart-chart-1");

    fireEvent.click(screen.getByRole("button", { name: "More timeframes" }));
    const menu = screen.getByRole("dialog", { name: "Timeframes" });
    fireEvent.change(within(menu).getByLabelText("Custom"), {
      target: { value: "2" },
    });
    fireEvent.change(within(menu).getByLabelText("Unit"), {
      target: { value: "hours" },
    });
    fireEvent.click(within(menu).getByRole("button", { name: "Apply" }));

    await screen.findByRole("region", { name: /Chart 1: .* 120m/ });
    expect(savedLayout(storage).charts[0].timeframe).toBe("120m");
    expect(api.barsCalls.at(-1)?.timeframe).toBe("120m");
    // Not a favorite, but shown while it is the chart's timeframe.
    const group = screen.getByRole("group", { name: "Timeframe" });
    expect(within(group).getByRole("button", { name: "2h" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  });

  it("rejects a custom timeframe longer than 16 hours", async () => {
    render(<Workspace api={fakeApi()} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    fireEvent.click(screen.getByRole("button", { name: "More timeframes" }));
    const menu = screen.getByRole("dialog", { name: "Timeframes" });
    fireEvent.change(within(menu).getByLabelText("Custom"), {
      target: { value: "17" },
    });
    fireEvent.change(within(menu).getByLabelText("Unit"), {
      target: { value: "hours" },
    });
    fireEvent.click(within(menu).getByRole("button", { name: "Apply" }));
    expect(within(menu).getByRole("alert")).toHaveTextContent("16 hours");
  });
});

describe("daily and weekly charts", () => {
  it("loads a daily chart in one request and turns the hours toggle off", async () => {
    const api = fakeApi({ history: true });
    const storage = memoryStorage();
    storage.setItem(
      WORKSPACE_STORAGE_KEY,
      JSON.stringify({
        ...DEFAULT_WORKSPACE,
        charts: [
          {
            ...DEFAULT_WORKSPACE.charts[0],
            timeframe: "1d",
            indicators: [{ key: "r", type: "rsi", params: { length: 14 } }],
          },
          DEFAULT_WORKSPACE.charts[1],
        ],
      }),
    );
    render(<Workspace api={api} storage={storage} />);
    await screen.findByRole("region", { name: /Chart 1: .* 1d/ });
    await waitFor(() => expect(api.barsCalls.length).toBe(1));
    expect(api.barsCalls[0]).toMatchObject({
      timeframe: "1d",
      startUtc: "2022-01-04T00:00:00Z",
      endUtc: "2026-10-10T00:00:00Z",
    });
    // No session-by-session history and no separate warm-up.
    expect(api.sessionsCalls).toEqual([]);

    const hours = screen.getByRole("group", { name: "Hours" });
    for (const button of within(hours).getAllByRole("button")) {
      expect(button).toBeDisabled();
    }
  });

  it("offers 1D and 1W in the timeframe menu", async () => {
    const api = fakeApi();
    render(<Workspace api={api} storage={memoryStorage()} />);
    await screen.findByTestId("chart-chart-1");
    fireEvent.click(screen.getByRole("button", { name: "More timeframes" }));
    const menu = screen.getByRole("dialog", { name: "Timeframes" });
    fireEvent.click(within(menu).getByRole("button", { name: "1W" }));
    await screen.findByRole("region", { name: /Chart 1: .* 1w/ });
    expect(api.barsCalls.at(-1)?.timeframe).toBe("1w");
  });
  it("shows a backtest run's fills on the charts only on request", async () => {
    const run = {
      ...fixture<BacktestRun>("backtest-run.json"),
      config: {
        ...fixture<BacktestRun>("backtest-run.json").config,
        instrument_ids: ["us:synth:xnas:2026"],
      },
    } as BacktestRun;
    const results = fixture<BacktestResults>("backtest-results.json");
    const backtestApi: BacktestApi = {
      strategies: () => Promise.resolve([]),
      strategy: () => Promise.reject(new Error("unused")),
      saveStrategy: () => Promise.reject(new Error("unused")),
      runs: () => Promise.resolve([run]),
      run: () => Promise.resolve(run),
      submit: () => Promise.reject(new Error("unused")),
      results: () =>
        Promise.resolve({
          ...results,
          fills: results.fills.map((fill) => ({
            ...fill,
            instrument_id: "us:synth:xnas:2026",
            // Inside the single bar the fake serves, so the marker is drawn.
            filled_at_utc: "2026-10-09T13:30:00Z",
          })),
        }),
      cancel: () => Promise.reject(new Error("unused")),
    };
    const api = fakeApi();
    const { unmount } = render(
      <Workspace api={api} storage={memoryStorage()} />,
    );
    // Without a backtest client the strategy lab is not offered.
    expect(
      within(screen.getByRole("navigation", { name: "Panels" })).queryByRole(
        "button",
        { name: "Strategy lab" },
      ),
    ).toBeNull();
    unmount();

    render(
      <Workspace
        api={api}
        storage={memoryStorage()}
        backtestApi={backtestApi}
      />,
    );
    await screen.findByTestId("chart-chart-1");
    openPanel("Backtest");
    const dialog = await screen.findByRole("dialog", { name: "Backtest" });
    fireEvent.click(
      await within(dialog).findByRole("button", { name: "View" }),
    );
    fireEvent.click(
      await within(dialog).findByRole("button", {
        name: "Show fills on charts",
      }),
    );
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Close backtest" }),
    );

    expect(await screen.findByText(/BT buy/, onChart)).toBeInTheDocument();
    const chip = screen.getByRole("status", { name: /^Simulated fills only/ });
    expect(chip).toHaveTextContent("Backtest fills: 1 (simulated)");
    fireEvent.click(
      within(chip).getByRole("button", { name: "Hide fills from charts" }),
    );
    await waitFor(() =>
      expect(screen.queryByText(/BT buy/, onChart)).toBeNull(),
    );
  });
  it("asks the review Agent about a clicked candle up to its end", async () => {
    const reviewChart = vi.fn<AgentApi["reviewChart"]>(() =>
      Promise.resolve(
        JSON.parse(
          readFileSync(resolve(fixtures, "agent-analysis.json"), "utf8"),
        ),
      ),
    );
    const agentApi = {
      reviewChart,
      reviewTrades: vi.fn(),
      reviewBacktest: vi.fn(),
      reviewFilings: vi.fn(),
      reviewDarkPool: vi.fn(),
      analyses: () => Promise.resolve([]),
      payload: vi.fn(),
      askClaude: vi.fn(),
    } as unknown as AgentApi;
    render(
      <Workspace
        api={fakeApi()}
        storage={memoryStorage()}
        agentApi={agentApi}
      />,
    );
    fireEvent.click(
      await screen.findByRole("button", {
        name: "click first candle of chart-1",
      }),
    );
    const form = screen.getByRole("form", { name: "Trade entry" });
    fireEvent.click(
      within(form).getByRole("button", { name: "Ask the Agent" }),
    );
    await waitFor(() => expect(reviewChart).toHaveBeenCalledTimes(1));
    expect(reviewChart.mock.calls[0][0]).toMatchObject({
      instrumentId: "us:synth:xnas:2026",
      timeframe: "5m",
      cutoffUtc: "2026-10-09T13:35:00Z", // the 5m candle's end, nothing later
    });
    expect(screen.queryByRole("form", { name: "Trade entry" })).toBeNull();
    expect(
      await screen.findByRole("region", { name: "Chart AI notes" }),
    ).toBeInTheDocument();
  });
});
