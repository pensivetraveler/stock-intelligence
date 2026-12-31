/* Generated from contracts.schema.json. Do not edit. */

export type StockIntelligenceWorkstationContractsV01 =
  | InstrumentRef
  | PriceBar
  | CoverageManifest
  | MarketBarsResponse
  | SourceCapabilities
  | SourceRecord
  | BrokerConfirmedExecution
  | ManualExecution
  | BacktestFill
  | ScenarioDefinition
  | IndicatorDefinition
  | AgentEvidence
  | BacktestRunConfig
  | SessionWindow
  | MarketInstrumentsResponse
  | ManualLedgerResponse
  | ScenarioLedgerResponse
  | ImportedExecution
  | ImportPreviewResponse
  | ImportBatch
  | ImportedLedgerResponse
  | CredentialSummary
  | CredentialListResponse
  | SessionListResponse
  | SymbolSearchResponse
  | FilingSplitsResponse
  | MarketQuote
  | StockInfo
  | ExchangeRate
  | BrokerMarketCalendar
  | ResearchTable
  | StockRankingsResponse
  | BrokerOrderExecution
  | BrokerLedgerResponse
  | BrokerSyncResult
  | BrokerAccountSnapshot
  | BrokerSellableQuantity
  | RealtimeEvent
  | TickListResponse
  | BacktestStrategy
  | BacktestStrategyListResponse
  | BacktestStrategyPine
  | BacktestRun
  | BacktestRunListResponse
  | BacktestResults
  | AgentAnalysis
  | AgentAnalysisListResponse
  | CustomIndicator
  | CustomIndicatorListResponse
  | CustomIndicatorResult
  | TradeReconciliationResponse
  | CustomIndicatorPreview
  | BrokerFeeLine
  | PaperOrderIntent
  | PaperOrderSubmission
  | PaperExecution
  | PaperRunnerStatus
  | PaperApproval
  | PaperApprovalListResponse
  | PaperIntentListResponse
  | LiveConfirmationListResponse
  | PaperExecutionListResponse
  | PaperPositionListResponse
  | PaperDaySummary
  | ReviewTradeListResponse
  | ReviewAnnotation
  | ReviewAssignmentResult
  | ReviewStrategyRule
  | ReviewGroup
  | ReviewSettings
  | ReviewAccountCapitalList
  | ReviewReportDraft
  | ReviewTradeReport
  | ReviewTradeReportList
  | ReviewConversation
  | ReviewPrinciples
  | ReviewPrincipleDraft
  | ReviewPrincipleCheck
  | ReviewWhatIf
  | ReviewStrategySuggestions
  | ReviewCheckStatus
  | ReviewPeriod
  | ReviewPeriodList
  | ReviewPeriodCommentary
  | ReviewPeriodCommentaryList
  | ReviewPeriodPayload
  | IndicatorConversation
  | IndicatorAssistantSettings
  | StrategyConversation
  | BrokerConditionList
  | BrokerConditionResult
  | ScreeningCandidates
  | ScreeningSessions
  | SurgeHoldWindows
  | SurgeHoldSeries
  | ScreeningCheck
  | ScreeningFlowWatch
  | ScreeningScript
  | ScreeningLevels
  | ScreeningScriptList
  | RuleCandidatesResponse
  | RuleCandidateProvenance
  | RuleCandidatesEstimate;
export type SchemaVersion = "0.1";
export type Identifier = string;
export type UtcTimestamp = string;
export type NonNegativeDecimalString = string;
export type Side = "buy" | "sell";
export type DecimalString = string;
/**
 * One event relayed from a realtime stream to the app (a broker's, or Alpaca's for live chart bars). Trade and order book frames can be dropped by the broker (no sequence numbers); order events are lossless only within one connection.
 */
export type RealtimeEvent = {
  kind: "realtime_event";
  [k: string]: unknown;
} & RealtimeEvent1;
export type RealtimeEvent1 =
  | {
      kind: "realtime_event";
      schema_version: SchemaVersion;
      event: "trade";
      source_id: Identifier;
      symbol: string;
      instrument_id: null | Identifier;
      price: NonNegativeDecimalString;
      volume: NonNegativeDecimalString;
      currency: string;
      exchange_time_utc: UtcTimestamp;
      received_at_utc: UtcTimestamp;
    }
  | {
      kind: "realtime_event";
      schema_version: SchemaVersion;
      event: "orderbook";
      source_id: Identifier;
      symbol: string;
      instrument_id: null | Identifier;
      currency: string;
      exchange_time_utc: UtcTimestamp;
      asks: {
        price: NonNegativeDecimalString;
        volume: NonNegativeDecimalString;
      }[];
      bids: {
        price: NonNegativeDecimalString;
        volume: NonNegativeDecimalString;
      }[];
    }
  | {
      kind: "realtime_event";
      schema_version: SchemaVersion;
      event: "order";
      broker_id: "toss";
      account_ref: Identifier;
      order_event: string;
      symbol: string;
      side: string;
      status: string;
      filled_quantity: null | NonNegativeDecimalString;
    }
  | {
      kind: "realtime_event";
      schema_version: SchemaVersion;
      event: "ledger_synced";
      stored_new: number;
      conflicts: number;
    }
  | {
      kind: "realtime_event";
      schema_version: SchemaVersion;
      event: "live_bar";
      source_id: "alpaca-sip-stream";
      feed: "sip";
      symbol: string;
      instrument_id: null | Identifier;
      timeframe: "1m";
      interval_start_utc: UtcTimestamp;
      interval_end_utc: UtcTimestamp;
      open: NonNegativeDecimalString;
      high: NonNegativeDecimalString;
      low: NonNegativeDecimalString;
      close: NonNegativeDecimalString;
      volume: NonNegativeDecimalString;
      trade_count: number;
      state: "forming" | "closed";
      origin: "trades" | "bar" | "updated_bar";
      /**
       * When this connection's subscription to the symbol was confirmed. Minutes before it are not built from trades.
       */
      stream_since_utc: string;
      received_at_utc: UtcTimestamp;
    }
  | {
      kind: "realtime_event";
      schema_version: SchemaVersion;
      event: "status";
      connected: boolean;
      detail: null | string;
      subscribed: string[];
      rejected: string[];
    };

export interface InstrumentRef {
  kind: "instrument_ref";
  schema_version: SchemaVersion;
  instrument_id: Identifier;
  symbol: string;
  venue: Identifier;
  asset_class: "us_equity" | "kr_equity";
  currency: "USD" | "KRW";
  identity_as_of: UtcTimestamp;
  identity_source: Identifier;
}
export interface PriceBar {
  kind: "price_bar";
  schema_version: SchemaVersion;
  instrument_id: Identifier;
  timeframe: string;
  interval_start_utc: UtcTimestamp;
  interval_end_utc: UtcTimestamp;
  open: NonNegativeDecimalString;
  high: NonNegativeDecimalString;
  low: NonNegativeDecimalString;
  close: NonNegativeDecimalString;
  volume: NonNegativeDecimalString;
  volume_unit: "shares" | "provider_units";
  /**
   * overnight: the US day market (20:00-04:00 New York time before the trading day it belongs to), served apart from the other sessions: Blue Ocean ATS via BOATS (ADR 0030), or every venue via SIP for the stage 3 flow watch (ADR 0057).
   */
  session:
    "pre" | "regular" | "post" | "overnight" | "all_day" | "closed" | "unknown";
  is_final: boolean;
  quality: "complete" | "partial" | "provisional" | "unknown";
  lineage: {
    kind: "provider" | "aggregated_1m" | "aggregated_1d";
    source_timeframe: "1m" | "1d";
    expected_source_bar_count: number;
    observed_source_bar_count: number;
    source_dataset_revision: Identifier | null;
    calendar_id: Identifier;
    calendar_version: Identifier;
  };
  adjustment: "raw" | "split_adjusted" | "fully_adjusted" | "unknown";
  source_id: Identifier;
  source_feed_scope: Identifier;
  dataset_revision: Identifier;
  available_at_utc: UtcTimestamp;
}
export interface CoverageManifest {
  kind: "coverage_manifest";
  schema_version: SchemaVersion;
  instrument_id: Identifier;
  timeframe: string;
  requested_start_utc: UtcTimestamp;
  requested_end_utc: UtcTimestamp;
  coverage_status: "complete" | "partial" | "empty";
  verification_status: "unverified" | "verified";
  observed_interval_count: number;
  expected_interval_count: number;
  missing_intervals: {
    start_utc: UtcTimestamp;
    end_utc: UtcTimestamp;
    /**
     * fixture_missing: a synthetic fixture has no bar; not_available_as_of_cutoff: published after the cutoff; provider_no_bar: the provider reported no bar (normally no trades in that minute on the feed); outside_entitlement: the plan does not allow this range yet (e.g. the latest 15 minutes of SIP on a free plan); not_yet_final: too recent for an absent bar to be treated as no trades. session_not_covered: the source does not provide this session (e.g. a broker feed confirmed for regular hours only). beyond_source_history: older than this source can serve (e.g. a broker returning only the latest 40 bars).
     */
    reason:
      | "fixture_missing"
      | "not_available_as_of_cutoff"
      | "provider_no_bar"
      | "outside_entitlement"
      | "not_yet_final"
      | "session_not_covered"
      | "beyond_source_history";
  }[];
  source_id: Identifier;
  source_feed_scope: Identifier;
  adjustment: "raw" | "split_adjusted" | "fully_adjusted" | "unknown";
  dataset_revision: Identifier;
  point_in_time_cutoff_utc: UtcTimestamp | null;
}
export interface MarketBarsResponse {
  kind: "market_bars_response";
  schema_version: SchemaVersion;
  bars: PriceBar[];
  coverage: CoverageManifest;
}
export interface SourceCapabilities {
  kind: "source_capabilities";
  schema_version: SchemaVersion;
  source_id: Identifier;
  source_type:
    | "paid_market"
    | "broker_market"
    | "official_public"
    | "permitted_web"
    | "synthetic";
  verification_status: "unknown" | "documented" | "integration_tested";
  entitlement_status: "unknown" | "not_entitled" | "entitled";
  license_status: "unknown" | "not_licensed" | "licensed";
  feeds: string[];
  rights_local_retention: "unknown" | "prohibited" | "allowed";
  observed_at_utc: UtcTimestamp;
}
export interface SourceRecord {
  kind: "source_record";
  schema_version: SchemaVersion;
  source_id: Identifier;
  record_ref: Identifier;
  payload_sha256: string;
  event_at_utc?: UtcTimestamp;
  published_at_utc?: UtcTimestamp;
  available_at_utc?: UtcTimestamp;
  retrieved_at_utc: UtcTimestamp;
  parser_version: Identifier;
}
export interface BrokerConfirmedExecution {
  kind: "broker_confirmed_execution";
  schema_version: SchemaVersion;
  execution_id: Identifier;
  instrument_id: Identifier;
  side: Side;
  quantity: NonNegativeDecimalString;
  price: NonNegativeDecimalString;
  /**
   * USD for US listings, KRW for Korean (kr:) listings.
   */
  currency: "USD" | "KRW";
  executed_at_utc: UtcTimestamp;
  broker_id: Identifier;
  broker_account_ref: Identifier;
  broker_execution_id: Identifier;
  verification_status: "broker_confirmed";
  source_record_ref: Identifier;
  corrects_execution_id?: Identifier;
}
export interface ManualExecution {
  kind: "manual_execution";
  schema_version: SchemaVersion;
  execution_id: Identifier;
  instrument_id: Identifier;
  side: Side;
  quantity: NonNegativeDecimalString;
  price: NonNegativeDecimalString;
  /**
   * USD for US listings, KRW for Korean (kr:) listings.
   */
  currency: "USD" | "KRW";
  /**
   * When the server recorded the user's assertion.
   */
  asserted_at_utc: string;
  time_precision: "exact" | "minute" | "approximate" | "unknown";
  /**
   * Candle the user clicked: context only, never the execution time.
   */
  selected_interval_start_utc: string;
  selected_interval_end_utc: UtcTimestamp;
  evidence_status: "unverified" | "supported" | "reconciled";
  /**
   * User-claimed execution time; null only when time_precision is unknown. Independent of the selected interval.
   */
  executed_at_utc: UtcTimestamp | null;
  fees: NonNegativeDecimalString;
  memo: string;
}
export interface BacktestFill {
  kind: "backtest_fill";
  schema_version: SchemaVersion;
  fill_id: Identifier;
  run_id: Identifier;
  order_id: Identifier;
  instrument_id: Identifier;
  side: Side;
  quantity: NonNegativeDecimalString;
  price: NonNegativeDecimalString;
  currency: "USD" | "KRW";
  filled_at_utc: UtcTimestamp;
  fill_model_version: Identifier;
  fill_reason: Identifier;
  fee?: NonNegativeDecimalString;
  /**
   * @maxItems 10
   */
  notes?:
    | []
    | [Identifier]
    | [Identifier, Identifier]
    | [Identifier, Identifier, Identifier]
    | [Identifier, Identifier, Identifier, Identifier]
    | [Identifier, Identifier, Identifier, Identifier, Identifier]
    | [Identifier, Identifier, Identifier, Identifier, Identifier, Identifier]
    | [
        Identifier,
        Identifier,
        Identifier,
        Identifier,
        Identifier,
        Identifier,
        Identifier,
      ]
    | [
        Identifier,
        Identifier,
        Identifier,
        Identifier,
        Identifier,
        Identifier,
        Identifier,
        Identifier,
      ]
    | [
        Identifier,
        Identifier,
        Identifier,
        Identifier,
        Identifier,
        Identifier,
        Identifier,
        Identifier,
        Identifier,
      ]
    | [
        Identifier,
        Identifier,
        Identifier,
        Identifier,
        Identifier,
        Identifier,
        Identifier,
        Identifier,
        Identifier,
        Identifier,
      ];
}
export interface ScenarioDefinition {
  kind: "scenario_definition";
  schema_version: SchemaVersion;
  scenario_id: Identifier;
  version: number;
  instrument_id: Identifier;
  origin: "hypothetical";
  entry_price: NonNegativeDecimalString;
  exit_price: NonNegativeDecimalString;
  quantity: NonNegativeDecimalString;
  /**
   * USD for US listings, KRW for Korean (kr:) listings.
   */
  currency: "USD" | "KRW";
  /**
   * Total fees for the round trip.
   */
  fee_assumption: string;
  /**
   * Adverse price slippage per share, applied at entry and at exit.
   */
  slippage_assumption: string;
  direction: "long" | "short";
  entry_interval_start_utc: UtcTimestamp;
  exit_interval_start_utc: UtcTimestamp;
  created_at_utc: UtcTimestamp;
}
export interface IndicatorDefinition {
  kind: "indicator_definition";
  schema_version: SchemaVersion;
  indicator_id: Identifier;
  version: Identifier;
  authoring_type: "built_in" | "python" | "visual";
  parameters: {
    [k: string]: unknown;
  };
  warmup_bars: number;
  /**
   * @minItems 1
   */
  output_names: [Identifier, ...Identifier[]];
  point_in_time_policy: "finalized_only" | "partial_allowed_explicitly";
}
export interface AgentEvidence {
  kind: "agent_evidence";
  schema_version: SchemaVersion;
  analysis_id: Identifier;
  agent_version: Identifier;
  source_record_refs: Identifier[];
  dataset_revisions: Identifier[];
  cutoff_utc: UtcTimestamp;
  observations: string[];
  inferences: string[];
  uncertainty: string;
}
export interface BacktestRunConfig {
  kind: "backtest_run_config";
  schema_version: SchemaVersion;
  run_id: Identifier;
  dataset_revision: Identifier;
  strategy_id: Identifier;
  strategy_version: Identifier;
  start_utc: UtcTimestamp;
  end_utc: UtcTimestamp;
  initial_capital: NonNegativeDecimalString;
  currency: "USD" | "KRW";
  fill_policy: "next_eligible_bar_open";
  fee_assumption: NonNegativeDecimalString;
  slippage_assumption: NonNegativeDecimalString;
  seed: number;
}
export interface SessionWindow {
  kind: "session_window";
  schema_version: SchemaVersion;
  calendar_id: Identifier;
  session_date: string;
  is_trading_day: boolean;
  is_early_close: boolean;
  pre_open_utc: UtcTimestamp | null;
  regular_open_utc: UtcTimestamp | null;
  regular_close_utc: UtcTimestamp | null;
  post_close_utc: UtcTimestamp | null;
  calendar_version: Identifier;
  extended_hours_policy_version: Identifier;
}
export interface MarketInstrumentsResponse {
  kind: "market_instruments_response";
  schema_version: SchemaVersion;
  instruments: {
    instrument: InstrumentRef;
    source_id: Identifier;
    dataset_revision: Identifier;
    session_dates: string[];
  }[];
}
export interface ManualLedgerResponse {
  kind: "manual_ledger_response";
  schema_version: SchemaVersion;
  ledger: "manual_actual";
  executions: ManualExecution[];
  positions: LedgerPosition[];
}
export interface LedgerPosition {
  instrument_id: Identifier;
  open_quantity: DecimalString;
  average_cost: NonNegativeDecimalString | null;
  realized_pnl: DecimalString;
  fees: NonNegativeDecimalString;
  unordered_execution_ids: Identifier[];
  /**
   * Broker ledger only: the broker account this FIFO book belongs to. Accounts are never netted against each other.
   */
  account_ref?: string;
  /**
   * Executions without reported fees (Kiwoom): realized P&L and fees leave their fees out. Absent when every fee is known.
   */
  fees_unreported_count?: number;
  /**
   * Broker ledger: settlement lines whose commission and tax are included in fees and realized P&L (Kiwoom US). Absent when none.
   */
  settlement_fee_lines?: number;
}
export interface ScenarioLedgerResponse {
  kind: "scenario_ledger_response";
  schema_version: SchemaVersion;
  ledger: "hypothetical";
  scenarios: {
    scenario: ScenarioDefinition;
    gross_pnl: DecimalString;
    costs: NonNegativeDecimalString;
    net_pnl: DecimalString;
  }[];
}
/**
 * A fill read from a user-supplied broker statement file. Not API-verified.
 */
