import type {
  BrokerAccountSnapshot,
  BrokerConditionList,
  BrokerConditionResult,
  BrokerLedgerResponse,
  BrokerMarketCalendar,
  BrokerSellableQuantity,
  BrokerSyncResult,
  ExchangeRate,
  ImportBatch,
  ImportedLedgerResponse,
  ImportPreviewResponse,
  ManualExecution,
  ManualLedgerResponse,
  MarketBarsResponse,
  MarketQuote,
  RealtimeEvent,
  ResearchTable,
  MarketInstrumentsResponse,
  ScenarioDefinition,
  ScenarioLedgerResponse,
  SessionListResponse,
  SessionWindow,
  StockInfo,
  FilingSplitsResponse,
  SurgeHoldSeries,
  StockRankingsResponse,
  SymbolSearchResponse,
  ReconciliationRecord,
  TradeReconciliationResponse,
} from "@siw/contracts/types";

import { zoneOf } from "./market-zone";
import type { RankingRequest } from "./rankings";
import { openRealtime, type RealtimeSocket } from "./realtime";

/** Whole minutes written "Nm" (see timeframes.ts); the API aggregates any of them. */
export type Timeframe = string;
export type InstrumentListing =
  MarketInstrumentsResponse["instruments"][number];
export type SymbolSearchResult = SymbolSearchResponse["results"][number];

/** A failed API call, carrying the API's error envelope when one was returned. */
export class MarketApiError extends Error {
  constructor(
    message: string,
    readonly code: string,
    readonly requestId: string | null = null,
  ) {
    super(message);
    this.name = "MarketApiError";
  }
}

/**
 * Regular-session snapshot for the watchlist: the first open and the latest close of
 * the session, from 60m bars. `null` when the day has no regular-session bars.
 */
export interface SessionQuote {
  instrumentId: string;
  sessionDate: string;
  open: string;
  last: string;
  lastFinal: boolean;
  /** From the same regular-session 60m bars (디자인-siw-2): no extra request. */
  high?: string;
  low?: string;
  /** Sum of the bars' volume, in the bars' unit. */
  volume?: string;
  /** Each 60m bar's close, oldest first, for a small trend line. */
  closes?: string[];
}

/** Filters of the read-only reconciliation; days are each exchange's own dates. */
export interface ReconciliationQuery {
  instrumentId?: string;
  fromDate?: string;
  toDate?: string;
  status?: ReconciliationRecord["status"];
  limit?: number;
}

