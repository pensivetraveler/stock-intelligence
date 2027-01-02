import type {
  ScreeningCandidates,
  ScreeningCheck,
  ScreeningFlowWatch,
  ScreeningSessions,
} from "@siw/contracts/types";

import { callForKind, type ApiTarget } from "./market-api";

/**
 * The Alpaca premarket scan of one session (ADR 0071): Alpaca SIP 1m bars read again with
 * the condition's rules, kept apart from Kiwoom's condition record. No contract schema yet;
 * the shape follows `services/screening/premarket_scan.py`.
 */
export interface PremarketScan {
  kind: "premarket_scan";
  session_date: string;
  source_id: string;
  rules_version: string;
  warnings: string[];
  scans: number;
  failed_scans: number;
  last_scan: PremarketScanRun | null;
  last_good_scan: PremarketScanRun | null;
  hits: PremarketHit[];
}

export interface PremarketScanRun {
  cutoff_utc: string;
  started_at_utc: string;
  finished_at_utc: string;
  after_the_fact: boolean;
  rules_version: string;
  status: "ok" | "error";
  error: string | null;
  symbols_asked: number | null;
  symbols_with_bars: number | null;
}

export interface PremarketHit {
  symbol: string;
  instrument_id?: string;
  first_pass_utc: string;
  first_found_at_utc: string;
  found_after_the_fact: boolean;
  in_last_scan: boolean;
  at_first_pass: {
    price: string;
    change_percent: string | null;
    volume: string;
    rise: string[];
    above: string[];
  };
  latest: {
    bar_end_utc: string;
    price: string;
    change_percent: string | null;
    open: string;
    high: string;
    low: string;
    volume: string;
    passing: boolean;
  };
  previous_close: string | null;
  possible_split: boolean;
  market_cap?: {
    usd: string | null;
    within_limit: boolean | null;
    reason?: string;
  } | null;
}

/**
 * Daily candidate screening (ADR 0052): today's candidates from the condition record
 * plus added tickers, and the news, dilution, off-exchange and structure checks. Results are stored on the API; nothing here
 * places an order or approves a plan.
 */
export interface ScreeningApi {
  /** `asOf` (UTC) cuts the condition record earlier than now, such as at noon. */
  candidates(sessionDate?: string, asOf?: string): Promise<ScreeningCandidates>;
  /**
   * Sessions with a record (condition record, added symbol or stored check), newest
   * first, none after today's (대시보드 451).
   */
  sessions?(limit?: number): Promise<ScreeningSessions>;
  addCandidate(
    symbol: string,
    sessionDate?: string,
  ): Promise<ScreeningCandidates>;
  /** The market before a symbol entered the condition list (ADR 0055). */
  runMomentumCheck(
    symbol: string,
    sessionDate?: string,
  ): Promise<ScreeningCheck>;
  /** Check C: rules-only unless `llm` (kept for the few candidates the user picks). */
  runDilutionCheck(
    symbol: string,
    llm: boolean,
    sessionDate?: string,
  ): Promise<ScreeningCheck>;
  /** Check B: catalyst categories from the news-analysis service (ADR 0052 §3). */
  runNewsCheck(symbol: string, sessionDate?: string): Promise<ScreeningCheck>;
  /** A waiting news check looked at again (the news service has its own route). */
  refreshNewsCheck(checkId: number): Promise<ScreeningCheck>;
  /** Check D: off-exchange (TRF-reported) volume by price. */
  /** Check D; closed sessions come from the shared cache, posting again shows progress. */
  runOffExchangeCheck(
    symbol: string,
    sessionDate?: string,
    sessions?: number,
  ): Promise<ScreeningCheck>;
  /** Off-exchange price structure (ADR 0053); posting again shows progress. */
  runStructureCheck(
    symbol: string,
    sessionDate?: string,
  ): Promise<ScreeningCheck>;
  /** A waiting dilution check looked at again; a new result when there is one. */
  refreshCheck(checkId: number): Promise<ScreeningCheck>;
  check(checkId: number): Promise<ScreeningCheck>;
  /**
   * Stage 3 realtime flow (ADR 0057 §3): every candidate's state at the newest closed
   * minute, rebuilt from 1m bars on each call. States only; nothing orders.
   */
  flow?(sessionDate?: string): Promise<ScreeningFlowWatch>;
  /** The Alpaca premarket list of a session (ADR 0071), apart from the candidates. */
  premarket?(sessionDate?: string): Promise<PremarketScan>;
}