export interface ImportedExecution {
  kind: "imported_execution";
  schema_version: SchemaVersion;
  execution_id: Identifier;
  instrument_id: Identifier;
  side: Side;
  quantity: NonNegativeDecimalString;
  price: NonNegativeDecimalString;
  fees: NonNegativeDecimalString;
  /**
   * USD for US listings, KRW for Korean (kr:) listings.
   */
  currency: "USD" | "KRW";
  executed_at_utc: UtcTimestamp;
  time_precision: "exact" | "minute";
  broker_label: string;
  broker_execution_id: string | null;
  source: {
    batch_id: Identifier;
    file_sha256: string;
    row_number: number;
  };
  verification_status: "statement_imported";
  duplicate_review: {
    decision: "none" | "imported_after_review";
    related: string[];
  };
}
export interface ImportPreviewResponse {
  kind: "import_preview_response";
  schema_version: SchemaVersion;
  batch_id: Identifier;
  file_name: string;
  file_sha256: string;
  broker_label: string;
  columns: string[];
  mapping: {
    executed_at: string | null;
    date: string | null;
    time: string | null;
    symbol: string | null;
    side: string | null;
    quantity: string | null;
    price: string | null;
    fees: string | null;
    broker_execution_id: string | null;
  };
  timestamp_timezone: "America/New_York" | "Asia/Seoul" | "UTC";
  file_format?: "csv" | "xlsx";
  /**
   * @minItems 1
   */
  sheets?: [string, ...string[]];
  sheet?: string;
  header_row?: number;
  already_imported: boolean;
  rows: {
    row_number: number;
    status: "new" | "duplicate_exact" | "possible_duplicate" | "invalid";
    execution: ImportedExecution | null;
    errors: string[];
    matches: string[];
  }[];
  summary: {
    new: number;
    duplicate_exact: number;
    possible_duplicate: number;
    invalid: number;
  };
}
export interface ImportBatch {
  kind: "import_batch";
  schema_version: SchemaVersion;
  batch_id: Identifier;
  file_name: string;
  file_sha256: string;
  broker_label: string;
  committed_at_utc: UtcTimestamp;
  row_count: number;
  imported_execution_ids: Identifier[];
  skipped_rows: {
    row_number: number;
    reason: "invalid" | "duplicate_exact" | "skipped_after_review";
  }[];
}
export interface ImportedLedgerResponse {
  kind: "imported_ledger_response";
  schema_version: SchemaVersion;
  ledger: "statement_imported";
  executions: ImportedExecution[];
  positions: LedgerPosition[];
  batches: ImportBatch[];
}
/**
 * A registered provider key as shown to the user. Secret values and full account numbers are never part of this contract.
 */
export interface CredentialSummary {
  kind: "credential_summary";
  schema_version: SchemaVersion;
  credential_id: string;
  provider:
    | "alpaca"
    | "kis"
    | "toss"
    | "kiwoom"
    | "meritz"
    | "finra"
    | "ecos"
    | "anthropic"
    | "openrouter";
  label: string;
  account_suffix: string | null;
  /**
   * Whether a broker key belongs to a real (실전) or a demo (모의투자) account; null for vendor keys, which are not per account.
   */
  environment: "real" | "demo" | null;
  priority: number;
  enabled: boolean;
  /**
   * The key's provider is the running market-data provider.
   */
  active: boolean;
  created_at_utc: UtcTimestamp;
  updated_at_utc: UtcTimestamp;
  status: null | {
    state: "idle" | "ok" | "cooling" | "error";
    cooling_until_utc: UtcTimestamp | null;
    last_error: string | null;
    last_used_at_utc: UtcTimestamp | null;
  };
}
export interface CredentialListResponse {
  kind: "credential_list_response";
  schema_version: SchemaVersion;
  active_provider: "fake" | "alpaca" | "kis" | "toss" | "kiwoom" | "meritz";
  providers: {
    provider:
      | "alpaca"
      | "kis"
      | "toss"
      | "kiwoom"
      | "meritz"
      | "finra"
      | "ecos"
      | "anthropic"
      | "openrouter";
    display_name: string;
    per_account: boolean;
    /**
     * @minItems 1
     */
    fields: [
      {
        name: string;
        label: string;
      },
      ...{
        name: string;
        label: string;
      }[],
    ];
  }[];
  credentials: CredentialSummary[];
}
/**
 * Consecutive trading sessions ending at end_date (inclusive), oldest first.
 */
export interface SessionListResponse {
  kind: "session_list_response";
  schema_version: SchemaVersion;
  calendar_id: "XNAS" | "XNYS" | "XKRX" | "XKOS";
  end_date: string;
  /**
   * @maxItems 120
   */
  sessions: SessionWindow[];
}
/**
 * US-listed stocks matching a ticker or company-name query, from the provider's symbol directory. Any result can be charted with the active provider.
 */
export interface SymbolSearchResponse {
  kind: "symbol_search_response";
  schema_version: SchemaVersion;
  query: string;
  source_id: Identifier;
  /**
   * When the directory was last fetched from the provider.
   */
  fetched_at_utc: string;
  /**
   * The directory is older than a day and could not be refreshed; results may miss new listings.
   */
  stale: boolean;
  /**
   * @maxItems 50
   */
  results: {
    listing: {
      instrument: InstrumentRef;
      source_id: Identifier;
      dataset_revision: Identifier;
      session_dates: string[];
    };
    name: string;
    /**
     * Korean display name from Toss, when a Toss key is registered and Toss has one.
     */
    local_name: null | string;
    /**
     * ADR 0033: the result is the listing this old ticker was renamed to.
     */
    former_symbol?: string;
    /**
     * ADR 0033: a delisted instrument seen in trades; its chart ends where exchange trading ended.
     */
    status?: "delisted";
    /**
     * Delisted: the latest trade date seen for it (the chart's natural date).
     */
    last_trade_date?: string;
    /**
     * Delisted: the ticker it trades under now (often an OTC ticker), if it was renamed.
     */
    moved_to?: null | string;
  }[];
}
/**
 * Splits of a US listing: the provider's (Alpaca corporate actions), and splits the dilution analyzer read from SEC filings by rules, not compared with another source (ADR 0046). Evidence only: no price depends on it, and a difference does not say which side is wrong.
 */
export interface FilingSplitsResponse {
  kind: "filing_splits_response";
  schema_version: SchemaVersion;
  instrument_id: string;
  /**
   * not_checked: the analyzer never read this issuer. none_found: its filings named none, which is no guarantee. Before filings_from nothing was read.
   */
  status: "unavailable" | "not_checked" | "none_found" | "found";
  filings_from: string | null;
  as_of: string | null;
  /**
   * @maxItems 200
   */
  rows: FilingSplitRow[];
  /**
   * Null when the provider's splits could not be read.
   */
  compared_with: string | null;
  /**
   * @maxItems 200
   */
  differences: {
    kind:
      "ratio_differs" | "filing_only" | "provider_only" | "filing_unconfirmed";
    filing: FilingSplitRow | null;
    provider: {
      on: string;
      numerator: number;
      denominator: number;
    } | null;
  }[];
  /**
   * Every split either side names, oldest first: same (both), not_compared (the analyzer did not read that period), or one of the differences. Unconfirmed readings that match nothing are left out.
   *
   * @maxItems 200
   */
  events: {
    kind:
      | "same"
      | "not_compared"
      | "ratio_differs"
      | "filing_only"
      | "provider_only"
      | "filing_unconfirmed";
    filing: FilingSplitRow | null;
    provider: {
      on: string;
      numerator: number;
      denominator: number;
    } | null;
  }[];
}
export interface FilingSplitRow {
  effective: string;
  /**
   * New shares.
   */
  numerator: number;
  /**
   * Old shares.
   */
  denominator: number;
  status: "confirmed" | "scheduled" | "conflict";
}
/**
 * A point-in-time quote read on demand from a broker: last price, order book, recent trades and daily price limits. Not stored; prices are exact decimal strings and times UTC.
 */
export interface MarketQuote {
  kind: "market_quote";
  schema_version: SchemaVersion;
  instrument_id: Identifier;
  symbol: string;
  source_id: Identifier;
  currency: "USD" | "KRW";
  /**
   * When this API read the quote.
   */
  observed_at_utc: string;
  last: null | {
    price: DecimalString;
    at_utc: UtcTimestamp;
  };
  orderbook: null | {
    at_utc: UtcTimestamp;
    asks: {
      price: DecimalString;
      volume: NonNegativeDecimalString;
    }[];
    bids: {
      price: DecimalString;
      volume: NonNegativeDecimalString;
    }[];
  };
  /**
   * @maxItems 50
   */
  trades: {
    price: DecimalString;
    volume: NonNegativeDecimalString;
    at_utc: UtcTimestamp;
  }[];
  price_limits: null | {
    upper: DecimalString;
    lower: DecimalString;
    at_utc: UtcTimestamp;
  };
}
/**
 * A broker's reference data for one stock and its active buying warnings, read on demand.
 */
export interface StockInfo {
  kind: "stock_info";
  schema_version: SchemaVersion;
  instrument_id: Identifier;
  symbol: string;
  source_id: Identifier;
  observed_at_utc: UtcTimestamp;
  name: null | string;
  english_name: null | string;
  isin: null | string;
  market: null | string;
  security_type: null | string;
  is_common_share: null | boolean;
  status: null | string;
  currency: null | string;
  list_date: null | string;
  delist_date: null | string;
  shares_outstanding: null | NonNegativeDecimalString;
  leverage_factor: null | DecimalString;
  warnings: {
    type: string;
    exchange: null | string;
    start_date: null | string;
    end_date: null | string;
  }[];
}
/**
 * A broker's reference (display) exchange rate for one minute-long window; actual trades may use a different rate.
 */
export interface ExchangeRate {
  kind: "exchange_rate";
  schema_version: SchemaVersion;
  source_id: Identifier;
  observed_at_utc: UtcTimestamp;
  base_currency: "USD" | "KRW";
  quote_currency: "USD" | "KRW";
  rate: NonNegativeDecimalString;
  mid_rate: null | NonNegativeDecimalString;
  basis_point: null | DecimalString;
  change: null | string;
  valid_from_utc: UtcTimestamp;
  valid_until_utc: UtcTimestamp;
}
/**
 * A broker's market hours for the previous, current and next business day, compared with the local exchange calendar where one exists. Closed sessions are absent.
 */
export interface BrokerMarketCalendar {
  kind: "broker_market_calendar";
  schema_version: SchemaVersion;
  source_id: Identifier;
  market: "US" | "KR";
  observed_at_utc: UtcTimestamp;
  /**
   * @maxItems 3
   */
  days:
    | []
    | [
        {
          role: "previous" | "today" | "next";
          date: string;
          sessions: {
            name: "day_market" | "pre_market" | "regular" | "after_market";
            start_utc: UtcTimestamp;
            end_utc: UtcTimestamp;
            local_start_utc: null | UtcTimestamp;
            local_end_utc: null | UtcTimestamp;
            /**
             * Whether the local calendar the charts use has the same bounds; null when there is no local session to compare.
             */
            agrees: null | boolean;
          }[];
        },
      ]
    | [
        {
          role: "previous" | "today" | "next";
          date: string;
          sessions: {
            name: "day_market" | "pre_market" | "regular" | "after_market";
            start_utc: UtcTimestamp;
            end_utc: UtcTimestamp;
            local_start_utc: null | UtcTimestamp;
            local_end_utc: null | UtcTimestamp;
            /**
             * Whether the local calendar the charts use has the same bounds; null when there is no local session to compare.
             */
            agrees: null | boolean;
          }[];
        },
        {
          role: "previous" | "today" | "next";
          date: string;
          sessions: {
            name: "day_market" | "pre_market" | "regular" | "after_market";
            start_utc: UtcTimestamp;
            end_utc: UtcTimestamp;
            local_start_utc: null | UtcTimestamp;
            local_end_utc: null | UtcTimestamp;
            /**
             * Whether the local calendar the charts use has the same bounds; null when there is no local session to compare.
             */
            agrees: null | boolean;
          }[];
        },
      ]
    | [
        {
          role: "previous" | "today" | "next";
          date: string;
          sessions: {
            name: "day_market" | "pre_market" | "regular" | "after_market";
            start_utc: UtcTimestamp;
            end_utc: UtcTimestamp;
            local_start_utc: null | UtcTimestamp;
            local_end_utc: null | UtcTimestamp;
            /**
             * Whether the local calendar the charts use has the same bounds; null when there is no local session to compare.
             */
            agrees: null | boolean;
          }[];
        },
        {
          role: "previous" | "today" | "next";
          date: string;
          sessions: {
            name: "day_market" | "pre_market" | "regular" | "after_market";
            start_utc: UtcTimestamp;
            end_utc: UtcTimestamp;
            local_start_utc: null | UtcTimestamp;
            local_end_utc: null | UtcTimestamp;
            /**
             * Whether the local calendar the charts use has the same bounds; null when there is no local session to compare.
             */
            agrees: null | boolean;
          }[];
        },
        {
          role: "previous" | "today" | "next";
          date: string;
          sessions: {
            name: "day_market" | "pre_market" | "regular" | "after_market";
            start_utc: UtcTimestamp;
            end_utc: UtcTimestamp;
            local_start_utc: null | UtcTimestamp;
            local_end_utc: null | UtcTimestamp;
            /**
             * Whether the local calendar the charts use has the same bounds; null when there is no local session to compare.
             */
            agrees: null | boolean;
          }[];
        },
      ];
}
/**
 * A broker research table for reading (rankings, market indicators, sectors, Korean trading trends). Values are exact strings as the broker sent them, times are UTC, nested fields are dotted column names. Not an input to charts, indicators or backtests.
 */
export interface ResearchTable {
  kind: "research_table";
  schema_version: SchemaVersion;
  source_id: Identifier;
  dataset:
    | "rankings"
    | "market_indicator_prices"
    | "market_indicator_candles"
    | "market_indicator_investor_trading"
    | "sectors"
    | "sector_rankings"
    | "sector"
    | "sector_stocks"
    | "sector_etfs"
    | "stock_investor_trading"
    | "stock_program_trades"
    | "stock_short_selling"
    | "stock_credit_trades"
    | "stock_securities_lending";
  /**
   * The symbol or sector ID the table is about, if any.
   */
  key: null | string;
  params: {
    [k: string]: string;
  };
  observed_at_utc: UtcTimestamp;
  as_of_utc: null | UtcTimestamp;
  /**
   * Value to pass as `until` or `before` for older rows.
   */
  next_cursor: null | string;
  /**
   * @maxItems 80
   */
  columns: string[];
  /**
   * @maxItems 2000
   */
  rows: (null | boolean | string)[][];
}
/**
 * ADR 0049: one Toss stock ranking read on demand (trading amount or volume, gainers, losers, or Korean investors' net buying or selling). Values are exact decimal strings as Toss sent them; each row carries the listing the symbol directory knows for it, so it can be opened on a chart. Not stored and not chart data.
 */
export interface StockRankingsResponse {
  kind: "stock_rankings_response";
  schema_version: SchemaVersion;
  source_id: Identifier;
  /**
   * TOSS_SECURITIES_* count Toss Securities fills only; the others the whole market. NET_* are Korean investors' net buying or selling (KRX and NXT together).
   */
  ranking:
    | "MARKET_TRADING_AMOUNT"
    | "MARKET_TRADING_VOLUME"
    | "TOP_GAINERS"
    | "TOP_LOSERS"
    | "TOSS_SECURITIES_TRADING_AMOUNT"
    | "TOSS_SECURITIES_TRADING_VOLUME"
    | "NET_BUY"
    | "NET_SELL";
  market: "US" | "KR";
  /**
   * Trading days ranked over; null for investor rankings (latest business day only).
   */
  duration: null | ("realtime" | "1d" | "1w" | "1mo" | "3mo" | "6mo" | "1y");
  investor: null | ("foreigner" | "institution" | "individual");
  /**
   * Investment-caution stocks were left out (Toss excludeInvestmentCaution).
   */
  exclude_caution: boolean;
  observed_at_utc: UtcTimestamp;
  /**
   * When Toss computed the ranking; null when it has none for this choice.
   */
  ranked_at_utc: null | UtcTimestamp;
  /**
   * @maxItems 100
   */
  rows: {
    rank: number;
    symbol: string;
    currency: null | string;
    last_price: null | DecimalString;
    /**
     * Gainers and losers: the price at the start of the duration; other rankings: the previous close.
     */
    base_price: null | DecimalString;
    /**
     * Decimal ratio (0.0125 = 1.25%) of last_price over base_price.
     */
    change_rate: null | DecimalString;
    trading_volume: null | DecimalString;
    trading_amount: null | DecimalString;
    /**
     * NET_BUY / NET_SELL: net amount bought or sold in KRW, always positive.
     */
    net_amount: null | DecimalString;
    /**
     * The symbol directory's listing, to open on a chart; null when the symbol is not in a known list.
     */
    listing: null | {
      instrument: InstrumentRef;
      source_id: Identifier;
      dataset_revision: Identifier;
      session_dates: string[];
    };
    name: null | string;
    local_name: null | string;
  }[];
}
/**
 * An order's execution as reported by a broker API, read on demand and stored append-only. A separate ledger from manual entries and statement imports; never summed with them.
 */