export interface MarketApi {
  instruments(): Promise<InstrumentListing[]>;
  /** A broker research table (rankings, indicators, sectors, Korean trading trends). */
  research(
    dataset: string,
    key: string | null,
    params: Record<string, string>,
  ): Promise<ResearchTable>;
  /** A Toss stock ranking, each row with the listing to open on a chart (ADR 0049). */
  rankings(request: RankingRequest): Promise<StockRankingsResponse>;
  /** The app's relay of the broker's realtime stream (Toss, or Meritz US quotes). */
  openRealtime(
    onEvent: (event: RealtimeEvent) => void,
    source?: LiveSource,
  ): RealtimeSocket;
  /** Live 1m bars from Alpaca's SIP stream for the charts' last candle (ADR 0063). */
  openLiveBars?(onEvent: (event: RealtimeEvent) => void): RealtimeSocket;
  /** Broker reference data and active buying warnings for one stock. */
  stockInfo(instrumentId: string): Promise<StockInfo>;
  /** The broker's USD/KRW reference rate. */
  exchangeRate(): Promise<ExchangeRate>;
  /** The broker's market hours around today, compared with the local calendar. */
  brokerCalendar(market: "US" | "KR"): Promise<BrokerMarketCalendar>;
  /** Live last price, order book, recent trades and price limits from the broker. */
  liveQuote(instrumentId: string, source?: LiveSource): Promise<MarketQuote>;
  /** US-listed stocks whose ticker or company name matches `query`, tickers first. */
  searchSymbols(query: string, limit?: number): Promise<SymbolSearchResponse>;
  /** Splits read from filings by the dilution analyzer (ADR 0046). */
  filingSplits(instrumentId: string): Promise<FilingSplitsResponse>;
  /** 시세 유지선·피보나치 of one US ticker's surge hold windows (ADR 0057). */
  surgeHoldSeries?(symbol: string): Promise<SurgeHoldSeries>;
  quote(
    instrumentId: string,
    sessionDate: string,
  ): Promise<SessionQuote | null>;
  /** The latest `count` trading sessions up to `endDate` (inclusive), oldest first. */
  sessions(
    endDate: string,
    count: number,
    calendarId?: string,
  ): Promise<SessionWindow[]>;
  session(sessionDate: string, calendarId?: string): Promise<SessionWindow>;
  bars(request: BarsRequest): Promise<MarketBarsResponse>;
  /** US day-market (overnight) bars from Alpaca BOATS, a stream of their own (ADR 0030). */
  overnightBars(request: OvernightBarsRequest): Promise<MarketBarsResponse>;
  manualLedger(): Promise<ManualLedgerResponse>;
  scenarioLedger(): Promise<ScenarioLedgerResponse>;
  recordManual(request: ManualExecutionRequest): Promise<ManualExecution>;
  recordScenario(request: ScenarioRequest): Promise<ScenarioDefinition>;
  importedLedger(): Promise<ImportedLedgerResponse>;
  /** A computed comparison of the broker ledger with manual and imported executions. */
  /** `limit`: only the newest records; the summary counts all of them. */
  reconciliation(
    query?: ReconciliationQuery,
  ): Promise<TradeReconciliationResponse>;
  /** Executions reported by the broker API (one per order), kept as their own ledger. */
  /** One instrument's executions, or with `limit` only the newest ones; positions
   * always cover the whole ledger (or instrument). */
  brokerLedger(options?: {
    instrumentId?: string;
    limit?: number;
  }): Promise<BrokerLedgerResponse>;
  /** Holdings, buying power, commission rates and open orders of every Toss account. */
  brokerAccount(): Promise<BrokerAccountSnapshot>;
  sellableQuantity(
    accountSeq: number,
    symbol: string,
  ): Promise<BrokerSellableQuantity>;
  /** Store the executions of closed, filled orders in the broker ledger. */
  syncBroker(): Promise<BrokerSyncResult>;
  /** Holdings, cash and today's open US orders of the Meritz key's account (ADR 0043). */
  meritzAccount(): Promise<BrokerAccountSnapshot>;
  /** Store the Meritz account's filled US orders since a date (default a year). */
  syncMeritz(since?: string): Promise<BrokerSyncResult>;
  /** Store the Kiwoom account's filled US orders since a date (YYYY-MM-DD; default a year). */
  syncKiwoom(since?: string): Promise<BrokerSyncResult>;
  /** The Kiwoom US conditions SIW is connected to, as saved now (ADR 0048). */
  kiwoomConditions(): Promise<BrokerConditionList>;
  /** One run of a connected condition, by name: Kiwoom's figures now, not stored. */
  runKiwoomCondition(name: string): Promise<BrokerConditionResult>;
  /** Kiwoom Korean stock trades (settlement lines, no fill times), at most a year. */
  syncKiwoomDomestic(since?: string): Promise<BrokerSyncResult>;
  /** Kiwoom US commission and tax per settlement line (positions add them). */
  syncKiwoomFees(since?: string): Promise<BrokerSyncResult>;
  previewImport(
    request: StatementImportRequest,
  ): Promise<ImportPreviewResponse>;
  commitImport(
    request: StatementImportRequest & {
      decisions: Record<string, "import" | "skip">;
    },
  ): Promise<ImportBatch>;
}

export type ImportMapping = ImportPreviewResponse["mapping"];

/** Which broker serves live quotes and the realtime relay; never mixed. */
/** Kiwoom gives a polled ten-level book only; its realtime relay stays Toss's, unshown. */
export type LiveSource = "toss" | "meritz" | "kiwoom";