export function createScreeningApi(
  baseUrl: string,
  fetcher: typeof fetch = fetch,
  timeoutMs = 60_000,
): ScreeningApi {
  const target: ApiTarget = { baseUrl, fetcher, timeoutMs };
  const dated = (sessionDate?: string) =>
    sessionDate ? { session_date: sessionDate } : {};
  return {
    candidates(sessionDate, asOf) {
      const params = new URLSearchParams();
      if (sessionDate) params.set("session_date", sessionDate);
      if (asOf) params.set("as_of", asOf);
      const text = params.toString();
      const query = text ? `?${text}` : "";
      return callForKind<ScreeningCandidates>(
        target,
        `/v1/screening/candidates${query}`,
        "screening_candidates",
      );
    },
    sessions(limit) {
      const query = limit === undefined ? "" : `?limit=${limit}`;
      return callForKind<ScreeningSessions>(
        target,
        `/v1/screening/sessions${query}`,
        "screening_sessions",
      );
    },
    addCandidate(symbol, sessionDate) {
      return callForKind<ScreeningCandidates>(
        target,
        "/v1/screening/candidates",
        "screening_candidates",
        { method: "POST", body: { symbol, ...dated(sessionDate) } },
      );
    },
    premarket(sessionDate) {
      const query = sessionDate ? `?session_date=${sessionDate}` : "";
      return callForKind<PremarketScan>(
        target,
        `/v1/screening/premarket${query}`,
        "premarket_scan",
      );
    },
    flow(sessionDate) {
      const query = sessionDate ? `?session_date=${sessionDate}` : "";
      return callForKind<ScreeningFlowWatch>(
        target,
        `/v1/screening/flow${query}`,
        "screening_flow_watch",
      );
    },
    runMomentumCheck(symbol, sessionDate) {
      return callForKind<ScreeningCheck>(
        target,
        "/v1/screening/checks/momentum",
        "screening_check",
        { method: "POST", body: { symbol, ...dated(sessionDate) } },
      );
    },
    runDilutionCheck(symbol, llm, sessionDate) {
      return callForKind<ScreeningCheck>(
        target,
        "/v1/screening/checks/dilution",
        "screening_check",
        { method: "POST", body: { symbol, llm, ...dated(sessionDate) } },
      );
    },
    runNewsCheck(symbol, sessionDate) {
      return callForKind<ScreeningCheck>(
        target,
        "/v1/screening/checks/news",
        "screening_check",
        { method: "POST", body: { symbol, ...dated(sessionDate) } },
      );
    },
    refreshNewsCheck(checkId) {
      return callForKind<ScreeningCheck>(
        target,
        `/v1/screening/checks/news/${checkId}/refresh`,
        "screening_check",
        { method: "POST" },
      );
    },
    runOffExchangeCheck(symbol, sessionDate, sessions) {
      return callForKind<ScreeningCheck>(
        target,
        "/v1/screening/checks/off_exchange",
        "screening_check",
        {
          method: "POST",
          body: {
            symbol,
            ...dated(sessionDate),
            ...(sessions === undefined ? {} : { sessions }),
          },
        },
      );
    },
    runStructureCheck(symbol, sessionDate) {
      return callForKind<ScreeningCheck>(
        target,
        "/v1/screening/checks/off_exchange_structure",
        "screening_check",
        { method: "POST", body: { symbol, ...dated(sessionDate) } },
      );
    },
    refreshCheck(checkId) {
      return callForKind<ScreeningCheck>(
        target,
        `/v1/screening/checks/${checkId}/refresh`,
        "screening_check",
        { method: "POST" },
      );
    },
    check(checkId) {
      return callForKind<ScreeningCheck>(
        target,
        `/v1/screening/checks/${checkId}`,
        "screening_check",
      );
    },
  };
}