export interface BrokerOrderExecution {
  kind: "broker_order_execution";
  schema_version: SchemaVersion;
  execution_id: Identifier;
  instrument_id: Identifier;
  symbol: string;
  side: Side;
  quantity: NonNegativeDecimalString;
  price: NonNegativeDecimalString;
  /**
   * null when the broker's order history does not report it (Kiwoom, Meritz); never assumed zero.
   */
  fees: null | NonNegativeDecimalString;
  /**
   * null when the broker's order history does not report it (Kiwoom, Meritz); never assumed zero.
   */
  commission: null | NonNegativeDecimalString;
  /**
   * null when the broker's order history does not report it (Kiwoom, Meritz); never assumed zero.
   */
  tax: null | NonNegativeDecimalString;
  /**
   * USD for US listings, KRW for Korean (kr:) listings.
   */
  currency: "USD" | "KRW";
  executed_at_utc: null | UtcTimestamp;
  /**
   * reported_last_fill: the broker's filledAt for the order, when its last fill happened (Toss). reported_fill_time: the one fill time the broker reports for the order, without saying whether it is the first or the last fill (Kiwoom cntr_time, Meritz cntg_ymdh). Neither is a per-fill time. not_reported: the broker reports no fill time (Kiwoom domestic settlement lines); executed_at_utc is null and trade_date gives the day.
   */
  time_meaning: "reported_last_fill" | "reported_fill_time" | "not_reported";
  /**
   * order_aggregate: one record per order, total filled quantity at the average fill price. settlement_line: one line of the broker's transaction history (Kiwoom domestic), without an order number.
   */
  granularity: "order_aggregate" | "settlement_line";
  order_type: string;
  order_status: string;
  /**
   * Null when the broker reports no order time (settlement lines).
   */
  ordered_at_utc: null | UtcTimestamp;
  settlement_date: null | string;
  broker_id: "toss" | "kiwoom" | "meritz";
  broker_account_ref: Identifier;
  broker_order_id: string;
  verification_status: "broker_api_reported";
  synced_at_utc: UtcTimestamp;
  /**
   * ADR 0033: renamed - the trade is on the chart of the ticker the company uses now (symbol keeps the ticker the broker reported); delisted - the company has left US exchanges and its chart ends there. Absent for a plain listing.
   */
  instrument_resolution?: "renamed" | "delisted";
  /**
   * The trade (contract) date in the exchange's calendar, when no fill time is reported.
   */
  trade_date?: string;
}
export interface BrokerLedgerResponse {
  kind: "broker_ledger_response";
  schema_version: SchemaVersion;
  ledger: "broker_api";
  executions: BrokerOrderExecution[];
  positions: LedgerPosition[];
  /**
   * All executions in the ledger (or for the instrument); `executions` may list only the newest of them.
   */
  execution_count?: number;
}
/**
 * What one on-demand sync of closed broker orders stored.
 */
export interface BrokerSyncResult {
  kind: "broker_sync_result";
  schema_version: SchemaVersion;
  broker_id: "toss" | "kiwoom" | "meritz";
  synced_at_utc: UtcTimestamp;
  accounts: number;
  orders_seen: number;
  stored_new: number;
  already_stored: number;
  skipped: {
    not_filled: number;
    unsupported_currency: number;
    unknown_instrument: number;
    /**
     * Kiwoom and Meritz: orders whose reported time could not be placed on a US session (04:00-20:00 New York, or the day market before it). Not stored.
     */
    time_unresolved?: number;
  };
  /**
   * Broker order IDs whose reported execution changed after it was stored; the stored record is kept.
   */
  conflicts: string[];
  /**
   * Symbols skipped as unknown_instrument, with their order counts (most first, at most 1,000).
   *
   * @maxItems 1000
   */
  unknown_symbols?: {
    symbol: string;
    orders: number;
  }[];
}
/**
 * A broker account view read on demand: holdings, buying power, commission rates and open orders. Account numbers appear only as their last four digits. Nothing here is stored.
 */
export interface BrokerAccountSnapshot {
  kind: "broker_account_snapshot";
  schema_version: SchemaVersion;
  broker_id: "toss" | "meritz";
  observed_at_utc: UtcTimestamp;
  accounts: {
    account_ref: Identifier;
    account_seq: number;
    account_suffix: null | string;
    account_type: string;
    summary: null | {
      purchase_amount: {
        krw: null | DecimalString;
        usd: null | DecimalString;
      };
      market_value: {
        krw: null | DecimalString;
        usd: null | DecimalString;
      };
      profit_loss: {
        krw: null | DecimalString;
        usd: null | DecimalString;
      };
      profit_loss_rate: null | DecimalString;
      daily_profit_loss: {
        krw: null | DecimalString;
        usd: null | DecimalString;
      };
      daily_profit_loss_rate: null | DecimalString;
    };
    holdings: {
      symbol: string;
      name: null | string;
      market_country: null | string;
      currency: null | string;
      quantity: null | NonNegativeDecimalString;
      last_price: null | DecimalString;
      average_purchase_price: null | DecimalString;
      purchase_amount: null | DecimalString;
      market_value: null | DecimalString;
      profit_loss: null | DecimalString;
      profit_loss_rate: null | DecimalString;
      daily_profit_loss: null | DecimalString;
      commission: null | DecimalString;
      tax: null | DecimalString;
    }[];
    buying_power: {
      usd: null | DecimalString;
      krw: null | DecimalString;
    };
    commission_rates: {
      market_country: string;
      rate: null | DecimalString;
      start_date: null | string;
      end_date: null | string;
    }[];
    open_orders: {
      broker_order_id: string;
      symbol: string;
      side: string;
      order_type: null | string;
      status: string;
      price: null | DecimalString;
      quantity: null | NonNegativeDecimalString;
      filled_quantity: null | NonNegativeDecimalString;
      currency: null | string;
      ordered_at_utc: null | UtcTimestamp;
    }[];
    open_conditional_orders: {
      conditional_order_id: string;
      type: string;
      status: string;
      symbol: string;
      quantity: null | NonNegativeDecimalString;
      expire_date: null | string;
      created_at_utc: null | UtcTimestamp;
    }[];
    /**
     * Parts of this account that could not be read; the rest is shown.
     */
    errors: string[];
  }[];
}
/**
 * How much of one stock a broker account can sell now, read on demand.
 */
export interface BrokerSellableQuantity {
  kind: "broker_sellable_quantity";
  schema_version: SchemaVersion;
  broker_id: "toss";
  account_ref: Identifier;
  symbol: string;
  sellable_quantity: NonNegativeDecimalString;
  observed_at_utc: UtcTimestamp;
}
/**
 * Trade ticks this app received from a broker stream for one symbol and New York date. Lossy by nature: a received record, never a complete tape, and never an input to bars.
 */
export interface TickListResponse {
  kind: "tick_list_response";
  schema_version: SchemaVersion;
  source_id: Identifier;
  symbol: string;
  session_date: string;
  completeness: "lossy_stream";
  /**
   * All stored ticks for the day; `ticks` may hold only the latest of them.
   */
  count: number;
  truncated: boolean;
  /**
   * @maxItems 5000
   */
  ticks: {
    price: NonNegativeDecimalString;
    volume: NonNegativeDecimalString;
    currency: string;
    exchange_time_utc: UtcTimestamp;
    received_at_utc: UtcTimestamp;
  }[];
}
export interface BacktestStrategy {
  kind: "backtest_strategy";
  schema_version: SchemaVersion;
  strategy_id: Identifier;
  name: string;
  version: number;
  strategy_type: "rules" | "python";
  definition: {
    type: "rules" | "python";
    [k: string]: unknown;
  };
  definition_sha256: string;
  created_at_utc: UtcTimestamp;
  versions?: number[];
}
export interface BacktestStrategyListResponse {
  kind: "backtest_strategy_list_response";
  schema_version: SchemaVersion;
  strategies: BacktestStrategy[];
}
export interface BacktestStrategyPine {
  kind: "backtest_strategy_pine";
  schema_version: SchemaVersion;
  strategy_id: string;
  version: number;
  source: string;
  unsupported: string[];
  template_version: number;
}
export interface BacktestRun {
  kind: "backtest_run";
  schema_version: SchemaVersion;
  run_id: Identifier;
  status: "queued" | "running" | "succeeded" | "failed" | "cancelled";
  progress: number;
  strategy_id: Identifier;
  strategy_version: number;
  strategy_sha256: string;
  config: {
    /**
     * @minItems 1
     * @maxItems 20
     */
    instrument_ids:
      | [Identifier]
      | [Identifier, Identifier]
      | [Identifier, Identifier, Identifier]
      | [Identifier, Identifier, Identifier, Identifier]
      | [Identifier, Identifier, Identifier, Identifier, Identifier]
      | [Identifier, Identifier, Identifier, Identifier, Identifier, Identifier]
      | [
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
        ]
      | [
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
        ]
      | [
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
        ]
      | [
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
        ]
      | [
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
        ]
      | [
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
        ]
      | [
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
        ]
      | [
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
        ]
      | [
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
        ]
      | [
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
        ]
      | [
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
        ]
      | [
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
        ]
      | [
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
        ]
      | [
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
          Identifier,
        ];
    timeframe: string;
    start_date: string;
    end_date: string;
    initial_capital: NonNegativeDecimalString;
    currency: "USD" | "KRW";
    fee_rate: NonNegativeDecimalString;
    fee_per_order: NonNegativeDecimalString;
    slippage_bps: NonNegativeDecimalString;
    fill_policy: "next_eligible_bar_open";
    as_of_utc: UtcTimestamp | null;
    seed: number;
    adjustment?: "raw" | "split_adjusted" | "fully_adjusted";
    /**
     * Bar-count mode: the first N bars from start_date, read forward up to end_date (any past window, not only up to today). Absent: every bar from start_date to end_date.
     */
    bar_count?: number;
    /**
     * Walk-forward (ADR 0032): rolling in-sample/out-of-sample windows in bars; each window's grid combination with the best in-sample objective trades its out-of-sample stretch.
     */
    walk_forward?: {
      in_sample_bars: number;
      out_of_sample_bars: number;
      objective:
        "net_return" | "return_over_drawdown" | "profit_factor" | "win_rate";
      /**
       * @minItems 1
       * @maxItems 3
       */
      grid:
        | [
            {
              path: string;
              /**
               * @minItems 1
               * @maxItems 20
               */
              values:
                | [number]
                | [number, number]
                | [number, number, number]
                | [number, number, number, number]
                | [number, number, number, number, number]
                | [number, number, number, number, number, number]
                | [number, number, number, number, number, number, number]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ];
            },
          ]
        | [
            {
              path: string;
              /**
               * @minItems 1
               * @maxItems 20
               */
              values:
                | [number]
                | [number, number]
                | [number, number, number]
                | [number, number, number, number]
                | [number, number, number, number, number]
                | [number, number, number, number, number, number]
                | [number, number, number, number, number, number, number]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ];
            },
            {
              path: string;
              /**
               * @minItems 1
               * @maxItems 20
               */
              values:
                | [number]
                | [number, number]
                | [number, number, number]
                | [number, number, number, number]
                | [number, number, number, number, number]
                | [number, number, number, number, number, number]
                | [number, number, number, number, number, number, number]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ];
            },
          ]
        | [
            {
              path: string;
              /**
               * @minItems 1
               * @maxItems 20
               */
              values:
                | [number]
                | [number, number]
                | [number, number, number]
                | [number, number, number, number]
                | [number, number, number, number, number]
                | [number, number, number, number, number, number]
                | [number, number, number, number, number, number, number]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ];
            },
            {
              path: string;
              /**
               * @minItems 1
               * @maxItems 20
               */
              values:
                | [number]
                | [number, number]
                | [number, number, number]
                | [number, number, number, number]
                | [number, number, number, number, number]
                | [number, number, number, number, number, number]
                | [number, number, number, number, number, number, number]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ];
            },
            {
              path: string;
              /**
               * @minItems 1
               * @maxItems 20
               */
              values:
                | [number]
                | [number, number]
                | [number, number, number]
                | [number, number, number, number]
                | [number, number, number, number, number]
                | [number, number, number, number, number, number]
                | [number, number, number, number, number, number, number]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ]
                | [
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                    number,
                  ];
            },
          ];
      /**
       * true: every in-sample stretch starts at the first bar and grows; false (default): rolling windows of in_sample_bars.
       */
      anchored?: boolean;
    };
  };
  created_at_utc: UtcTimestamp;
  started_at_utc: UtcTimestamp | null;
  finished_at_utc: UtcTimestamp | null;
  error: string | null;
  summary: {
    final_equity: DecimalString;
    net_return: DecimalString | null;
    max_drawdown: DecimalString | null;
    trade_count: number;
    benchmark_return: DecimalString | null;
    warning_count: number;
  } | null;
}
export interface BacktestRunListResponse {
  kind: "backtest_run_list_response";
  schema_version: SchemaVersion;
  runs: BacktestRun[];
}
export interface BacktestResults {
  kind: "backtest_results";
  schema_version: SchemaVersion;
  run_id: Identifier;
  engine_version: Identifier;
  fill_model_version: Identifier;
  currency: "USD" | "KRW";
  initial_capital: NonNegativeDecimalString;
  final_equity: DecimalString;
  metrics: {
    net_return: DecimalString | null;
    gross_return: DecimalString | null;
    max_drawdown: DecimalString | null;
    win_rate: DecimalString | null;
    profit_factor: DecimalString | null;
    exposure: DecimalString | null;
    turnover: DecimalString | null;
    benchmark_return: DecimalString | null;
    average_win: DecimalString | null;
    average_loss: DecimalString | null;
    fees: NonNegativeDecimalString;
    slippage_cost: NonNegativeDecimalString;
    trade_count: number;
  };
  metric_definitions: {
    [k: string]: string;
  };
  equity_curve: {
    time_utc: UtcTimestamp;
    equity: DecimalString;
    cash: DecimalString;
    drawdown: NonNegativeDecimalString;
    benchmark_equity: DecimalString;
  }[];
  orders: {
    order_id: Identifier;
    instrument_id: Identifier;
    side: Side;
    signal_utc: UtcTimestamp;
    status:
      | "queued"
      | "filled"
      | "rejected"
      | "unfilled_at_end"
      | "expired"
      | "cancelled";
    reason: Identifier | null;
    filled_at_utc: UtcTimestamp | null;
    /**
     * Absent for market orders.
     */
    order_type?: "limit" | "stop";
    /**
     * The limit or stop price.
     */
    price?: string;
    /**
     * Bars the order waited for its price before expiring.
     */
    expire_bars?: number;
  }[];
  fills: BacktestFill[];
  trades: {
    instrument_id: Identifier;
    entry_order_id: Identifier;
    entry_utc: UtcTimestamp;
    entry_price: NonNegativeDecimalString;
    quantity: NonNegativeDecimalString;
    exit_utc: UtcTimestamp | null;
    exit_price: NonNegativeDecimalString | null;
    exit_reason:
      | "signal"
      | "stop_loss"
      | "trailing_stop"
      | "take_profit"
      | "breakeven_stop"
      | "open_at_end";
    open_quantity: NonNegativeDecimalString;
    net_pnl: DecimalString;
    return: DecimalString | null;
  }[];
  per_symbol: {
    instrument_id: Identifier;
    trade_count: number;
    win_rate: DecimalString | null;
    realized_pnl: DecimalString;
    unrealized_pnl: DecimalString;
  }[];
  inputs: {
    instrument_id: Identifier;
    timeframe: string;
    calendar_id: Identifier;
    calendar_version: Identifier;
    requested_start_utc: UtcTimestamp;
    requested_end_utc: UtcTimestamp;
    as_of_utc: UtcTimestamp | null;
    source_ids: Identifier[];
    feed_scopes: Identifier[];
    adjustments: Identifier[];
    dataset_revisions: Identifier[];
    bar_count: number;
    expected_interval_count: number;
    missing_interval_count: number;
    /**
     * @maxItems 50
     */
    missing_intervals: {
      start_utc: UtcTimestamp;
      end_utc: UtcTimestamp;
      reason: Identifier;
    }[];
    non_final_bar_count: number;
    bars_sha256: string;
    suspected_split_dates: string[];
    adjustment_requested?: "raw" | "split_adjusted" | "fully_adjusted";
    /**
     * Bar-count mode: the number of bars asked for; bar_count is how many were found.
     */
    bar_count_requested?: number;
    /**
     * Larger-timeframe bars that rule operands were computed on (ADR 0039 amendment B3), pinned like the run's own bars.
     */
    higher_timeframes?: {
      timeframe: "15m" | "30m" | "60m" | "120m" | "240m" | "1d" | "1w";
      /**
       * Final larger bars that closed before the run's first bar, used only to warm the indicators up.
       */
      warmup_bars: number;
      requested_start_utc?: UtcTimestamp;
      requested_end_utc?: UtcTimestamp;
      source_ids?: Identifier[];
      feed_scopes?: Identifier[];
      adjustments?: Identifier[];
      dataset_revisions?: Identifier[];
      bar_count: number;
      missing_interval_count?: number;
      non_final_bar_count?: number;
      bars_sha256?: string;
    }[];
  }[];
  warnings: string[];
  /**
   * @maxItems 200
   */
  logs: string[];
  /**
   * Python indicator versions used by rules operands (ADR 0023), each pinned by its code SHA-256.
   *
   * @maxItems 80
   */
  custom_indicators?: {
    type: string;
    indicator_id: Identifier;
    version: number;
    name: string;
    code_sha256: string;
  }[];
  warning_details?: {
    code:
      | "missing_intervals"
      | "non_final_bars"
      | "raw_prices"
      | "suspected_splits"
      | "no_bars"
      | "survivorship"
      | "adjusted_prices"
      | "fewer_bars";
    instrument_id: Identifier | null;
    count: number | null;
    dates: string[];
  }[];
  /**
   * Present on walk-forward runs: the windows, the parameters chosen in-sample and their in-sample score. Everything else in the results is out-of-sample only.
   */
  walk_forward?: {
    objective: string;
    in_sample_bars: number;
    out_of_sample_bars: number;
    combinations: number;
    windows: {
      in_sample_start_utc: UtcTimestamp;
      out_of_sample_start_utc: UtcTimestamp;
      out_of_sample_end_utc: UtcTimestamp;
      chosen: {
        path: string;
        value: DecimalString;
      }[];
      in_sample_score: DecimalString | null;
    }[];
    anchored?: boolean;
  };
}
export interface AgentAnalysis {
  kind: "agent_analysis";
  schema_version: SchemaVersion;
  analysis_id: Identifier;
  agent_id: Identifier;
  agent_version: Identifier;
  created_at_utc: UtcTimestamp;
  target: {
    type: "chart" | "trades" | "backtest" | "filings" | "dark_pool";
    instrument_id?: Identifier;
    timeframe?: string;
    execution_count?: number;
    run_id?: Identifier;
    strategy_version?: number;
    instrument_ids?: Identifier[];
    window_days?: number;
    after_days?: number;
    weeks?: number;
  };
  cutoff_utc: UtcTimestamp;
  facts: {
    code: Identifier;
    subject: string | null;
    value: string;
    unit:
      "price" | "percent" | "ratio" | "count" | "days" | "currency" | "text";
    text: string;
    hindsight: boolean;
  }[];
  missing: string[];
  uncertainty: string[];
  warnings: string[];
  dataset_revisions: Identifier[];
  indicator_versions: {
    [k: string]: string;
  };
  source_refs: Identifier[];
  commentaries: {
    model: Identifier;
    language: "en" | "ko";
    created_at_utc: UtcTimestamp;
    summary: string;
    inferences: string[];
    hypotheses: string[];
    questions: string[];
    uncertainty: string;
  }[];
  evidence: AgentEvidence;
}
export interface AgentAnalysisListResponse {
  kind: "agent_analysis_list_response";
  schema_version: SchemaVersion;
  analyses: AgentAnalysis[];
}
export interface CustomIndicator {
  kind: "custom_indicator";
  schema_version: SchemaVersion;
  indicator_id: Identifier;
  version: number;
  versions: number[];
  type: string;
  name: string;
  /**
   * @maxItems 8
   */
  inputs:
    | []
    | [
        {
          key: string;
          default: number;
        },
      ]
    | [
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
      ]
    | [
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
      ]
    | [
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
      ]
    | [
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
      ]
    | [
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
      ]
    | [
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
      ]
    | [
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
      ];
  /**
   * @minItems 1
   * @maxItems 6
   */
  outputs:
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string];
  pane: "price" | "separate";
  code: string;
  code_sha256: string;
  created_at_utc: UtcTimestamp;
}
export interface CustomIndicatorListResponse {
  kind: "custom_indicator_list_response";
  schema_version: SchemaVersion;
  indicators: CustomIndicator[];
}
export interface CustomIndicatorResult {
  kind: "custom_indicator_result";
  schema_version: SchemaVersion;
  type: string;
  code_sha256: string;
  times: number[];
  outputs: {
    [k: string]: (number | null)[];
  };
}
/**
 * A computed, read-only comparison of the broker API ledger with the manual and statement-import ledgers. Nothing is merged, rewritten or stored.
 */