/**
 * A broker statement read in the browser; the API never stores the file itself. A CSV
 * is sent as text; an .xlsx as base64, with the sheet and header row to read (ADR 0064).
 */
export interface StatementImportRequest {
  file_name: string;
  content: string;
  file_format?: "csv" | "xlsx";
  sheet?: string | null;
  header_row?: number;
  broker_label: string;
  timestamp_timezone: "America/New_York" | "UTC";
  delimiter: "," | ";" | "\t";
  mapping: ImportMapping | null;
}

/** What the user asserts about their own fill; the clicked candle is context only. */
export interface ManualExecutionRequest {
  execution_id: string;
  instrument_id: string;
  side: "buy" | "sell";
  quantity: string;
  price: string;
  fees: string;
  time_precision: "exact" | "minute" | "approximate" | "unknown";
  executed_date_et: string | null;
  executed_time_et: string | null;
  selected_interval_start_utc: string;
  selected_interval_end_utc: string;
  memo: string;
}

export interface ScenarioRequest {
  scenario_id: string;
  instrument_id: string;
  direction: "long" | "short";
  quantity: string;
  entry_price: string;
  exit_price: string;
  fee_assumption: string;
  slippage_assumption: string;
  entry_interval_start_utc: string;
  exit_date_et: string;
  exit_time_et: string;
}

export interface OvernightBarsRequest {
  instrumentId: string;
  timeframe: Timeframe;
  /** Trading days whose day-market sessions are wanted (at most 14). */
  fromDate: string;
  toDate: string;
  asOfUtc?: string;
}

export interface BarsRequest {
  instrumentId: string;
  timeframe: Timeframe;
  startUtc: string;
  endUtc: string;
  /** Point-in-time cutoff: only bars this account could have had by then. */
  asOfUtc?: string;
  /** Daily and weekly only, and never with `asOfUtc`. Unset means as traded. */
  adjustment?: "split_adjusted";
}

function hasKind<T extends { kind: string }>(
  value: unknown,
  kind: T["kind"],
): value is T {
  return (
    typeof value === "object" &&
    value !== null &&
    (value as { kind?: unknown }).kind === kind
  );
}

export interface ApiTarget {
  baseUrl: string;
  fetcher: typeof fetch;
  timeoutMs: number;
}

/**
 * One call to the local API. Non-2xx responses become a `MarketApiError` carrying the
 * error envelope; a 204 resolves to null.
 */
export async function callApi(
  { baseUrl, fetcher, timeoutMs }: ApiTarget,
  path: string,
  init: { method?: string; body?: unknown } = {},
): Promise<unknown> {
  const controller = new AbortController();
  let timedOut = false;
  const timeout = window.setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, timeoutMs);
  try {
    const response = await fetcher(`${baseUrl}${path}`, {
      signal: controller.signal,
      ...(init.method ? { method: init.method } : {}),
      ...(init.body === undefined
        ? {}
        : {
            method: init.method ?? "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(init.body),
          }),
    });
    if (response.status === 204) {
      return null;
    }
    const payload: unknown = await response.json().catch(() => null);
    if (!response.ok) {
      const error = (payload as { error?: Record<string, unknown> } | null)
        ?.error;
      throw new MarketApiError(
        typeof error?.message === "string"
          ? error.message
          : `HTTP ${response.status}`,
        typeof error?.code === "string" ? error.code : "http_error",
        typeof error?.request_id === "string" ? error.request_id : null,
      );
    }
    return payload;
  } catch (error) {
    if (error instanceof MarketApiError) {
      throw error;
    }
    if (timedOut) {
      throw new MarketApiError(
        "The local API did not answer in time. Try again.",
        "request_timeout",
      );
    }
    throw new MarketApiError(
      error instanceof Error ? error.message : "Network error",
      "network_error",
    );
  } finally {
    window.clearTimeout(timeout);
  }
}

