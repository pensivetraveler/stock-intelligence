import type {
  RuleCandidatesEstimate,
  RuleCandidatesResponse,
} from "@siw/contracts/types";
import { useState } from "react";

import { useI18n } from "./i18n";
import { Notice } from "./PanelParts";
import type {
  ReviewApi,
  ReviewLedger,
  RuleCandidatesRequest,
  RuleCandidateSaved,
} from "./review-api";

type Metrics = RuleCandidatesResponse["candidates"][number]["fit"];

const LEDGERS: ReviewLedger[] = ["broker", "imported", "manual"];

function percent(value: string | null): string {
  return value === null ? "—" : `${(Number(value) * 100).toFixed(0)}%`;
}

/**
 * Rule candidates from one ledger's trades (ADR 0064 §4, stage 2). A script builds
 * them from the daily bars that had closed before each entry; no LLM. Below the
 * minimum sample the result is explanatory only and cannot be saved.
 */
export function RuleCandidatesPanel({ api }: { api: ReviewApi }) {
  const { t } = useI18n();
  const [ledger, setLedger] = useState<ReviewLedger>("broker");
  const [account, setAccount] = useState("");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const [symbols, setSymbols] = useState("");
  const [timeframe, setTimeframe] = useState<"1d" | "5m">("1d");
  const [extended, setExtended] = useState(false);
  const [estimate, setEstimate] = useState<RuleCandidatesEstimate | null>(null);
  const [result, setResult] = useState<RuleCandidatesResponse | null>(null);
  const [asked, setAsked] = useState<RuleCandidatesRequest | null>(null);
  const [names, setNames] = useState<Record<number, string>>({});
  const [saved, setSaved] = useState<RuleCandidateSaved | null>(null);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  const fail = (error: unknown) =>
    setProblem(
      error instanceof Error ? error.message : t("common.requestFailed"),
    );

  const request = (): RuleCandidatesRequest => ({
    ledger,
    timeframe,
    ...(timeframe === "5m" && extended ? { extendedHours: true } : {}),
    ...(account.trim() ? { accountRef: account.trim() } : {}),
    ...(fromDate ? { fromDate } : {}),
    ...(toDate ? { toDate } : {}),
    ...(symbols.trim()
      ? {
          instrumentIds: symbols
            .split(",")
            .map((item) => item.trim())
            .filter(Boolean),
        }
      : {}),
  });

  const count = () => {
    setBusy(true);
    setProblem(null);
    api
      .ruleCandidatesEstimate(request())
      .then(setEstimate)
      .catch(fail)
      .finally(() => setBusy(false));
  };

  const infer = () => {
    const asking = request();
    setBusy(true);
    setProblem(null);
    setSaved(null);
    api
      .ruleCandidates(asking)
      .then((response) => {
        setResult(response);
        setAsked(asking);
        setNames({});
      })
      .catch(fail)
      .finally(() => setBusy(false));
  };

  const save = (index: number, fallback: string) => {
    if (!asked) return;
    setBusy(true);
    setProblem(null);
    api
      .saveRuleCandidate({
        ...asked,
        candidateIndex: index,
        name: (names[index] ?? fallback).trim() || fallback,
      })
      .then(setSaved)
      .catch(fail)
      .finally(() => setBusy(false));
  };

  const metrics = (value: Metrics | null) =>
    value
      ? t("rcand.metrics", {
          caught: value.caught,
          entries: value.entries,
          recall: percent(value.recall),
          fired: value.control_fired,
          control: value.control_days,
          rate: percent(value.control_rate),
        })
      : "—";

  return (
    <section className="rv-rule-candidates" aria-label={t("rcand.title")}>
      <p className="workspace-note">{t("rcand.note")}</p>
      <div className="trade-fields">
        <label>
          {t("rv.ledger")}
          <select
            value={ledger}
            onChange={(event) => setLedger(event.target.value as ReviewLedger)}
          >
            {LEDGERS.map((item) => (
              <option key={item} value={item}>
                {t(`rv.ledger.${item}`)}
              </option>
            ))}
          </select>
        </label>
        <label>
          {t("rcand.timeframe")}
          <select
            value={timeframe}
            onChange={(event) => {
              setTimeframe(event.target.value as "1d" | "5m");
              setEstimate(null);
            }}
          >
            <option value="1d">{t("rcand.timeframe.1d")}</option>
            <option value="5m">{t("rcand.timeframe.5m")}</option>
          </select>
        </label>
        {timeframe === "5m" ? (
          <label>
            <input
              type="checkbox"
              checked={extended}
              onChange={(event) => {
                setExtended(event.target.checked);
                setEstimate(null);
              }}
            />
            {t("rcand.extended")}
          </label>
        ) : null}
        <label>
          {t("rcand.account")}
          <input
            value={account}
            maxLength={200}
            onChange={(event) => setAccount(event.target.value)}
          />
        </label>
        <label>
          {t("rcand.from")}
          <input
            type="date"
            value={fromDate}
            onChange={(event) => setFromDate(event.target.value)}
          />
        </label>
        <label>
          {t("rcand.to")}
          <input
            type="date"
            value={toDate}
            onChange={(event) => setToDate(event.target.value)}
          />
        </label>
        <label>
          {t("rcand.instruments")}
          <input
            value={symbols}
            placeholder="us:aapl:xnas:…, kr:005930:…"
            onChange={(event) => setSymbols(event.target.value)}
          />
        </label>
      </div>
      <div className="trade-actions">
        <button type="button" disabled={busy} onClick={count}>
          {t("rcand.estimate")}
        </button>
        <button type="button" disabled={busy} onClick={infer}>
          {t("rcand.infer")}
        </button>
      </div>
      {estimate ? (
        <p className="workspace-note" role="status">
          {t("rcand.estimated", {
            requests: estimate.bar_requests,
            instruments: estimate.instrument_count,
            trades: estimate.trade_count,
          })}
          {estimate.max_bar_requests !== null &&
          estimate.bar_requests > estimate.max_bar_requests
            ? ` ${t("rcand.tooMany", { max: estimate.max_bar_requests })}`
            : ""}
        </p>
      ) : null}
      {problem ? <Notice tone="fail">{problem}</Notice> : null}
      {saved ? (
        <Notice tone="need" role="status">
          {t("rcand.saved", {
            name: saved.strategy.name,
            version: saved.strategy.version,
          })}
        </Notice>
      ) : null}
      {result ? (
        <div className="rc-result">
          <p className="workspace-note" role="status">
            {t("rcand.summary", {
              entries: result.entries,
              trades: result.selection.trade_count,
              account: result.selection.account_ref ?? "—",
            })}{" "}
            {result.fit_until
              ? t("rcand.walkForward", { date: result.fit_until })
              : t("rcand.noWalkForward")}
          </p>
          {result.explanatory_only ? (
            <Notice tone="caution">
              {t("rcand.explanatory", { min: result.min_entries })}
            </Notice>
          ) : null}
          {result.session_scope === "extended" ? (
            <p className="workspace-note">{t("rcand.extendedNote")}</p>
          ) : null}
          {result.left_out?.length ? (
            <p className="workspace-note">
              {t("rcand.leftOut")}{" "}
              {result.left_out
                .map((item) => `${item.reason} ${item.count}`)
                .join("; ")}
            </p>
          ) : null}
          {result.bar_sources?.length ? (
            <p className="workspace-note">
              {t("rcand.sources")} {result.bar_sources.join("; ")}
            </p>
          ) : null}
          {result.skipped.length ? (
            <p className="workspace-note">
              {t("rcand.skipped")}{" "}
              {result.skipped
                .map((item) => `${item.instrument_id}: ${item.reason}`)
                .join("; ")}
            </p>
          ) : null}
          {result.features.some((item) => item.status === "excluded") ? (
            <p className="workspace-note">
              {t("rcand.excluded")}{" "}
              {result.features
                .filter((item) => item.status === "excluded")
                .map((item) => item.label)
                .join(", ")}
            </p>
          ) : null}
          <p className="workspace-note">
            {t("rcand.exit", {
              take: result.exit.take_profit_pct ?? "—",
              stop: result.exit.stop_loss_pct ?? "—",
              closed: result.exit.closed_trades,
            })}
          </p>
          {result.candidates.length === 0 ? (
            <p className="workspace-note">{t("rcand.none")}</p>
          ) : (
            <div className="ledger">
              <table>
                <thead>
                  <tr>
                    <th>{t("rcand.candidate")}</th>
                    <th>{t("rcand.fit")}</th>
                    <th>{t("rcand.check")}</th>
                    <th>{t("rcand.save")}</th>
                  </tr>
                </thead>
                <tbody>
                  {result.candidates.map((candidate, index) => (
                    <tr key={candidate.label}>
                      <td>{candidate.label}</td>
                      <td>{metrics(candidate.fit)}</td>
                      <td>{metrics(candidate.check)}</td>
                      <td>
                        <input
                          aria-label={t("rcand.nameFor", { n: index + 1 })}
                          value={names[index] ?? candidate.label}
                          maxLength={120}
                          onChange={(event) =>
                            setNames({ ...names, [index]: event.target.value })
                          }
                        />
                        <button
                          type="button"
                          disabled={busy || result.explanatory_only}
                          onClick={() => save(index, candidate.label)}
                        >
                          {t("rcand.saveButton")}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      ) : null}
    </section>
  );
}