export interface TradeReconciliationResponse {
  kind: "trade_reconciliation_response";
  schema_version: SchemaVersion;
  /**
   * Derived on request from the ledgers; never stored.
   */
  view: "computed";
  instrument_id: Identifier | null;
  /**
   * Filters the records shown; earlier records still count as counterparts.
   */
  since_utc: UtcTimestamp | null;
  /**
   * Exclusive end of the records shown; later records still count as counterparts.
   */
  until_utc?: UtcTimestamp | null;
  /**
   * First exchange-local day shown (inclusive), on each record's own exchange calendar.
   */
  from_date?: string | null;
  /**
   * Last exchange-local day shown (inclusive).
   */
  to_date?: string | null;
  /**
   * Narrows `records` (and `record_count`) only; `summary` and `breakdown` count every status.
   */
  status_filter?:
    | (
        | "matched"
        | "conflicting"
        | "broker_only"
        | "manual_only"
        | "imported_only"
      )
    | null;
  parameters: {
    price_tolerance_bps: NonNegativeDecimalString;
    time_tolerance_seconds: number;
    approximate_window_seconds: number;
  };
  summary: {
    matched: number;
    conflicting: number;
    broker_only: number;
    manual_only: number;
    imported_only: number;
  };
  /**
   * Records in each ledger before any filter, so a view can tell an empty manual/import ledger from a filtered one.
   */
  ledger_counts?: {
    broker_api: number;
    manual_actual: number;
    statement_imported: number;
  };
  /**
   * Status counts of every record in range (before the status filter), per instrument and per exchange-local day; a record without a time counts under date null.
   */
  breakdown?: {
    by_instrument: {
      instrument_id: Identifier;
      counts: ReconciliationStatusCounts;
    }[];
    by_day: {
      date: string | null;
      counts: ReconciliationStatusCounts;
    }[];
  };
  records: ReconciliationRecord[];
  /**
   * All records; `records` may list only the newest of them, while `summary` always counts all.
   */
  record_count?: number;
}
export interface ReconciliationStatusCounts {
  matched: number;
  conflicting: number;
  broker_only: number;
  manual_only: number;
  imported_only: number;
}
/**
 * One record of an actual-fill ledger as the reconciliation classified it. The ledger record itself is unchanged.
 */
export interface ReconciliationRecord {
  ledger: "broker_api" | "manual_actual" | "statement_imported";
  execution_id: Identifier;
  instrument_id: Identifier;
  side: Side;
  quantity: NonNegativeDecimalString;
  price: NonNegativeDecimalString;
  currency: "USD" | "KRW";
  /**
   * Execution time; for a broker order, its reported last fill (or the order time when none was reported). Null when a manual record's time is unknown.
   */
  time_utc: UtcTimestamp | null;
  time_basis:
    "exact" | "minute" | "approximate" | "unknown" | "reported_last_fill";
  status:
    "matched" | "conflicting" | "broker_only" | "manual_only" | "imported_only";
  counterparts: ReconciliationLink[];
  reasons: (
    | "order_id_link"
    | "aggregated_fills"
    | "time_unknown"
    | "time_approximate"
    | "broker_time_unknown"
    | "quantity_differs"
    | "price_differs"
    | "ambiguous_candidates"
    | "no_broker_counterpart"
    | "no_manual_counterpart"
    | "no_imported_counterpart"
  )[];
}
/**
 * A pairing with a record of another ledger. Differences compare the counterpart group (summed quantity, quantity-weighted average price) with the broker order.
 */
export interface ReconciliationLink {
  ledger: "broker_api" | "manual_actual" | "statement_imported";
  execution_id: Identifier;
  relation: "matched" | "conflicting";
  /**
   * Counterpart quantity minus broker quantity.
   */
  quantity_difference: string;
  /**
   * Counterpart average price against the broker average price, in basis points.
   */
  price_difference_bps: string;
}
export interface CustomIndicatorPreview {
  kind: "custom_indicator_preview";
  schema_version: SchemaVersion;
  name: string;
  /**
   * @maxItems 8
   */
  inputs:
    | []
    | [
        {
          key: string;
          default: number;
        },
      ]
    | [
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
      ]
    | [
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
      ]
    | [
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
      ]
    | [
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
      ]
    | [
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
      ]
    | [
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
      ]
    | [
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
        {
          key: string;
          default: number;
        },
      ];
  pane: "price" | "separate";
  times: number[];
  outputs: {
    [k: string]: (number | null)[];
  };
}
/**
 * Commission and tax of one settlement line (Kiwoom US ust21100), which carries no order number. Positions add these per account and instrument; orders keep fees null.
 */
export interface BrokerFeeLine {
  kind: "broker_fee_line";
  schema_version: SchemaVersion;
  line_id: Identifier;
  broker_id: "kiwoom";
  broker_account_ref: Identifier;
  instrument_id: Identifier;
  symbol: string;
  side: Side;
  settlement_date: string;
  quantity: NonNegativeDecimalString;
  price: NonNegativeDecimalString;
  commission: DecimalString;
  tax: DecimalString;
  currency: "USD";
  synced_at_utc: UtcTimestamp;
}
/**
 * One strategy signal turned into a paper order before anything is sent (ADR 0037). Append-only; its outcome is stored separately.
 */
export interface PaperOrderIntent {
  kind: "paper_order_intent";
  schema_version: SchemaVersion;
  intent_id: string;
  created_at_utc: UtcTimestamp;
  broker_id: "kiwoom" | "kis";
  broker_account_ref: Identifier;
  environment: "demo" | "real";
  approval_id: string;
  strategy: {
    strategy_id: Identifier;
    strategy_version: number;
    definition_sha256: string;
    strategy_kind: "rules" | "python";
    logs_sha256: string | null;
  };
  instrument_id: Identifier;
  symbol: string;
  side: Side;
  currency: "USD" | "KRW";
  data: {
    data_as_of_utc: UtcTimestamp;
    signal_bar_start_utc: UtcTimestamp;
    signal_bar_end_utc: UtcTimestamp;
    signal_bar_final: true;
    timeframe: string;
    source_id: Identifier;
    feed_scope: Identifier;
    dataset_revision: Identifier;
    adjustment: string;
    session: string;
    input_bar_count: number;
    input_bars_sha256: string;
    calendar_id: Identifier;
    calendar_version: Identifier;
    /**
     * source: the data source finalized the signal bar; settle: the plan's settle time after its end had passed
     */
    final_by: "source" | "settle";
    settle_seconds: number | null;
  };
  signal: {
    summary: string;
    /**
     * @maxItems 100
     */
    operands: {
      operand: string;
      value: DecimalString | null;
    }[];
  };
  sizing: {
    method: "shares" | "cash" | "percent_equity";
    input: NonNegativeDecimalString;
    equity_basis: NonNegativeDecimalString | null;
    cash_basis: NonNegativeDecimalString | null;
    basis_as_of_utc: UtcTimestamp | null;
    reference_price: NonNegativeDecimalString;
    reference_price_source: string;
    reference_price_as_of_utc: UtcTimestamp;
    fee_rate: NonNegativeDecimalString;
    rounding: "floor_whole_shares";
  };
  order: {
    order_type: "limit" | "market";
    quantity: NonNegativeDecimalString;
    limit_price: NonNegativeDecimalString | null;
    market_buffer_bps: NonNegativeDecimalString | null;
    estimated_max_price: NonNegativeDecimalString | null;
  };
  fx: {
    krw_per_usd: NonNegativeDecimalString;
    source: string;
    as_of_utc: UtcTimestamp;
  } | null;
  limit_check: {
    passed: boolean;
    /**
     * @maxItems 20
     */
    reasons:
      | []
      | [string]
      | [string, string]
      | [string, string, string]
      | [string, string, string, string]
      | [string, string, string, string, string]
      | [string, string, string, string, string, string]
      | [string, string, string, string, string, string, string]
      | [string, string, string, string, string, string, string, string]
      | [string, string, string, string, string, string, string, string, string]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ];
    order_amount_krw: NonNegativeDecimalString | null;
    limits: PaperOrderLimits;
  };
}
/**
 * Limits of one paper-trading approval (ADR 0037). null means no limit for now.
 */
export interface PaperOrderLimits {
  /**
   * Per-order cap in US dollars (ADR 0047); present only when set.
   */
  max_order_amount_usd?: string;
  /**
   * Instruments newly bought per trading day (ADR 0057 stage 7); present only when set.
   */
  max_daily_new_instruments?: number;
  /**
   * The day's realized plus unrealized loss in US dollars; reaching it turns the kill switch on (ADR 0057 stage 7). Present only when set.
   */
  max_daily_loss_usd?: string;
  /**
   * Dollar cost held plus bid per instrument (ADR 0057 stage 7); present only when set.
   */
  max_position_amount_usd?: string;
  max_order_amount_krw: NonNegativeDecimalString | null;
  max_daily_orders: number | null;
  max_daily_loss_rate: NonNegativeDecimalString | null;
  max_position_amount_krw: NonNegativeDecimalString | null;
  /**
   * @minItems 1
   */
  allowed_instrument_ids: [Identifier, ...Identifier[]];
}
/**
 * One attempt to send a paper order to a broker's demo domain (ADR 0037).
 */
export interface PaperOrderSubmission {
  kind: "paper_order_submission";
  schema_version: SchemaVersion;
  submission_id: Identifier;
  intent_id: string;
  broker_id: "kiwoom" | "kis";
  broker_account_ref: Identifier;
  environment: "demo" | "real";
  operation: string;
  broker_order_type_code: string;
  requested_at_utc: UtcTimestamp;
  responded_at_utc: UtcTimestamp | null;
  broker_order_ref: string | null;
  response_code: string | null;
  response_message: string | null;
  status:
    "pending_response" | "accepted" | "rejected" | "unknown" | "cancelled";
}
/**
 * A fill simulated by a broker's paper-trading server. Never a market fill and never summed with real ledgers (ADR 0037).
 */
export interface PaperExecution {
  kind: "paper_execution";
  schema_version: SchemaVersion;
  execution_id: Identifier;
  broker_id: "kiwoom" | "kis";
  broker_account_ref: Identifier;
  environment: "demo" | "real";
  ledger: "broker_paper" | "broker_live_orders";
  fill_origin: "broker_demo_simulated" | "broker_live";
  intent_id: string | null;
  broker_order_ref: string;
  instrument_id: Identifier;
  symbol: string;
  side: Side;
  quantity: NonNegativeDecimalString;
  price: NonNegativeDecimalString;
  currency: "USD" | "KRW";
  fees: DecimalString | null;
  granularity: "order_aggregate" | "per_fill";
  time_meaning: "reported_fill_time" | "reported_last_fill" | "time_unresolved";
  executed_at_utc: UtcTimestamp | null;
  synced_at_utc: UtcTimestamp;
}
/**
 * Kill-switch and arming state of the paper-order runner (ADR 0037).
 */
export interface PaperRunnerStatus {
  kind: "paper_runner_status";
  schema_version: SchemaVersion;
  halted: boolean;
  halted_reason: string | null;
  armed: boolean;
  approval_id: string | null;
  unknown_submission_count: number;
  last_heartbeat_utc: UtcTimestamp | null;
  updated_at_utc: UtcTimestamp;
}
/**
 * One user approval of a paper-trading plan; its ID is the SHA-256 of its content (ADR 0037).
 */
export interface PaperApproval {
  kind: "paper_approval";
  schema_version: SchemaVersion;
  approval_id: string;
  approved_at_utc: UtcTimestamp;
  strategy: {
    strategy_id: Identifier;
    strategy_version: number;
    definition_sha256: string;
  };
  /**
   * @minItems 1
   * @maxItems 50
   */
  instruments: [
    {
      instrument_id: Identifier;
      symbol: string;
      time_zone: string;
    },
    ...{
      instrument_id: Identifier;
      symbol: string;
      time_zone: string;
    }[],
  ];
  limits: PaperOrderLimits;
  broker_id: "kiwoom" | "kis";
  broker_account_ref: Identifier;
  market_buffer_bps: NonNegativeDecimalString;
  fee_rate: NonNegativeDecimalString;
  fx: {
    krw_per_usd: NonNegativeDecimalString;
    source: string;
    as_of_utc: UtcTimestamp;
  } | null;
  /**
   * fixed: `fx` confirmed at approval; bok_ecos: the runner reads the Bank of Korea ECOS USD/KRW rate each day
   */
  fx_source: "fixed" | "bok_ecos";
  equity_basis: NonNegativeDecimalString | null;
  max_signal_age_seconds: number;
  /**
   * Seconds an accepted order may stay unfilled before the runner cancels it. Absent: left to the user.
   */
  unfilled_cancel_seconds?: number;
  /**
   * Live plans only (ADR 0047): seconds the user has to confirm each order before it expires.
   */
  confirm_seconds?: number;
  /**
   * Seconds after a bar's end after which the runner treats it as final for signals; null: the source's finality only
   */
  bar_settle_seconds: number | null;
  /**
   * Protective exits of the approved strategy (ADR 0044); only when it has any.
   */
  protection?: {
    stop_loss_pct: DecimalString | null;
    take_profit_pct: DecimalString | null;
    stop_loss_atr: {
      [k: string]: unknown;
    } | null;
    trailing_stop: {
      [k: string]: unknown;
    } | null;
  };
}
export interface PaperApprovalListResponse {
  kind: "paper_approval_list_response";
  schema_version: SchemaVersion;
  approvals: PaperApproval[];
}
/**
 * Recent paper-order intents with their outcome and submission (ADR 0037).
 */