/** `callApi`, then a check that the response is the expected contract kind. */
export async function callForKind<T extends { kind: string }>(
  target: ApiTarget,
  path: string,
  kind: T["kind"],
  init: { method?: string; body?: unknown } = {},
): Promise<T> {
  const payload = await callApi(target, path, init);
  if (!hasKind<T>(payload, kind)) {
    throw new MarketApiError(
      `Unexpected response for ${kind}`,
      "invalid_response",
    );
  }
  return payload;
}

/**
 * Thin client for the local API. The API validates every response against the
 * shared contract before sending it; the client only checks the document kind, so
 * the desktop needs no runtime schema compiler (Tauri's CSP forbids `eval`).
 */
export function createMarketApi(
  baseUrl: string,
  fetcher: typeof fetch = fetch,
  timeoutMs = 10_000,
): MarketApi {
  const target = { baseUrl, fetcher, timeoutMs };
  function get<T extends { kind: string }>(
    path: string,
    kind: T["kind"],
    body?: unknown,
  ): Promise<T> {
    return callForKind<T>(target, path, kind, { body });
  }

  const session = (sessionDate: string, calendarId = "XNAS") =>
    get<SessionWindow>(
      `/v1/market/sessions/${encodeURIComponent(sessionDate)}?calendar_id=${calendarId}`,
      "session_window",
    );
  const bars = ({
    instrumentId,
    timeframe,
    startUtc,
    endUtc,
    asOfUtc,
    adjustment,
  }: BarsRequest) => {
    const query = new URLSearchParams({
      instrument_id: instrumentId,
      timeframe,
      start_utc: startUtc,
      end_utc: endUtc,
      ...(asOfUtc ? { as_of_utc: asOfUtc } : {}),
      ...(adjustment ? { adjustment } : {}),
    });
    return get<MarketBarsResponse>(
      `/v1/market/bars?${query.toString()}`,
      "market_bars_response",
    );
  };

  const overnightBars = ({
    instrumentId,
    timeframe,
    fromDate,
    toDate,
    asOfUtc,
  }: OvernightBarsRequest) => {
    const query = new URLSearchParams({
      instrument_id: instrumentId,
      timeframe,
      from_date: fromDate,
      to_date: toDate,
      ...(asOfUtc ? { as_of_utc: asOfUtc } : {}),
    });
    return get<MarketBarsResponse>(
      `/v1/market/overnight-bars?${query.toString()}`,
      "market_bars_response",
    );
  };
  return {
    overnightBars,
    async quote(instrumentId, sessionDate) {
      const window = await session(
        sessionDate,
        zoneOf(instrumentId).calendarId,
      );
      if (
        !window.is_trading_day ||
        !window.regular_open_utc ||
        !window.regular_close_utc
      ) {
        return null;
      }
      const response = await bars({
        instrumentId,
        timeframe: "60m",
        startUtc: window.regular_open_utc,
        endUtc: window.regular_close_utc,
      });
      const first = response.bars.at(0);
      const last = response.bars.at(-1);
      if (!first || !last) return null;
      // Keep the API's decimal strings; numbers only pick which bar is highest or lowest.
      const high = response.bars.reduce((best, bar) =>
        Number(bar.high) > Number(best.high) ? bar : best,
      ).high;
      const low = response.bars.reduce((best, bar) =>
        Number(bar.low) < Number(best.low) ? bar : best,
      ).low;
      const volume = response.bars.reduce(
        (sum, bar) => sum + Number(bar.volume),
        0,
      );
      return {
        instrumentId,
        sessionDate,
        open: first.open,
        last: last.close,
        lastFinal: last.is_final,
        high,
        low,
        volume: String(volume),
        closes: response.bars.map((bar) => bar.close),
      };
    },
    async instruments() {
      const response = await get<MarketInstrumentsResponse>(
        "/v1/market/instruments",
        "market_instruments_response",
      );
      return response.instruments;
    },
    research(dataset, key, params) {
      const query = new URLSearchParams(params);
      if (key) query.set("key", key);
      return get<ResearchTable>(
        `/v1/research/${encodeURIComponent(dataset)}?${query.toString()}`,
        "research_table",
      );
    },
    rankings(request) {
      const query = new URLSearchParams({
        type: request.ranking,
        market: request.market,
      });
      if (request.duration) query.set("duration", request.duration);
      if (request.investor) query.set("investor", request.investor);
      if (request.excludeCaution) query.set("exclude_caution", "true");
      if (request.count) query.set("count", String(request.count));
      return get<StockRankingsResponse>(
        `/v1/rankings?${query.toString()}`,
        "stock_rankings_response",
      );
    },
    openRealtime(onEvent, source) {
      const query = source === "meritz" ? "?source=meritz" : "";
      return openRealtime(
        `${baseUrl.replace(/^http/, "ws")}/v1/realtime${query}`,
        onEvent,
      );
    },
    openLiveBars(onEvent) {
      return openRealtime(
        `${baseUrl.replace(/^http/, "ws")}/v1/realtime?source=alpaca`,
        onEvent,
      );
    },
    stockInfo(instrumentId) {
      const params = new URLSearchParams({ instrument_id: instrumentId });
      return get<StockInfo>(
        `/v1/market/stock-info?${params.toString()}`,
        "stock_info",
      );
    },
    exchangeRate() {
      return get<ExchangeRate>("/v1/market/exchange-rate", "exchange_rate");
    },
    brokerCalendar(market) {
      return get<BrokerMarketCalendar>(
        `/v1/market/broker-calendar?market=${market}`,
        "broker_market_calendar",
      );
    },
    liveQuote(instrumentId, source) {
      const params = new URLSearchParams({
        instrument_id: instrumentId,
        ...(source ? { source } : {}),
      });
      return get<MarketQuote>(
        `/v1/market/quote?${params.toString()}`,
        "market_quote",
      );
    },
    searchSymbols(query, limit = 20) {
      const params = new URLSearchParams({ q: query, limit: String(limit) });
      return get<SymbolSearchResponse>(
        `/v1/market/symbols?${params.toString()}`,
        "symbol_search_response",
      );
    },
    surgeHoldSeries(symbol) {
      const params = new URLSearchParams({ symbol });
      // Reads up to 130 sessions of the condition record and fresh split-adjusted daily
      // bars (never cached): a few seconds, more while the chart loads its own data.
      return callForKind<SurgeHoldSeries>(
        { ...target, timeoutMs: 60_000 },
        `/v1/screening/surge-hold/series?${params.toString()}`,
        "surge_hold_series",
      );
    },
    filingSplits(instrumentId) {
      const params = new URLSearchParams({ instrument_id: instrumentId });
      return get<FilingSplitsResponse>(
        `/v1/market/filing-splits?${params.toString()}`,
        "filing_splits_response",
      );
    },
    session,
    bars,
    async sessions(endDate, count, calendarId = "XNAS") {
      const query = new URLSearchParams({
        end_date: endDate,
        count: String(count),
        calendar_id: calendarId,
      });
      const response = await get<SessionListResponse>(
        `/v1/market/sessions?${query.toString()}`,
        "session_list_response",
      );
      return response.sessions;
    },
    manualLedger() {
      return get<ManualLedgerResponse>(
        "/v1/trades/manual",
        "manual_ledger_response",
      );
    },
    scenarioLedger() {
      return get<ScenarioLedgerResponse>(
        "/v1/scenarios",
        "scenario_ledger_response",
      );
    },
    recordManual(request) {
      return get<ManualExecution>(
        "/v1/trades/manual",
        "manual_execution",
        request,
      );
    },
    recordScenario(request) {
      return get<ScenarioDefinition>(
        "/v1/scenarios",
        "scenario_definition",
        request,
      );
    },
    brokerLedger(options = {}) {
      const query = new URLSearchParams({
        ...(options.instrumentId
          ? { instrument_id: options.instrumentId }
          : {}),
        ...(options.limit ? { limit: String(options.limit) } : {}),
      }).toString();
      return get<BrokerLedgerResponse>(
        `/v1/trades/broker${query ? `?${query}` : ""}`,
        "broker_ledger_response",
      );
    },
    brokerAccount() {
      return get<BrokerAccountSnapshot>(
        "/v1/brokers/toss/account",
        "broker_account_snapshot",
      );
    },
    sellableQuantity(accountSeq, symbol) {
      const params = new URLSearchParams({
        account_seq: String(accountSeq),
        symbol,
      });
      return get<BrokerSellableQuantity>(
        `/v1/brokers/toss/sellable?${params.toString()}`,
        "broker_sellable_quantity",
      );
    },
    syncBroker() {
      // Paging through a long order history can take a while.
      return callForKind<BrokerSyncResult>(
        { ...target, timeoutMs: 120_000 },
        "/v1/brokers/toss/sync",
        "broker_sync_result",
        { method: "POST" },
      );
    },
    meritzAccount() {
      return get<BrokerAccountSnapshot>(
        "/v1/brokers/meritz/account",
        "broker_account_snapshot",
      );
    },
    syncMeritz(since) {
      const query = since
        ? `?${new URLSearchParams({ since }).toString()}`
        : "";
      // One paged query of 30 orders a page.
      return callForKind<BrokerSyncResult>(
        { ...target, timeoutMs: 600_000 },
        `/v1/brokers/meritz/sync${query}`,
        "broker_sync_result",
        { method: "POST" },
      );
    },
    syncKiwoom(since) {
      const query = since
        ? `?${new URLSearchParams({ since }).toString()}`
        : "";
      // One request per order date with fills: a year can take a few minutes.
      return callForKind<BrokerSyncResult>(
        { ...target, timeoutMs: 600_000 },
        `/v1/brokers/kiwoom/sync${query}`,
        "broker_sync_result",
        { method: "POST" },
      );
    },
    kiwoomConditions() {
      // One WebSocket login per call; Kiwoom can take a few seconds.
      return callForKind<BrokerConditionList>(
        { ...target, timeoutMs: 60_000 },
        "/v1/screeners/kiwoom/us/conditions",
        "broker_condition_list",
      );
    },
    runKiwoomCondition(name) {
      return callForKind<BrokerConditionResult>(
        { ...target, timeoutMs: 120_000 },
        `/v1/screeners/kiwoom/us/conditions/run?${new URLSearchParams({ name }).toString()}`,
        "broker_condition_result",
        { method: "POST" },
      );
    },
    syncKiwoomFees(since) {
      const query = since
        ? `?${new URLSearchParams({ since }).toString()}`
        : "";
      return callForKind<BrokerSyncResult>(
        { ...target, timeoutMs: 1_800_000 },
        `/v1/brokers/kiwoom/sync-fees${query}`,
        "broker_sync_result",
        { method: "POST" },
      );
    },
    syncKiwoomDomestic(since) {
      const query = since
        ? `?${new URLSearchParams({ since }).toString()}`
        : "";
      return callForKind<BrokerSyncResult>(
        { ...target, timeoutMs: 600_000 },
        `/v1/brokers/kiwoom/sync-domestic${query}`,
        "broker_sync_result",
        { method: "POST" },
      );
    },
    importedLedger() {
      return get<ImportedLedgerResponse>(
        "/v1/trades/imported",
        "imported_ledger_response",
      );
    },
    reconciliation(options = {}) {
      const query = new URLSearchParams({
        ...(options.instrumentId
          ? { instrument_id: options.instrumentId }
          : {}),
        ...(options.fromDate ? { from_date: options.fromDate } : {}),
        ...(options.toDate ? { to_date: options.toDate } : {}),
        ...(options.status ? { status: options.status } : {}),
        ...(options.limit ? { limit: String(options.limit) } : {}),
      }).toString();
      return get<TradeReconciliationResponse>(
        `/v1/trades/reconciliation${query ? `?${query}` : ""}`,
        "trade_reconciliation_response",
      );
    },
    previewImport(request) {
      return get<ImportPreviewResponse>(
        "/v1/imports/trades/preview",
        "import_preview_response",
        request,
      );
    },
    commitImport(request) {
      return get<ImportBatch>(
        "/v1/imports/trades/commit",
        "import_batch",
        request,
      );
    },
  };
}