export interface PaperIntentListResponse {
  kind: "paper_intent_list_response";
  schema_version: SchemaVersion;
  intents: {
    intent: PaperOrderIntent;
    outcome: {
      status: "submitted" | "blocked" | "expired";
      reason: string | null;
    } | null;
    submission: PaperOrderSubmission | null;
  }[];
}
/**
 * Live orders waiting for the user's confirmation or just confirmed (ADR 0047).
 */
export interface LiveConfirmationListResponse {
  kind: "live_confirmation_list_response";
  schema_version: SchemaVersion;
  now_utc: UtcTimestamp;
  confirmations: {
    intent: PaperOrderIntent;
    requested_at_utc: UtcTimestamp;
    expires_at_utc: UtcTimestamp;
    decision: "confirmed" | "declined" | null;
    decided_at_utc: UtcTimestamp | null;
  }[];
}
/**
 * Simulated paper fills; never real executions (ADR 0037).
 */
export interface PaperExecutionListResponse {
  kind: "paper_execution_list_response";
  schema_version: SchemaVersion;
  executions: PaperExecution[];
}
/**
 * Paper holdings with their protective state; warns about what nothing protects (ADR 0044).
 */
export interface PaperPositionListResponse {
  kind: "paper_position_list_response";
  schema_version: SchemaVersion;
  positions: {
    broker_account_ref: string;
    instrument_id: string;
    symbol: string;
    quantity: DecimalString;
    protection: null | {
      intent_id: string;
      instrument_id: string;
      entry_price: DecimalString;
      entry_time: number;
      entry_bar_time: number;
      stop: DecimalString | null;
      target: DecimalString | null;
      trail_stop: DecimalString | null;
      trail_high: DecimalString | null;
      last_bar_time: number | null;
    };
    /**
     * The running plan is the strategy that opened this protection.
     */
    watched: boolean;
  }[];
}
/**
 * One paper account's day per instrument, from its fills (ADR 0057 stage 7). Average cost, no fees.
 */
export interface PaperDaySummary {
  kind: "paper_day_summary";
  day: string;
  time_zone: string;
  instruments: {
    instrument_id: Identifier;
    symbol: string;
    currency: "USD" | "KRW";
    /**
     * The stage-6 strategy frame; null until stage-6 scripts record it.
     */
    frame: string | null;
    bought_quantity: DecimalString;
    average_buy_price: DecimalString | null;
    sold_quantity: DecimalString;
    average_sell_price: DecimalString | null;
    realized: DecimalString;
    held_quantity: DecimalString;
    held_average_cost: DecimalString | null;
    exits: {
      quantity: DecimalString;
      price: DecimalString;
      realized: DecimalString;
      reason: string;
      at_utc: UtcTimestamp;
    }[];
  }[];
  realized_total: DecimalString;
  note: string;
}
export interface ReviewTradeListResponse {
  kind: "review_trade_list";
  schema_version: SchemaVersion;
  ledger: "manual" | "imported" | "broker";
  total: number;
  offset: number;
  undated_execution_count: number;
  strategies: {
    strategy_id: Identifier;
    name: string;
    rule: "flat" | "day" | "fifo" | "manual";
  }[];
  tags: string[];
  trades: ReviewTrade[];
}
export interface ReviewTrade {
  trade_id: string;
  rule: "flat" | "day" | "fifo" | "manual";
  ledger: "manual" | "imported" | "broker";
  account_ref: string | null;
  instrument_id: Identifier;
  strategy_id: Identifier | null;
  status: "open" | "closed" | "incomplete";
  opened_on: string;
  opened_at_utc: UtcTimestamp | null;
  closed_on: string | null;
  closed_at_utc: UtcTimestamp | null;
  holding_days: number | null;
  entry_quantity: NonNegativeDecimalString;
  average_entry_price: NonNegativeDecimalString | null;
  exit_quantity: NonNegativeDecimalString;
  average_exit_price: NonNegativeDecimalString | null;
  matched_entry_cost: NonNegativeDecimalString;
  open_quantity: NonNegativeDecimalString;
  unmatched_quantity: NonNegativeDecimalString;
  gross_pnl: DecimalString;
  fees: NonNegativeDecimalString;
  net_pnl: DecimalString;
  fees_unreported_count: number;
  time_uncertain: boolean;
  /**
   * @minItems 1
   */
  executions: [ReviewTradeExecution, ...ReviewTradeExecution[]];
  annotation: ReviewAnnotationBody | null;
  principles_broken: number | null;
}
export interface ReviewTradeExecution {
  ledger: "manual" | "imported" | "broker";
  execution_id: Identifier;
  side: Side;
  role: "open" | "close" | "unmatched";
  quantity: NonNegativeDecimalString;
  fill_quantity: NonNegativeDecimalString;
  price: NonNegativeDecimalString;
  executed_at_utc: UtcTimestamp | null;
  session_date: string;
}
export interface ReviewAnnotationBody {
  note: string;
  /**
   * @maxItems 20
   */
  tags:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
  reviewed: boolean;
  recorded_at_utc: UtcTimestamp;
  revision: number;
}
export interface ReviewAnnotation {
  kind: "review_annotation";
  schema_version: SchemaVersion;
  trade_id: string;
  note: string;
  /**
   * @maxItems 20
   */
  tags:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
  reviewed: boolean;
  recorded_at_utc: UtcTimestamp;
  revision: number;
}
export interface ReviewAssignmentResult {
  kind: "review_assignment_result";
  schema_version: SchemaVersion;
  strategy_id: Identifier | null;
  updated: number;
}
export interface ReviewStrategyRule {
  kind: "review_strategy_rule";
  schema_version: SchemaVersion;
  strategy_id: Identifier;
  rule: "flat" | "day" | "fifo" | "manual";
}
export interface ReviewGroup {
  kind: "review_group";
  schema_version: SchemaVersion;
  group_id: Identifier;
  execution_count: number;
}
export interface ReviewSettings {
  kind: "review_settings";
  schema_version: SchemaVersion;
  report_model: "claude-sonnet-5-5" | "claude-opus-5-5" | "claude-haiku-5-5";
  models: ("claude-sonnet-5-5" | "claude-opus-5-5" | "claude-haiku-5-5")[];
}
export interface ReviewAccountCapitalList {
  kind: "review_account_capital_list";
  schema_version: SchemaVersion;
  accounts: {
    account_ref: Identifier;
    currency: "USD" | "KRW";
  }[];
  entries: {
    entry_id: Identifier;
    account_ref: Identifier;
    effective_from: string;
    amount: NonNegativeDecimalString;
    currency: "USD" | "KRW";
    recorded_at_utc: UtcTimestamp;
  }[];
}
export interface ReviewReportDraft {
  kind: "review_report_draft";
  schema_version: SchemaVersion;
  draft_id: Identifier;
  trade_id: string;
  created_at_utc: UtcTimestamp;
  model: "claude-sonnet-5-5" | "claude-opus-5-5" | "claude-haiku-5-5";
  agent_version: Identifier;
  trade: {
    instrument_id: Identifier;
    currency: "USD" | "KRW";
    rule: "flat" | "day" | "fifo" | "manual";
    status: "open" | "closed" | "incomplete";
    opened_on: string;
    closed_on: string | null;
    time_uncertain: boolean;
  };
  facts: {
    code: Identifier;
    subject: string | null;
    value: string;
    unit:
      "price" | "percent" | "ratio" | "count" | "days" | "currency" | "text";
    text: string;
    hindsight: boolean;
  }[];
  missing: string[];
  uncertainty: string[];
  warnings: string[];
  dataset_revisions: Identifier[];
  note: {
    text: string;
    tags: string[];
    written_at_utc: UtcTimestamp;
  } | null;
  /**
   * @maxItems 3
   */
  images:
    | []
    | [
        {
          kind: "entry" | "exit" | "context";
          timeframe: string;
          title: string;
          cutoff_utc: UtcTimestamp;
          /**
           * @minItems 1
           */
          bars: [PriceBar, ...PriceBar[]];
          markers: {
            time_utc: UtcTimestamp;
            side: Side;
            quantity: NonNegativeDecimalString;
            price: NonNegativeDecimalString;
          }[];
        },
      ]
    | [
        {
          kind: "entry" | "exit" | "context";
          timeframe: string;
          title: string;
          cutoff_utc: UtcTimestamp;
          /**
           * @minItems 1
           */
          bars: [PriceBar, ...PriceBar[]];
          markers: {
            time_utc: UtcTimestamp;
            side: Side;
            quantity: NonNegativeDecimalString;
            price: NonNegativeDecimalString;
          }[];
        },
        {
          kind: "entry" | "exit" | "context";
          timeframe: string;
          title: string;
          cutoff_utc: UtcTimestamp;
          /**
           * @minItems 1
           */
          bars: [PriceBar, ...PriceBar[]];
          markers: {
            time_utc: UtcTimestamp;
            side: Side;
            quantity: NonNegativeDecimalString;
            price: NonNegativeDecimalString;
          }[];
        },
      ]
    | [
        {
          kind: "entry" | "exit" | "context";
          timeframe: string;
          title: string;
          cutoff_utc: UtcTimestamp;
          /**
           * @minItems 1
           */
          bars: [PriceBar, ...PriceBar[]];
          markers: {
            time_utc: UtcTimestamp;
            side: Side;
            quantity: NonNegativeDecimalString;
            price: NonNegativeDecimalString;
          }[];
        },
        {
          kind: "entry" | "exit" | "context";
          timeframe: string;
          title: string;
          cutoff_utc: UtcTimestamp;
          /**
           * @minItems 1
           */
          bars: [PriceBar, ...PriceBar[]];
          markers: {
            time_utc: UtcTimestamp;
            side: Side;
            quantity: NonNegativeDecimalString;
            price: NonNegativeDecimalString;
          }[];
        },
        {
          kind: "entry" | "exit" | "context";
          timeframe: string;
          title: string;
          cutoff_utc: UtcTimestamp;
          /**
           * @minItems 1
           */
          bars: [PriceBar, ...PriceBar[]];
          markers: {
            time_utc: UtcTimestamp;
            side: Side;
            quantity: NonNegativeDecimalString;
            price: NonNegativeDecimalString;
          }[];
        },
      ];
  principles: {
    version: number;
    after_the_fact: boolean;
    results: ReviewPrincipleResult[];
  } | null;
  what_if: {
    principles: ReviewWhatIfPart | null;
    strategy: ReviewWhatIfPart | null;
  } | null;
}
export interface ReviewPrincipleResult {
  item_id: string;
  scope: string;
  kind:
    | "stop_loss_pct"
    | "take_profit_pct"
    | "max_position_pct"
    | "no_entry_first_minutes"
    | "max_gap_chase_pct"
    | "max_trades_per_day"
    | "text";
  value: NonNegativeDecimalString | null;
  text: string;
  status: "kept" | "broken" | "not_applicable" | "unknown" | "judgment";
  detail: string;
}
export interface ReviewWhatIfPart {
  type: "principles" | "strategy";
  status: "computed" | "not_applicable" | "unknown" | "no_signal";
  hindsight: true;
  notes: string[];
  detail?: string;
  reason?: "stop" | "target" | "none";
  strategy_id?: Identifier;
  strategy_name?: string;
  timeframe?: string;
  window_start_utc?: UtcTimestamp;
  window_end_utc?: UtcTimestamp;
  entry_price?: NonNegativeDecimalString;
  entry_at_utc?: UtcTimestamp;
  exit_price?: NonNegativeDecimalString;
  exit_at_utc?: UtcTimestamp;
  quantity?: NonNegativeDecimalString;
  gross_pnl?: DecimalString;
  actual_gross_pnl?: DecimalString;
  difference?: DecimalString;
}
export interface ReviewTradeReport {
  kind: "review_trade_report";
  schema_version: SchemaVersion;
  report_id: Identifier;
  draft_id: Identifier;
  trade_id: string;
  model: Identifier;
  language: "en" | "ko";
  created_at_utc: UtcTimestamp;
  summary: string;
  /**
   * @minItems 3
   * @maxItems 3
   */
  sections: [
    {
      key: "entry" | "exit" | "sizing";
      /**
       * @maxItems 20
       */
      evidence:
        | []
        | [string]
        | [string, string]
        | [string, string, string]
        | [string, string, string, string]
        | [string, string, string, string, string]
        | [string, string, string, string, string, string]
        | [string, string, string, string, string, string, string]
        | [string, string, string, string, string, string, string, string]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ];
      /**
       * @maxItems 10
       */
      went_well:
        | []
        | [string]
        | [string, string]
        | [string, string, string]
        | [string, string, string, string]
        | [string, string, string, string, string]
        | [string, string, string, string, string, string]
        | [string, string, string, string, string, string, string]
        | [string, string, string, string, string, string, string, string]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ];
      /**
       * @maxItems 10
       */
      to_improve:
        | []
        | [string]
        | [string, string]
        | [string, string, string]
        | [string, string, string, string]
        | [string, string, string, string, string]
        | [string, string, string, string, string, string]
        | [string, string, string, string, string, string, string]
        | [string, string, string, string, string, string, string, string]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ];
      /**
       * @maxItems 10
       */
      check_next:
        | []
        | [string]
        | [string, string]
        | [string, string, string]
        | [string, string, string, string]
        | [string, string, string, string, string]
        | [string, string, string, string, string, string]
        | [string, string, string, string, string, string, string]
        | [string, string, string, string, string, string, string, string]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ];
    },
    {
      key: "entry" | "exit" | "sizing";
      /**
       * @maxItems 20
       */
      evidence:
        | []
        | [string]
        | [string, string]
        | [string, string, string]
        | [string, string, string, string]
        | [string, string, string, string, string]
        | [string, string, string, string, string, string]
        | [string, string, string, string, string, string, string]
        | [string, string, string, string, string, string, string, string]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ];
      /**
       * @maxItems 10
       */
      went_well:
        | []
        | [string]
        | [string, string]
        | [string, string, string]
        | [string, string, string, string]
        | [string, string, string, string, string]
        | [string, string, string, string, string, string]
        | [string, string, string, string, string, string, string]
        | [string, string, string, string, string, string, string, string]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ];
      /**
       * @maxItems 10
       */
      to_improve:
        | []
        | [string]
        | [string, string]
        | [string, string, string]
        | [string, string, string, string]
        | [string, string, string, string, string]
        | [string, string, string, string, string, string]
        | [string, string, string, string, string, string, string]
        | [string, string, string, string, string, string, string, string]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ];
      /**
       * @maxItems 10
       */
      check_next:
        | []
        | [string]
        | [string, string]
        | [string, string, string]
        | [string, string, string, string]
        | [string, string, string, string, string]
        | [string, string, string, string, string, string]
        | [string, string, string, string, string, string, string]
        | [string, string, string, string, string, string, string, string]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ];
    },
    {
      key: "entry" | "exit" | "sizing";
      /**
       * @maxItems 20
       */
      evidence:
        | []
        | [string]
        | [string, string]
        | [string, string, string]
        | [string, string, string, string]
        | [string, string, string, string, string]
        | [string, string, string, string, string, string]
        | [string, string, string, string, string, string, string]
        | [string, string, string, string, string, string, string, string]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ];
      /**
       * @maxItems 10
       */
      went_well:
        | []
        | [string]
        | [string, string]
        | [string, string, string]
        | [string, string, string, string]
        | [string, string, string, string, string]
        | [string, string, string, string, string, string]
        | [string, string, string, string, string, string, string]
        | [string, string, string, string, string, string, string, string]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ];
      /**
       * @maxItems 10
       */
      to_improve:
        | []
        | [string]
        | [string, string]
        | [string, string, string]
        | [string, string, string, string]
        | [string, string, string, string, string]
        | [string, string, string, string, string, string]
        | [string, string, string, string, string, string, string]
        | [string, string, string, string, string, string, string, string]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ];
      /**
       * @maxItems 10
       */
      check_next:
        | []
        | [string]
        | [string, string]
        | [string, string, string]
        | [string, string, string, string]
        | [string, string, string, string, string]
        | [string, string, string, string, string, string]
        | [string, string, string, string, string, string, string]
        | [string, string, string, string, string, string, string, string]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ];
    },
  ];
  uncertainty: string;
  usage: {
    input_tokens: number;
    output_tokens: number;
  };
  /**
   * @maxItems 3
   */
  images:
    | []
    | [
        {
          kind: "entry" | "exit" | "context";
          sha256: string;
          bytes: number;
        },
      ]
    | [
        {
          kind: "entry" | "exit" | "context";
          sha256: string;
          bytes: number;
        },
        {
          kind: "entry" | "exit" | "context";
          sha256: string;
          bytes: number;
        },
      ]
    | [
        {
          kind: "entry" | "exit" | "context";
          sha256: string;
          bytes: number;
        },
        {
          kind: "entry" | "exit" | "context";
          sha256: string;
          bytes: number;
        },
        {
          kind: "entry" | "exit" | "context";
          sha256: string;
          bytes: number;
        },
      ];
}
export interface ReviewTradeReportList {
  kind: "review_trade_report_list";
  schema_version: SchemaVersion;
  trade_id: string;
  reports: ReviewTradeReport[];
}
export interface ReviewConversation {
  kind: "review_conversation";
  schema_version: SchemaVersion;
  conversation_id: Identifier | null;
  report_id: Identifier;
  model: Identifier | null;
  status: "idle" | "running" | "needs_images" | "failed";
  error: string | null;
  events: {
    type: "question" | "answer" | "request" | "error";
    at_utc: UtcTimestamp;
    text?: string;
    model?: string | null;
    tool?: string;
    input?: {
      [k: string]: unknown;
    };
    summary?: string;
    error?: boolean;
    hindsight?: boolean;
  }[];
  pending_images: {
    kind: "tool";
    timeframe: string;
    title: string;
    cutoff_utc: UtcTimestamp;
    /**
     * @minItems 1
     */
    bars: [PriceBar, ...PriceBar[]];
    markers: {
      time_utc: UtcTimestamp;
      side: Side;
      quantity: NonNegativeDecimalString;
      price: NonNegativeDecimalString;
    }[];
    tool_use_id: string;
  }[];
  usage: {
    input_tokens: number;
    output_tokens: number;
    cache_read_tokens: number;
    cache_write_tokens: number;
  };
}
export interface ReviewPrinciples {
  kind: "review_principles";
  schema_version: SchemaVersion;
  current: {
    version: number;
    created_at_utc: UtcTimestamp;
    items: ReviewPrincipleItem[];
    source_text: string;
  } | null;
  versions: {
    version: number;
    created_at_utc: UtcTimestamp;
    item_count: number;
  }[];
}
export interface ReviewPrincipleItem {
  item_id: string;
  scope: string;
  kind:
    | "stop_loss_pct"
    | "take_profit_pct"
    | "max_position_pct"
    | "no_entry_first_minutes"
    | "max_gap_chase_pct"
    | "max_trades_per_day"
    | "text";
  value: NonNegativeDecimalString | null;
  text: string;
}
export interface ReviewPrincipleDraft {
  kind: "review_principle_draft";
  schema_version: SchemaVersion;
  items: {
    scope: string;
    kind: string;
    value: string | null;
    text: string;
  }[];
  notes: string;
  model: string;
}
export interface ReviewPrincipleCheck {
  kind: "review_principle_check";
  schema_version: SchemaVersion;
  trade_id: string;
  version: number | null;
  after_the_fact: boolean;
  results: ReviewPrincipleResult[];
}
export interface ReviewWhatIf {
  kind: "review_what_if";
  schema_version: SchemaVersion;
  trade_id: string;
  principles: ReviewWhatIfPart | null;
  strategy: ReviewWhatIfPart | null;
}
export interface ReviewStrategySuggestions {
  kind: "review_strategy_suggestions";
  schema_version: SchemaVersion;
  trade_id: string;
  suggestions: {
    strategy_id: Identifier;
    name: string;
    timeframes: ("5m" | "1d")[];
  }[];
}
export interface ReviewCheckStatus {
  kind: "review_check_status";
  schema_version: SchemaVersion;
  auto_from_date: string;
  queued: number;
  running: boolean;
  done: number;
  failed: number;
  last_error: string | null;
}
export interface ReviewPeriod {
  kind: "review_period";
  schema_version: SchemaVersion;
  review_id: Identifier;
  created_at_utc: UtcTimestamp;
  from_date: string;
  to_date: string;
  previous_from_date: string;
  previous_to_date: string;
  filters: {
    ledger: "manual" | "imported" | "broker";
    account_ref: string | null;
    strategy_id: string | null;
  };
  principles_version: number | null;
  sections: {
    currency: "USD" | "KRW";
    summary: ReviewPeriodSummary;
    previous_summary: ReviewPeriodSummary;
    principles: {
      checked: number;
      unchecked: number;
      items: {
        item_id: string;
        text: string;
        kind: string;
        broken: number;
        kept: number;
        other: number;
      }[];
      broken_trades: number;
      broken_net_pnl: DecimalString;
      kept_trades: number;
      kept_net_pnl: DecimalString;
    };
    what_if: {
      hindsight: true;
      computed: number;
      missing: number;
      gross_pnl: DecimalString;
      actual_gross_pnl: DecimalString;
      difference: DecimalString;
    };
    groups: {
      tag: {
        key: string;
        trades: number;
        win_rate: NonNegativeDecimalString | null;
        net_pnl: DecimalString;
        average_net: DecimalString;
      }[];
      ticker: {
        key: string;
        trades: number;
        win_rate: NonNegativeDecimalString | null;
        net_pnl: DecimalString;
        average_net: DecimalString;
      }[];
      time_of_day: {
        key: string;
        trades: number;
        win_rate: NonNegativeDecimalString | null;
        net_pnl: DecimalString;
        average_net: DecimalString;
      }[];
      weekday: {
        key: string;
        trades: number;
        win_rate: NonNegativeDecimalString | null;
        net_pnl: DecimalString;
        average_net: DecimalString;
      }[];
      holding: {
        key: string;
        trades: number;
        win_rate: NonNegativeDecimalString | null;
        net_pnl: DecimalString;
        average_net: DecimalString;
      }[];
      size: {
        key: string;
        trades: number;
        win_rate: NonNegativeDecimalString | null;
        net_pnl: DecimalString;
        average_net: DecimalString;
      }[];
    };
    curve: {
      closed_on: string;
      closed_at_utc: UtcTimestamp | null;
      cumulative: DecimalString;
    }[];
    daily: {
      date: string;
      trades: number;
      net_pnl: DecimalString;
    }[];
  }[];
}
export interface ReviewPeriodSummary {
  trades: number;
  wins: number;
  losses: number;
  win_rate: NonNegativeDecimalString | null;
  net_pnl: DecimalString;
  gross_pnl: DecimalString;
  fees: NonNegativeDecimalString;
  average_win: DecimalString | null;
  average_loss: DecimalString | null;
  profit_factor: NonNegativeDecimalString | null;
  expectancy: DecimalString | null;
  max_drawdown: NonNegativeDecimalString;
  longest_losing_streak: number;
  largest_loss_share: NonNegativeDecimalString | null;
}
export interface ReviewPeriodList {
  kind: "review_period_list";
  schema_version: SchemaVersion;
  reviews: {
    review_id: Identifier;
    created_at_utc: UtcTimestamp;
    from_date: string;
    to_date: string;
    filters: {
      ledger: "manual" | "imported" | "broker";
      account_ref: string | null;
      strategy_id: string | null;
    };
    totals: {
      currency: "USD" | "KRW";
      trades: number;
      net_pnl: DecimalString;
    }[];
  }[];
}
export interface ReviewPeriodCommentary {
  kind: "review_period_commentary";
  schema_version: SchemaVersion;
  review_id: Identifier;
  model: Identifier;
  language: "en" | "ko";
  created_at_utc: UtcTimestamp;
  summary: string;
  /**
   * @maxItems 10
   */
  repeated_mistakes:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
  /**
   * @maxItems 10
   */
  went_well:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
  /**
   * @maxItems 10
   */
  focus_next:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
  /**
   * @maxItems 10
   */
  principle_suggestions:
    | []
    | [
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
      ]
    | [
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
      ]
    | [
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
      ]
    | [
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
      ]
    | [
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
      ]
    | [
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
      ]
    | [
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
      ]
    | [
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
      ]
    | [
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
      ]
    | [
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
        {
          action: "add" | "change" | "remove";
          item_id: string | null;
          scope: string;
          kind:
            | "stop_loss_pct"
            | "take_profit_pct"
            | "max_position_pct"
            | "no_entry_first_minutes"
            | "max_gap_chase_pct"
            | "max_trades_per_day"
            | "text";
          value: string | null;
          text: string;
          reason: string;
        },
      ];
  uncertainty: string;
  usage: {
    input_tokens: number;
    output_tokens: number;
  };
}
export interface ReviewPeriodCommentaryList {
  kind: "review_period_commentary_list";
  schema_version: SchemaVersion;
  review_id: Identifier;
  commentaries: ReviewPeriodCommentary[];
}
export interface ReviewPeriodPayload {
  kind: "review_period_payload";
  schema_version: SchemaVersion;
  review_id: Identifier;
  payload: {
    [k: string]: unknown;
  };
}
export interface IndicatorConversation {
  kind: "indicator_conversation";
  schema_version: SchemaVersion;
  conversation_id: Identifier;
  model: Identifier;
  status: "idle" | "running" | "needs_run" | "stopped" | "failed";
  error: string | null;
  events: {
    type: "question" | "answer" | "code" | "run" | "stopped" | "error";
    at_utc: UtcTimestamp;
    text?: string;
    model?: string | null;
    tool_use_id?: string;
    code?: string;
    ok?: boolean;
    effort?: "medium" | "high";
    has_image?: boolean;
    origin?: "saved" | "tradingview" | "builtin";
  }[];
  pending_run: {
    tool_use_id: string;
    code: string;
  } | null;
  runs: number;
  max_runs: number;
  usage: {
    input_tokens: number;
    output_tokens: number;
    cache_read_tokens: number;
    cache_write_tokens: number;
  };
}
export interface IndicatorAssistantSettings {
  kind: "indicator_assistant_settings";
  schema_version: SchemaVersion;
  model: "claude-sonnet-5-5" | "claude-opus-5-5" | "claude-haiku-5-5";
  retry_model: "claude-sonnet-5-5" | "claude-opus-5-5" | "claude-haiku-5-5";
  models: ("claude-sonnet-5-5" | "claude-opus-5-5" | "claude-haiku-5-5")[];
}
export interface StrategyConversation {
  kind: "strategy_conversation";
  schema_version: SchemaVersion;
  conversation_id: Identifier;
  model: Identifier;
  status: "idle" | "running" | "needs_run" | "stopped" | "failed";
  error: string | null;
  events: {
    type:
      | "question"
      | "answer"
      | "code"
      | "run"
      | "stopped"
      | "error"
      | "conversion"
      | "comparison"
      | "conversion_saved";
    at_utc: UtcTimestamp;
    text?: string;
    model?: string | null;
    tool_use_id?: string;
    code?: string;
    ok?: boolean;
    effort?: "medium" | "high";
    origin?: "saved" | "tradingview";
    results?: StrategyResults;
    diagnostic?: boolean;
    conversion?: StrategyConversion;
    comparison?: StrategyComparison;
    strategy_id?: string;
    strategy_version?: number;
  }[];
  pending_run: {
    tool_use_id: string;
    code: string;
    diagnostic?: boolean;
  } | null;
  runs: number;
  max_runs: number;
  usage: {
    input_tokens: number;
    output_tokens: number;
    cache_read_tokens: number;
    cache_write_tokens: number;
  };
}
export interface StrategyResults {
  symbol: string;
  timeframe: string;
  bars: number;
  from_utc: string;
  to_utc: string;
  version: number | null;
  currency: string;
  initial_capital: string;
  net_profit: string;
  net_profit_percent: string;
  gross_profit: string;
  gross_loss: string;
  max_drawdown: string;
  commission: string;
  profit_factor: string | null;
  win_rate: string | null;
  closed_trades: number;
  win_trades: number;
  loss_trades: number;
  assumed_fills: number;
  skipped_orders: number;
  open_position: {
    size: string;
    average_price: string;
    open_profit: string;
  } | null;
  /**
   * @maxItems 50
   */
  trades: {
    direction: "long" | "short";
    qty: string;
    entry_time_utc: string;
    entry_price: string;
    exit_time_utc: string | null;
    exit_price: string | null;
    profit: string;
    assumed: boolean;
  }[];
  prices?: {
    splits_adjusted: boolean | null;
    dividends_adjusted: boolean | null;
  };
  concentration: {
    days_with_trades: number;
    /**
     * @maxItems 3
     */
    top_days:
      | []
      | [
          {
            date: string;
            trades: number;
          },
        ]
      | [
          {
            date: string;
            trades: number;
          },
          {
            date: string;
            trades: number;
          },
        ]
      | [
          {
            date: string;
            trades: number;
          },
          {
            date: string;
            trades: number;
          },
          {
            date: string;
            trades: number;
          },
        ];
    top3_share_percent: string;
  };
}
export interface StrategyConversion {
  definition: {
    type: "rules";
    [k: string]: unknown;
  } | null;
  mapping: {
    index: number;
    condition: string;
    status: "mapped" | "unconvertible";
    rule_paths: string[];
    reason: string;
  }[];
  problems: string[];
  notes: string;
  complete: boolean;
  save_open: boolean;
  code_sha256: string;
}
export interface StrategyComparison {
  code_sha256: string;
  definition_sha256: string;
  bars_sha256: string;
  bars: number;
  engine_version: string;
  fill_model_version: string;
  time_zone: string;
  initial_capital: number;
  fee_rate: number;
  fee_per_order: number;
  slippage_bps: number;
  pine_trades: number;
  rule_trades: number;
  pine_net: number;
  rule_net: number;
  entry_match: number;
  blocks: ("trades_gap" | "net_gap" | "entry_match" | "too_few_trades")[];
}
/**
 * ADR 0048: the Kiwoom US conditions SIW is connected to, as saved in 영웅문Global when read. They are made and edited there; `seq` is Kiwoom's number at that moment and changes when a condition is added above it.
 */
export interface BrokerConditionList {
  kind: "broker_condition_list";
  schema_version: SchemaVersion;
  broker: "kiwoom";
  market: "US";
  source_id: Identifier;
  /**
   * When this API received the reply.
   */
  fetched_at_utc: string;
  /**
   * @maxItems 1000
   */
  conditions: {
    seq: string;
    name: string;
  }[];
  /**
   * Connected condition names that are not saved in 영웅문Global now.
   *
   * @maxItems 50
   */
  missing: string[];
}
/**
 * ADR 0048: one run of a saved Kiwoom US condition. A point-in-time read like a quote: not stored, not bars, not evidence, and never used by replay, backtests or agents.
 */
export interface BrokerConditionResult {
  kind: "broker_condition_result";
  schema_version: SchemaVersion;
  broker: "kiwoom";
  market: "US";
  source_id: Identifier;
  /**
   * When this API received the reply.
   */
  fetched_at_utc: string;
  /**
   * `seq` is Kiwoom's number at the time of the run, looked up by name.
   */
  condition: {
    seq: string;
    name: string;
  };
  /**
   * False when the page limit was reached with more rows left.
   */
  complete: boolean;
  /**
   * @maxItems 5000
   */
  rows: {
    symbol: string;
    name: string;
    /**
     * Kiwoom's stex_tp (ND, NY, NA). Not a venue: NY also covers NYSE Arca.
     */
    kiwoom_exchange: string;
    sector: null | string;
    /**
     * The app's own listing for the ticker; null when the lookup does not know it (not chartable).
     */
    listing: null | {
      instrument: InstrumentRef;
      source_id: Identifier;
      dataset_revision: Identifier;
      session_dates: string[];
    };
    /**
     * Kiwoom's 현재가, as reported; the time it refers to is not documented.
     */
    last: string;
    /**
     * Kiwoom's 전일대비, signed, as reported; the time it refers to is not documented.
     */
    change: string;
    /**
     * Kiwoom's 등락률, percent, as reported; the time it refers to is not documented.
     */
    change_percent: string;
    /**
     * Kiwoom's 누적거래량, as reported; the time it refers to is not documented.
     */
    volume: string;
    /**
     * Kiwoom's 시가, as reported; the time it refers to is not documented.
     */
    open: string;
    /**
     * Kiwoom's 고가, as reported; the time it refers to is not documented.
     */
    high: string;
    /**
     * Kiwoom's 저가, as reported; the time it refers to is not documented.
     */
    low: string;
  }[];
}
/**
 * ADR 0052 S1: a US session's screening candidates — symbols the realtime condition record (ADR 0051) listed or added before the cutoff, plus symbols the user added — with the latest result of each check. ADR 0055 (U0) adds the record's gaps, how each entry time is known, and how often a symbol entered and how long it stayed. Not an order, not a plan approval.
 */
export interface ScreeningCandidates {
  kind: "screening_candidates";
  schema_version: SchemaVersion;
  /**
   * New York session date.
   */
  session_date: string;
  /**
   * Only events SIW received before this time count.
   */
  cutoff_utc: string;
  /**
   * 12:00 New York time of the session date: selection mostly ends by then (ADR 0054).
   */
  selection_noon_utc: string;
  condition_name: string;
  /**
   * False when there is no condition record at all.
   */
  recorded: boolean;
  /**
   * ADR 0059 §2: which machine's condition record was read. One file per session, never merged: this Mac's own (`local`) or a read-only copy pulled from the mini PC (`pulled`). A copy is read only up to its snapshot; the rest of the window is a `not_pulled` gap.
   */
  record_source: {
    origin: "local" | "pulled" | null;
    device: string | null;
    /**
     * When the source was backed up on its machine; null for this Mac's own file.
     */
    snapshot_at_utc: null | UtcTimestamp;
    pulled_at_utc: null | UtcTimestamp;
    /**
     * How long before this response the copy was made.
     */
    age_seconds: number | null;
    /**
     * When the read was cut at the copy's snapshot: whether the source machine was recording (a watch open) when the copy was made. `watch_coverage.open_now` is then false, since this Mac cannot know the present. Null when the copy did not cut the read.
     */
    recording_at_snapshot: boolean | null;
    /**
     * Other files that also hold this session's record; they were not read.
     *
     * @maxItems 50
     */
    also_recorded_in: {
      origin: "local" | "pulled";
      device: string;
    }[];
  };
  /**
   * How much of the session window the record covers, so a gap is not read as a quiet list.
   */
  watch_coverage: {
    watches: number;
    interrupted: number;
    first_started_utc: null | UtcTimestamp;
    last_heard_utc: null | UtcTimestamp;
    open_now: boolean;
    /**
     * Stretches of the window before the cutoff that no watch covered (pauses over 5 s). A symbol could enter or leave there unseen; this is not a quiet market.
     *
     * @maxItems 500
     */
    gaps: {
      from_utc: UtcTimestamp;
      to_utc: UtcTimestamp;
      reason:
        | "before_first_watch"
        | "between_watches"
        | "not_recording"
        | "no_record"
        | "not_pulled";
      /**
       * Why the watch before the gap ended (renewed, stopped, interrupted, unclosed, an error).
       */
      previous_end: string | null;
    }[];
  };
  /**
   * @maxItems 2000
   */
  candidates: {
    symbol: string;
    /**
     * @minItems 1
     */
    sources: ["condition" | "manual", ...("condition" | "manual")[]];
    /**
     * When SIW first received it in this session (condition), or when the user added it.
     */
    first_seen_utc: string;
    /**
     * In the condition's list when the last watch before the cutoff last heard; null for manual-only.
     */
    in_list: boolean | null;
    kiwoom_exchange: string | null;
    /**
     * The app's own listing for the ticker; null when the lookup does not know it (not chartable).
     */
    listing: null | {
      instrument: InstrumentRef;
      source_id: Identifier;
      dataset_revision: Identifier;
      session_dates: string[];
    };
    checks: {
      entry?: {
        check_id: number;
        status: string;
        created_at_utc: UtcTimestamp;
      };
      news?: {
        check_id: number;
        status: string;
        created_at_utc: UtcTimestamp;
      };
      off_exchange?: {
        check_id: number;
        status: string;
        created_at_utc: UtcTimestamp;
      };
      dilution?: {
        check_id: number;
        status: string;
        created_at_utc: UtcTimestamp;
        /**
         * True when the check is incomplete only because the analyzer ran on rules alone (the sole reason is llm_disabled, which llm=false always adds). The panel shows it as "rules only" instead of "partial". Any other reason keeps it false (mondash -353).
         */
        rules_only_incomplete?: boolean;
      };
      off_exchange_structure?: {
        check_id: number;
        status: string;
        created_at_utc: UtcTimestamp;
      };
      momentum?: {
        check_id: number;
        status: string;
        created_at_utc: UtcTimestamp;
        summary?: {
          price: null | string;
          change_percent: null | string;
          dollar_volume_estimate: null | string;
          entry_time_known: boolean;
        };
      };
    };
    /**
     * enter_event: an enter event, so first_seen_utc is the entry time as SIW received it. The list values: first seen in a watch's opening list, so it entered at an unknown time after entered_after_utc. manual: added by the user.
     */
    first_seen_how:
      | "enter_event"
      | "first_list"
      | "list_after_gap"
      | "list_on_renewal"
      | "manual";
    /**
     * Earliest time the entry could have happened when it is not known; null otherwise.
     */
    entered_after_utc: null | UtcTimestamp;
    /**
     * Enter events before the cutoff (opening lists not counted). Many in a short time is a symbol flickering at the condition's threshold.
     */
    enter_count: number | null;
    /**
     * Time in the condition's list within covered stretches before the cutoff.
     */
    seconds_in_list: number | null;
    stage2?: ScreeningStage2;
    stage4?: ScreeningStage4;
  }[];
}
/**
 * Stage 2 material impact (ADR 0057 §2, U-b) from the latest news check's conclusions. Inference (rules plus the news service's LLM reading), not verified fact; not a trade instruction.
 */
export interface ScreeningStage2 {
  label: string;
  version: string;
  rules: string;
  /**
   * excluded_today: a low-impact material; the day's trading leaves the symbol out (stage 3 does not watch it).
   */
  outcome: "passed" | "excluded_today";
  material:
    "rationale" | "no_rationale" | "low_impact" | "none" | "unconfirmed";
  /**
   * For stages 5-6; null when excluded.
   */
  strategy: "normal" | "conservative" | null;
  reason: string;
  conclusions: null | {
    version: string | null;
    material: string | null;
    filter: string | null;
    rationale: string | null;
  };
  /**
   * @maxItems 20
   */
  articles:
    | []
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ]
    | [
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
        {
          source_id: string | null;
          record_id: string | null;
          headline: string | null;
          published_at_utc: string | null;
          categories: string[];
          filter: string | null;
          filter_basis: string | null;
          filter_reasons: string[];
          rationale: string | null;
          rationale_basis: string | null;
          nir_record_id: string | null;
          nir_state: string | null;
          nir_inherited_from: null | {
            source_id: string | null;
            record_id: string | null;
          };
        },
      ];
  news_check_id: number | null;
  news_status: string | null;
  news_cutoff_utc: string | null;
}
/**
 * ADR 0057 §4 (U-c): stage 4 information for one candidate — the dilution analyzer's supply prices (rules only), off-exchange volume peaks and short interest (no source yet). Facts only: nothing is excluded and no price zone is made here (stage 5). Each part keeps its own cutoff; with as_of, checks made after it are left out.
 */
export interface ScreeningStage4 {
  label: string;
  version: string;
  rules: string;
  /**
   * stage2_excluded: not run (excluded for today in stage 2). not_started: nothing yet. waiting: a part missing or still pending. done: both parts settled (ok, incomplete, no_data, unsupported or error).
   */
  state: "stage2_excluded" | "not_started" | "waiting" | "done";
  as_of_utc: null | UtcTimestamp;
  stage2_outcome: "passed" | "excluded_today" | null;
  dilution: null | {
    check_id: number;
    status: string;
    cutoff_utc: UtcTimestamp;
    created_at_utc: UtcTimestamp;
    /**
     * stage4_auto: started by the stage 4 runner (during the session once stage 2 passed, or by the post-close sweep over every candidate); user: run from the panel (its result is reused, not run again).
     */
    requested_by: "stage4_auto" | "user";
    analysis_as_of: string;
    /**
     * Supply prices per security as check C keeps them (price, price_range, floor, conditions, status per value; null = unknown).
     *
     * @maxItems 200
     */
    securities: {
      [k: string]: unknown;
    }[];
    /**
     * @maxItems 200
     */
    capacity: {
      [k: string]: unknown;
    }[];
    /**
     * @maxItems 200
     */
    shelves: {
      [k: string]: unknown;
    }[];
    /**
     * @maxItems 50
     */
    incomplete_reasons: string[];
    /**
     * True when the check is incomplete only because of llm_disabled (rules-only runs always carry it, ADR 0057 stage 4). The panel shows "rules only" instead of "partial"; any other reason keeps it false (mondash -353).
     */
    rules_only_incomplete: boolean;
    reason: string | null;
  };
  off_exchange: null | {
    check_id: number;
    status: string;
    cutoff_utc: UtcTimestamp;
    created_at_utc: UtcTimestamp;
    /**
     * stage4_auto: started by the stage 4 runner (during the session once stage 2 passed, or by the post-close sweep over every candidate); user: run from the panel (its result is reused, not run again).
     */
    requested_by: "stage4_auto" | "user";
    data_until_utc: null | UtcTimestamp;
    reference_price: null | NonNegativeDecimalString;
    reference_time_utc: null | UtcTimestamp;
    off_exchange_share_pct: null | NonNegativeDecimalString;
    sessions_used: number;
    /**
     * @maxItems 50
     */
    levels: {
      price_low: NonNegativeDecimalString;
      price_high: NonNegativeDecimalString;
      volume: NonNegativeDecimalString;
      share_pct: NonNegativeDecimalString;
      /**
       * Where the bin sits against reference_price. A candidate support/resistance zone, never a forecast.
       */
      side: "above" | "below" | "at";
    }[];
    reason: string | null;
  };
  /**
   * Short interest has no source yet (ADR 0057 §4, ADR 0054 §3): stage 4 goes on without it.
   */
  short_interest: {
    available: false;
    reason: "no_source";
    note: string;
  };
  /**
   * @maxItems 10
   */
  notes:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
}
/**
 * 대시보드 451: US sessions with a screening record, newest first — a condition watch (ADR 0051) in this Mac's record or a pulled copy (ADR 0059 §2) overlapping the session window, a symbol the user added, or a stored check. No session after latest_session_date (today's, or the latest before today, in New York). Lists days only; each day is read with GET /v1/screening/candidates?session_date=. Not an order.
 */
export interface ScreeningSessions {
  kind: "screening_sessions";
  schema_version: SchemaVersion;
  condition_name: string;
  latest_session_date: string | null;
  created_at_utc: UtcTimestamp;
  /**
   * @maxItems 500
   */
  sessions: {
    session_date: string;
    /**
     * @minItems 1
     * @maxItems 3
     */
    sources:
      | ["condition" | "manual" | "checks"]
      | ["condition" | "manual" | "checks", "condition" | "manual" | "checks"]
      | [
          "condition" | "manual" | "checks",
          "condition" | "manual" | "checks",
          "condition" | "manual" | "checks",
        ];
    /**
     * 디자인-siw-cand-1: condition and added symbols of the day, each once, read like GET /v1/screening/candidates at min(now, post_close). Absent when the day's record could not be read.
     */
    candidate_count?: number;
    /**
     * Candidates whose stage 2 verdict (ADR 0057 §2) is passed; a candidate without a news check passes as unconfirmed, as in the panel. null when the day has no news check.
     */
    stage2_pass_count?: number | null;
    /**
     * Condition record gaps longer than 120 seconds (the designed one-minute wait before the first watch and reconnects of a few seconds are left out).
     */
    gap_count?: number;
  }[];
}
/**
 * 일봉 시세 유지 구간(2026-12-04 사용자 정의, ADR 0057): D0 is a session in which the condition (ADR 0051) added the symbol during regular hours (09:30-16:00 New York); hold_line (시세 유지선) = min(low of the session before D0, low of D0); the window holds while each later session's regular close is >= hold_line and ends on the first close below it. Re-entries while holding continue the window. Read from the condition record and final daily bars only. Not an order.
 */
export interface SurgeHoldWindows {
  kind: "surge_hold_windows";
  schema_version: SchemaVersion;
  definition: {
    version: string;
    rule: string;
    condition_name: string;
    d0: string;
    hold_line: string;
    held: string;
    calendar_id: string;
    calendar_version: string;
  };
  from_date: string;
  to_date: string;
  judged_through: string;
  generated_at_utc: UtcTimestamp;
  /**
   * @maxItems 130
   */
  sessions: {
    session_date: string;
    record: string | null;
    regular_entries: number;
    ambiguous: {
      symbol: string;
      seen_at_utc: UtcTimestamp;
      entered_after_utc: UtcTimestamp;
    }[];
    gaps: {
      from_utc: UtcTimestamp;
      to_utc: UtcTimestamp;
      reason: "no_record" | "between_watches" | "not_recording" | "not_pulled";
    }[];
  }[];
  windows: {
    symbol: string;
    instrument_id: string;
    d0: string;
    first_entry_utc: UtcTimestamp;
    first_entry_kst: string;
    first_entry_how: "enter_event" | "list_regular";
    previous_session: string;
    low_previous: DecimalString | null;
    low_d0: DecimalString | null;
    hold_line: DecimalString | null;
    status: "holding" | "ended" | "no_bars";
    end_date: string | null;
    held_days: number;
    current_offset: number | null;
    reentries: string[];
    days: {
      session_date: string;
      offset: number;
      close: DecimalString | null;
      held: boolean | null;
    }[];
    note: string | null;
    /**
     * 숏 커버링 창(2026-12-04 사용자 결정): 5 trading days from the latest new window high (that day is day 1), restarted by each new high, ended with the hold window. day: which day of the 5 it is now (null once expired). ends_on: the planned last day (active, expired) or the hold window's end (ended_with_window). Null without levels.
     */
    short_cover: null | {
      start: string;
      day: number | null;
      status: "active" | "expired" | "ended_with_window";
      ends_on: string;
      new_highs: string[];
    };
  }[];
  summary: {
    d0_count: number;
    holding: number;
    ended: number;
    no_bars: number;
  };
  unknown_symbols: string[];
  bar_failures: {
    symbol: string;
    error: string;
    message: string;
  }[];
}
/**
 * 시세 유지선(hold_line)·피보나치 되돌림(2026-12-04 사용자 결정, ADR 0057): one symbol's surge hold windows (as in surge_hold_windows) with, for each session from D0 to the window's last day, the hold line, the running highest high from D0 and the retracement prices high - ratio × (high - hold_line). A session's levels use no later bar. For the daily chart overlay and backtest operands. Not an order.
 */
export interface SurgeHoldSeries {
  kind: "surge_hold_series";
  schema_version: SchemaVersion;
  symbol: string;
  instrument_id: string;
  definition_version: string;
  /**
   * @minItems 1
   * @maxItems 20
   */
  fib_ratios:
    | [DecimalString]
    | [DecimalString, DecimalString]
    | [DecimalString, DecimalString, DecimalString]
    | [DecimalString, DecimalString, DecimalString, DecimalString]
    | [
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
      ]
    | [
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
      ]
    | [
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
      ]
    | [
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
      ]
    | [
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
      ]
    | [
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
      ]
    | [
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
      ]
    | [
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
      ]
    | [
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
      ]
    | [
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
      ]
    | [
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
      ]
    | [
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
      ]
    | [
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
      ]
    | [
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
      ]
    | [
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
      ]
    | [
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
        DecimalString,
      ];
  from_date: string;
  to_date: string;
  judged_through: string;
  generated_at_utc: UtcTimestamp;
  record_gaps: {
    session_date: string;
    from_utc: UtcTimestamp;
    to_utc: UtcTimestamp;
    reason: "no_record" | "between_watches" | "not_recording" | "not_pulled";
  }[];
  windows: {
    symbol: string;
    instrument_id: string;
    d0: string;
    first_entry_utc: UtcTimestamp;
    first_entry_kst: string;
    first_entry_how: "enter_event" | "list_regular";
    previous_session: string;
    low_previous: DecimalString | null;
    low_d0: DecimalString | null;
    hold_line: DecimalString | null;
    status: "holding" | "ended" | "no_bars";
    end_date: string | null;
    held_days: number;
    current_offset: number | null;
    reentries: string[];
    days: {
      session_date: string;
      offset: number;
      close: DecimalString | null;
      held: boolean | null;
    }[];
    note: string | null;
    levels: {
      session_date: string;
      hold_line: DecimalString;
      high: DecimalString;
      /**
       * @minItems 1
       * @maxItems 20
       */
      fib:
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ]
        | [
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
            {
              ratio: DecimalString;
              price: DecimalString;
            },
          ];
      cover_start: string | null;
      cover_day: number | null;
    }[];
    /**
     * 숏 커버링 창(2026-12-04 사용자 결정): 5 trading days from the latest new window high (that day is day 1), restarted by each new high, ended with the hold window. day: which day of the 5 it is now (null once expired). ends_on: the planned last day (active, expired) or the hold window's end (ended_with_window). Null without levels.
     */
    short_cover: null | {
      start: string;
      day: number | null;
      status: "active" | "expired" | "ended_with_window";
      ends_on: string;
      new_highs: string[];
    };
  }[];
}
/**
 * ADR 0052: one stored check of one candidate. `result` depends on `check`; for `entry` it holds the last closed daily bar, the bars used and every simple condition with the values it compared. Stored results are only added, never changed.
 */
export interface ScreeningCheck {
  kind: "screening_check";
  schema_version: SchemaVersion;
  check_id: number;
  check:
    | "entry"
    | "news"
    | "off_exchange"
    | "dilution"
    | "off_exchange_structure"
    | "momentum";
  session_date: string;
  symbol: string;
  instrument_id: Identifier;
  cutoff_utc: UtcTimestamp;
  created_at_utc: UtcTimestamp;
  /**
   * Run after the session ended: stored data, not what was live at the cutoff.
   */
  after_the_fact: boolean;
  /**
   * passed/failed: check A. material/no_material: check B. ok/incomplete: checks C, D and the off-exchange structure (ADR 0053); pending: C, D and the structure while their input is still being read. The rest: any check. The momentum check (ADR 0055): ok, incomplete (minutes may still arrive), no_data, error.
   */
  status:
    | "passed"
    | "failed"
    | "material"
    | "no_material"
    | "ok"
    | "incomplete"
    | "unsupported"
    | "no_data"
    | "error"
    | "pending";
  strategy?: null | {
    strategy_id: Identifier;
    name: string;
    version: number;
    definition_sha256: string;
  };
  result: {
    [k: string]: unknown;
  };
  versions: {
    [k: string]: string;
  };
  /**
   * @maxItems 200
   */
  warnings: string[];
  sources: {
    [k: string]: unknown;
  };
}
/**
 * ADR 0057 §3 (U-a): every candidate's stage 3 realtime flow state at the newest closed 1m bar, rebuilt from bars on each request (not stored). `result` holds the state (eligible, excluded, warming_up, unknown, halted), the liquidity and volatility windows with each minute, the state changes through the session, the halt spans used and the rules. States only: excluded blocks new buys and keeps resting orders; nothing here places or cancels an order.
 */
export interface ScreeningFlowWatch {
  kind: "screening_flow_watch";
  schema_version: SchemaVersion;
  /**
   * New York session date.
   */
  session_date: string;
  created_at_utc: UtcTimestamp;
  /**
   * Judged after the session ended: final bars, not what was live.
   */
  after_the_fact: boolean;
  versions: {
    [k: string]: string;
  };
  /**
   * @maxItems 500
   */
  candidates: {
    symbol: string;
    instrument_id: null | Identifier;
    /**
     * incomplete: a window holds a minute the account cannot see yet. stage2_excluded: excluded for the day at stage 2; not watched.
     */
    status: "ok" | "incomplete" | "unsupported" | "error" | "stage2_excluded";
    result: {
      state?: "eligible" | "excluded" | "warming_up" | "unknown" | "halted";
      stage2?: "passed" | "failed" | "not_judged" | "not_implemented";
      new_buys_allowed?: boolean;
      resting_orders?: "keep";
      stage2_detail?: null | ScreeningStage2;
      [k: string]: unknown;
    };
    /**
     * @maxItems 50
     */
    warnings: string[];
    sources: {
      [k: string]: unknown;
    };
  }[];
}
/**
 * ADR 0057 §6: one candidate's buy/sell script for one session and one revision: the stage 5 price levels fitted into the fixed frames (stage 2 normal/conservative x pullback/breakout x intraday/multi-day). A plan for the stage 7 runner (paper); it places no order. A changed script is a new revision pointing at the previous one.
 */
export interface ScreeningScript {
  kind: "screening_script";
  schema_version: SchemaVersion;
  label: string;
  version: string;
  rules: string;
  /**
   * session:symbol:rN, unique per revision.
   */
  script_id: string;
  revision: number;
  /**
   * The revision this one replaces; earlier revisions are kept, never overwritten.
   */
  previous_script_id: string | null;
  revision_reason: "initial" | "levels_changed" | "user_set";
  /**
   * Hash of what the runner acts on (strategy, new buys, policy, entries without notes). No new revision is made while it is unchanged.
   */
  fingerprint: string;
  symbol: string;
  instrument_id: null | Identifier;
  market: "us";
  /**
   * New York session date.
   */
  session_date: string;
  as_of_utc: UtcTimestamp;
  created_at_utc: UtcTimestamp;
  strategy: "normal" | "conservative";
  sources: {
    stage5: {
      version: string;
      rules: string;
      as_of_utc: UtcTimestamp;
      price: null | NonNegativeDecimalString;
      price_bar_utc: null | UtcTimestamp;
    };
    stage4: {
      dilution_check_id: number | null;
      dilution_state: string | null;
      off_exchange_check_id: number | null;
      off_exchange_state: string | null;
    };
    stage3: {
      state:
        "eligible" | "excluded" | "warming_up" | "unknown" | "halted" | null;
      as_of_utc: null | UtcTimestamp;
      rules: string | null;
      /**
       * False when missing, not judged yet, or judged after as_of (future data).
       */
      used: boolean;
    };
  };
  /**
   * Whether the runner may place new buys from this script now (stage 3 eligible). False keeps resting buys and positions.
   */
  new_buys: {
    allowed: boolean;
    reason: string | null;
  };
  policy: {
    on_stage3_exclusion: "keep_resting_no_new_buys";
    entries_cancel_each_other: false;
    entry_expiry: {
      minutes_after_placed: 60;
      regular_close_et: "16:00";
      rule: "earlier_of";
      /**
       * A correction (new revision) does not restart the clock (ADR 0057 -320).
       */
      clock_from: "first_placed";
    };
    /**
     * The runner watches the stop and sends a limit sell (no STOP orders on the paper server).
     */
    stop_execution: "watched_limit";
    /**
     * The breakout limit is trigger.price x (1 + offset_pct/100); the runner rounds it to a valid tick (2026-12-03 user decision Q1).
     */
    breakout_limit: {
      from: "trigger_price";
      offset_pct: NonNegativeDecimalString;
      tick_rounding: "runner";
    };
    /**
     * When a new revision turns an entry to none, the runner cancels its unfilled buy and keeps a filled position (2026-12-03 user decision Q3).
     */
    on_revision_entry_none: "cancel_unfilled_keep_filled";
    /**
     * A bar that opens under the stop or the trailing line sells with a limit at that bar's open x (1 - below_pct/100); the runner rounds it to a valid tick (2026-12-03 user decision Q2).
     */
    gap_down_exit: {
      when: "opens_below_stop_or_trailing";
      limit_from: "bar_open";
      below_pct: NonNegativeDecimalString;
      tick_rounding: "runner";
    };
    trailing: {
      from_high_pct: "8";
      starts: "after_first_target";
      replaces_stop: true;
      /**
       * The trailing high moves on regular-session final 1m bar highs only (ADR 0044 decision 3, same as the backtest).
       */
      high_source: "regular_final_1m_high";
    };
    holding: {
      /**
       * At the intraday exit time a position that took its first profit carries over as multi-day; one that did not is sold in full.
       */
      choice: "by_first_target_at_exit_time";
      multi_day_max_trading_days: 5;
      /**
       * The intraday exit time (also the 5th day's) is the runner's setting, a broker fact; changing it makes no new revision.
       */
      exit_time_from: "runner_setting";
      adr_default_exit_time_et: string;
      /**
       * False until dashboard 316 confirms the paper server takes orders at that time.
       */
      exit_time_verified_in_paper: boolean;
      verification_ref: string;
    };
  };
  entries: {
    pullback: {
      /**
       * session:symbol:entry, the same across revisions: the runner derives its order intent id from it so a correction continues the same order.
       */
      entry_id: string;
      /**
       * ready: the runner may place it (when new_buys.allowed). none: no price or zero shares; reason_code says which.
       */
      state: "ready" | "none";
      reason_code: "no_price" | "zero_shares" | null;
      reason: string | null;
      /**
       * rest_now: a limit buy placed now (pullback). on_trigger: the runner watches trigger.price and then sends the limit (breakout; not a STOP order, the Kiwoom paper server refuses STOP with RC4065).
       */
      placement: "rest_now" | "on_trigger";
      order_type: "limit";
      /**
       * Pullback: the stage 5 buy price. Breakout: trigger.price + policy.breakout_limit.offset_pct, not tick-rounded (the runner rounds).
       */
      limit_price: null | NonNegativeDecimalString;
      trigger: null | {
        price: NonNegativeDecimalString;
        condition: "price_at_or_above";
        /**
         * The runner watches final 1m bars (it has no trade feed): when a bar's high reaches the trigger it sends the limit on its next loop.
         */
        watch_source: "final_1m_bar_high";
      };
      quantity: null | {
        shares: number;
        budget_usd: NonNegativeDecimalString;
        cost_usd: NonNegativeDecimalString;
      };
      basis: null | {
        rule:
          | "nearest_peak_below_plus_2_ticks"
          | "nearest_pressure_above_plus_2_ticks"
          | "day_high_plus_2_ticks"
          | "user_set";
        price: null | NonNegativeDecimalString;
        source: "off_exchange" | "dilution" | "day_high" | "user";
        [k: string]: unknown;
      };
      stop: null | {
        price: NonNegativeDecimalString;
        rule: "basis_x_0.92" | "buy_minus_7pct";
        basis_price: null | NonNegativeDecimalString;
        /**
         * After the first take-profit the trailing replaces this stop.
         */
        active: "until_first_target";
      };
      first_target: null | {
        price: NonNegativeDecimalString;
        gain_pct: NonNegativeDecimalString;
        sell_pct: NonNegativeDecimalString;
        rule: string;
        /**
         * Shares sold at the first target: filled shares x sell_pct, rounded down, at least 1.
         */
        rounding: "floor_min_1";
        planned_sell_shares: number;
        planned_trailing_shares: number;
        /**
         * price is a reference from the planned limit.
         */
        price_from: "planned_limit";
        /**
         * The runner sets the first target at the average fill price x (1 + gain_pct/100).
         */
        recompute_from: "average_fill_price";
      };
      frame_ids: null | {
        intraday: string;
        multi_day: string;
      };
      /**
       * @maxItems 20
       */
      notes:
        | []
        | [string]
        | [string, string]
        | [string, string, string]
        | [string, string, string, string]
        | [string, string, string, string, string]
        | [string, string, string, string, string, string]
        | [string, string, string, string, string, string, string]
        | [string, string, string, string, string, string, string, string]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ];
    };
    breakout: {
      /**
       * session:symbol:entry, the same across revisions: the runner derives its order intent id from it so a correction continues the same order.
       */
      entry_id: string;
      /**
       * ready: the runner may place it (when new_buys.allowed). none: no price or zero shares; reason_code says which.
       */
      state: "ready" | "none";
      reason_code: "no_price" | "zero_shares" | null;
      reason: string | null;
      /**
       * rest_now: a limit buy placed now (pullback). on_trigger: the runner watches trigger.price and then sends the limit (breakout; not a STOP order, the Kiwoom paper server refuses STOP with RC4065).
       */
      placement: "rest_now" | "on_trigger";
      order_type: "limit";
      /**
       * Pullback: the stage 5 buy price. Breakout: trigger.price + policy.breakout_limit.offset_pct, not tick-rounded (the runner rounds).
       */
      limit_price: null | NonNegativeDecimalString;
      trigger: null | {
        price: NonNegativeDecimalString;
        condition: "price_at_or_above";
        /**
         * The runner watches final 1m bars (it has no trade feed): when a bar's high reaches the trigger it sends the limit on its next loop.
         */
        watch_source: "final_1m_bar_high";
      };
      quantity: null | {
        shares: number;
        budget_usd: NonNegativeDecimalString;
        cost_usd: NonNegativeDecimalString;
      };
      basis: null | {
        rule:
          | "nearest_peak_below_plus_2_ticks"
          | "nearest_pressure_above_plus_2_ticks"
          | "day_high_plus_2_ticks"
          | "user_set";
        price: null | NonNegativeDecimalString;
        source: "off_exchange" | "dilution" | "day_high" | "user";
        [k: string]: unknown;
      };
      stop: null | {
        price: NonNegativeDecimalString;
        rule: "basis_x_0.92" | "buy_minus_7pct";
        basis_price: null | NonNegativeDecimalString;
        /**
         * After the first take-profit the trailing replaces this stop.
         */
        active: "until_first_target";
      };
      first_target: null | {
        price: NonNegativeDecimalString;
        gain_pct: NonNegativeDecimalString;
        sell_pct: NonNegativeDecimalString;
        rule: string;
        /**
         * Shares sold at the first target: filled shares x sell_pct, rounded down, at least 1.
         */
        rounding: "floor_min_1";
        planned_sell_shares: number;
        planned_trailing_shares: number;
        /**
         * price is a reference from the planned limit.
         */
        price_from: "planned_limit";
        /**
         * The runner sets the first target at the average fill price x (1 + gain_pct/100).
         */
        recompute_from: "average_fill_price";
      };
      frame_ids: null | {
        intraday: string;
        multi_day: string;
      };
      /**
       * @maxItems 20
       */
      notes:
        | []
        | [string]
        | [string, string]
        | [string, string, string]
        | [string, string, string, string]
        | [string, string, string, string, string]
        | [string, string, string, string, string, string]
        | [string, string, string, string, string, string, string]
        | [string, string, string, string, string, string, string, string]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ]
        | [
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
            string,
          ];
    };
  };
  /**
   * @maxItems 20
   */
  notes:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
}
/**
 * ADR 0057 §5: one candidate's stage 5 price levels at the newest closed minute (or as_of), from its session 1m bars ending by then, its stage 4 checks made by then and its stage 2 strategy. Proposals only, not stored; no order is placed.
 */
export interface ScreeningLevels {
  kind: "screening_levels";
  schema_version: SchemaVersion;
  symbol: string;
  instrument_id: null | Identifier;
  /**
   * New York session date.
   */
  session_date: string;
  as_of_utc: UtcTimestamp;
  created_at_utc: UtcTimestamp;
  /**
   * ok: levels made. unsupported: not in the symbol list. stage2_excluded: excluded for the day at stage 2. no_strategy: stage 2 gave no strategy. error: bars could not be read.
   */
  status: "ok" | "unsupported" | "stage2_excluded" | "no_strategy" | "error";
  reason: string | null;
  stage2: {
    outcome: string | null;
    material: string | null;
    strategy: "normal" | "conservative" | null;
  };
  stage4: {
    state: string | null;
    dilution_check_id: number | null;
    off_exchange_check_id: number | null;
  };
  levels: null | {
    version: string;
    rules: string;
    as_of_utc: UtcTimestamp;
    /**
     * New York session date.
     */
    session_date: string;
    strategy: "normal" | "conservative";
    market: {
      price: null | NonNegativeDecimalString;
      price_bar_utc: null | UtcTimestamp;
      day_high: null | NonNegativeDecimalString;
      bars_used: number;
      bars_after_as_of_ignored: number;
      [k: string]: unknown;
    };
    /**
     * @maxItems 500
     */
    pressure_above: {
      [k: string]: unknown;
    }[];
    /**
     * @maxItems 500
     */
    supports_below: {
      [k: string]: unknown;
    }[];
    sources: {
      dilution: {
        [k: string]: unknown;
      };
      off_exchange: {
        [k: string]: unknown;
      };
      [k: string]: unknown;
    };
    frames: {
      pullback: {
        state: "set" | "none";
        reason: string | null;
        buy: {
          [k: string]: unknown;
        } | null;
        /**
         * @maxItems 20
         */
        notes:
          | []
          | [string]
          | [string, string]
          | [string, string, string]
          | [string, string, string, string]
          | [string, string, string, string, string]
          | [string, string, string, string, string, string]
          | [string, string, string, string, string, string, string]
          | [string, string, string, string, string, string, string, string]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ];
        [k: string]: unknown;
      };
      breakout: {
        state: "set" | "none";
        reason: string | null;
        buy: {
          [k: string]: unknown;
        } | null;
        /**
         * @maxItems 20
         */
        notes:
          | []
          | [string]
          | [string, string]
          | [string, string, string]
          | [string, string, string, string]
          | [string, string, string, string, string]
          | [string, string, string, string, string, string]
          | [string, string, string, string, string, string, string]
          | [string, string, string, string, string, string, string, string]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ]
          | [
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
              string,
            ];
        [k: string]: unknown;
      };
    };
    /**
     * @maxItems 20
     */
    notes:
      | []
      | [string]
      | [string, string]
      | [string, string, string]
      | [string, string, string, string]
      | [string, string, string, string, string]
      | [string, string, string, string, string, string]
      | [string, string, string, string, string, string, string]
      | [string, string, string, string, string, string, string, string]
      | [string, string, string, string, string, string, string, string, string]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ]
      | [
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
          string,
        ];
    [k: string]: unknown;
  };
}
/**
 * ADR 0057 §6: stage 6 scripts of a session. GET /v1/screening/script gives each candidate's newest revision; /v1/screening/script/revisions every revision of one symbol, oldest first. Revisions are only added, never overwritten.
 */
export interface ScreeningScriptList {
  kind: "screening_scripts";
  schema_version: SchemaVersion;
  /**
   * New York session date.
   */
  session_date: string;
  created_at_utc: UtcTimestamp;
  /**
   * True when the scripts were rebuilt at the newest closed minute before answering (during the session); a changed script was stored as a new revision.
   */
  refreshed: boolean;
  symbol: null | string;
  /**
   * @maxItems 2000
   */
  scripts: ScreeningScript[];
  /**
   * @maxItems 500
   */
  skipped: {
    symbol: string;
    status: "unsupported" | "stage2_excluded" | "no_strategy" | "error";
    reason: string;
  }[];
}
/**
 * Rule candidates inferred from one ledger's trades (ADR 0064 §4). Script only; explanatory_only below min_entries.
 */
export interface RuleCandidatesResponse {
  kind: "rule_candidates_response";
  schema_version: SchemaVersion;
  created_at_utc: string;
  selection: RuleCandidateSelection;
  inference_version: string;
  timeframe: "1d" | "5m";
  snapshot: "previous_session_close" | "last_bar_before_order";
  entries: number;
  min_entries: number;
  explanatory_only: boolean;
  fit_until: string | null;
  features: {
    key: string;
    label: string;
    status: "used" | "excluded";
    reason: string | null;
  }[];
  skipped: {
    instrument_id: string;
    reason: string;
  }[];
  exit: {
    closed_trades: number;
    take_profit_pct: string | null;
    stop_loss_pct: string | null;
    median_holding_days: string | null;
  };
  candidates: {
    label: string;
    /**
     * @minItems 1
     */
    conditions: [RuleCandidateCondition, ...RuleCandidateCondition[]];
    fit_score: string;
    definition: {
      type: "rules";
      entry: {
        [k: string]: unknown;
      };
      [k: string]: unknown;
    };
    fit: RuleCandidateMetrics;
    check: RuleCandidateMetrics | null;
  }[];
  left_out?: {
    reason: string;
    count: number;
  }[];
  bar_sources?: string[];
  /**
   * 5m only: regular-session bars, or extended hours too (backtests run on regular-session bars).
   */
  session_scope?: "regular" | "extended";
}
export interface RuleCandidateSelection {
  ledger: "manual" | "imported" | "broker";
  account_ref: string | null;
  from_date: string | null;
  to_date: string | null;
  instrument_ids: string[] | null;
  trade_count: number;
  trade_ids: string[];
}
export interface RuleCandidateCondition {
  feature: string;
  op: "gte" | "lte";
  threshold: string;
  label: string;
}
export interface RuleCandidateMetrics {
  entries: number;
  caught: number;
  recall: string | null;
  control_days: number;
  control_fired: number;
  control_rate: string | null;
}
/**
 * Where a strategy saved from trade rule candidates came from (ADR 0064 §4).
 */
export interface RuleCandidateProvenance {
  kind: "rule_candidate_provenance";
  schema_version: SchemaVersion;
  strategy_id: string;
  strategy_version: number;
  saved_at_utc: string;
  source: "own_trades";
  inference_version: string;
  selection: RuleCandidateSelection;
  entries: number;
  fit_until: string | null;
  candidate: {
    label: string;
    conditions: RuleCandidateCondition[];
    fit: RuleCandidateMetrics;
    check: RuleCandidateMetrics | null;
  };
}
/**
 * How many bar requests a rule-candidate run would make (ADR 0064 §4); nothing is fetched.
 */
export interface RuleCandidatesEstimate {
  kind: "rule_candidates_estimate";
  schema_version: SchemaVersion;
  timeframe: "1d" | "5m";
  account_ref: string | null;
  trade_count: number;
  instrument_count: number;
  bar_requests: number;
  max_bar_requests: number | null;
  timed_long_trades: number;
  untimed_long_trades: number;
}
