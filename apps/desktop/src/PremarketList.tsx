import { useEffect, useState } from "react";

import { useI18n } from "./i18n";
import { Notice } from "./PanelParts";
import type {
  PremarketHit,
  PremarketScan,
  ScreeningApi,
} from "./screening-api";

/** The scan runs once a minute in the premarket; the list is read as often. */
const PREMARKET_REFRESH_MS = 60_000;

interface PremarketListProps {
  api: ScreeningApi;
  /** The session shown by the candidates panel; today's when not given. */
  sessionDate?: string;
  /** A past session is only read: no adding, one read. */
  readOnly?: boolean;
  /** Symbols already in the candidates list (condition record or added by hand). */
  listed: ReadonlySet<string>;
  /** Adds a symbol to the candidates by hand, as the add field does. */
  onAdd?: (symbol: string) => void;
}

type Translate = ReturnType<typeof useI18n>["t"];

function newYorkTime(utc: string | null | undefined): string {
  if (!utc) return "—";
  return new Date(utc).toLocaleTimeString("en-GB", {
    timeZone: "America/New_York",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function percentText(value: string | null | undefined): string {
  if (value === null || value === undefined) return "?";
  return value.startsWith("-") ? `${value}%` : `+${value}%`;
}

function countText(value: string | null | undefined): string {
  const number = value === null || value === undefined ? NaN : Number(value);
  if (!Number.isFinite(number)) return "?";
  if (number >= 1e9) return `${(number / 1e9).toFixed(1)}B`;
  if (number >= 1e6) return `${(number / 1e6).toFixed(1)}M`;
  if (number >= 1e3) return `${(number / 1e3).toFixed(1)}K`;
  return number.toFixed(0);
}

/** Marks a reader must see on a hit; none is hidden (요청 #sel-condition-716 §2). */
function marks(
  t: Translate,
  hit: PremarketHit,
): { text: string; title: string }[] {
  const found: { text: string; title: string }[] = [];
  const cap = hit.market_cap ?? null;
  if (cap?.within_limit === false) {
    found.push({
      text: t("premarket.mark.capOver"),
      title: t("premarket.mark.capOverTitle", { usd: countText(cap.usd) }),
    });
  } else if (
    !cap ||
    cap.within_limit === null ||
    cap.within_limit === undefined
  ) {
    found.push({
      text: t("premarket.mark.capUnknown"),
      title: cap?.reason ?? t("premarket.mark.capUnknownTitle"),
    });
  }
  if (hit.possible_split) {
    found.push({
      text: t("premarket.mark.split"),
      title: t("premarket.mark.splitTitle"),
    });
  }
  if (!hit.in_last_scan) {
    found.push({
      text: t("premarket.mark.notInLast"),
      title: t("premarket.mark.notInLastTitle"),
    });
  }
  if (hit.found_after_the_fact) {
    found.push({
      text: t("premarket.mark.afterTheFact"),
      title: t("premarket.mark.afterTheFactTitle"),
    });
  }
  return found;
}

/** What the scans say, so "not scanned" and "failed" never read as zero hits. */
function scanState(t: Translate, scan: PremarketScan): string {
  if (scan.scans === 0) return t("premarket.state.notScanned");
  const good = scan.last_good_scan;
  if (good === null) {
    return t("premarket.state.allFailed", { failed: scan.failed_scans });
  }
  const at = newYorkTime(good.cutoff_utc);
  const base =
    scan.hits.length === 0
      ? t("premarket.state.none", { at })
      : t("premarket.state.some", { count: scan.hits.length, at });
  const after = good.after_the_fact
    ? ` · ${t("premarket.state.afterTheFact")}`
    : "";
  return `${base}${after}`;
}

/**
 * Alpaca premarket surge list (ADR 0071): a separate list under the candidates, with its
 * source and warnings shown. Not merged with Kiwoom's condition record, and no check runs
 * on it by itself; a symbol can be added to the candidates by hand.
 */
export function PremarketList({
  api,
  sessionDate,
  readOnly = false,
  listed,
  onAdd,
}: PremarketListProps) {
  const { t } = useI18n();
  const [scan, setScan] = useState<PremarketScan | null>(null);
  const [loadError, setLoadError] = useState<unknown>(null);
  const [open, setOpen] = useState(true);

  useEffect(() => {
    const read = api.premarket?.bind(api);
    if (!read) return;
    let current = true;
    let loaded = false;
    const load = () =>
      read(sessionDate)
        .then((found) => {
          if (!current) return;
          loaded = true;
          setScan(found);
          setLoadError(null);
        })
        .catch((reason: unknown) => {
          if (current && !loaded) setLoadError(reason);
        });
    void load();
    const timer = readOnly
      ? null
      : setInterval(() => void load(), PREMARKET_REFRESH_MS);
    return () => {
      current = false;
      if (timer !== null) clearInterval(timer);
    };
  }, [api, sessionDate, readOnly]);

  if (!api.premarket) return null;

  const lastFailed =
    scan !== null &&
    scan.last_scan !== null &&
    scan.last_scan.status === "error" &&
    scan.last_good_scan !== null;

  return (
    <section className="premarket-list" aria-label={t("premarket.title")}>
      <div className="premarket-head">
        <button
          type="button"
          className="secondary"
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          {open ? "▾" : "▸"} {t("premarket.title")}
        </button>
        <span className="chip" title={scan?.rules_version}>
          {t("premarket.source", { source: scan?.source_id ?? "alpaca-sip" })}
        </span>
        {scan ? (
          <span className="workspace-note">{scanState(t, scan)}</span>
        ) : null}
      </div>
      {open ? (
        <>
          {loadError ? (
            <Notice tone="fail" role="alert">
              {t("premarket.loadFailed", {
                error:
                  loadError instanceof Error
                    ? loadError.message
                    : String(loadError),
              })}
            </Notice>
          ) : null}
          {scan === null && !loadError ? (
            <p className="workspace-note">{t("premarket.loading")}</p>
          ) : null}
          {scan ? (
            <>
              <ul className="premarket-warnings">
                {scan.warnings.map((warning) => (
                  <li key={warning}>{warning}</li>
                ))}
                <li>{t("premarket.noChecks")}</li>
              </ul>
              {scan.last_good_scan === null &&
              scan.last_scan?.status === "error" ? (
                <Notice tone="fail">
                  {t("premarket.failed", {
                    error: scan.last_scan.error ?? "?",
                    at: newYorkTime(scan.last_scan.finished_at_utc),
                  })}
                </Notice>
              ) : null}
              {lastFailed ? (
                <Notice tone="caution">
                  {t("premarket.lastFailed", {
                    error: scan.last_scan?.error ?? "?",
                    failed: scan.failed_scans,
                  })}
                </Notice>
              ) : null}
              {scan.hits.length > 0 ? (
                <table className="quote-trades research-table">
                  <thead>
                    <tr>
                      <th>{t("premarket.col.symbol")}</th>
                      <th title={t("premarket.col.passedTitle")}>
                        {t("premarket.col.passed")}
                      </th>
                      <th title={t("premarket.col.foundTitle")}>
                        {t("premarket.col.found")}
                      </th>
                      <th>{t("premarket.col.atPass")}</th>
                      <th>{t("premarket.col.latest")}</th>
                      <th>{t("premarket.col.marks")}</th>
                      {readOnly ? null : (
                        <th aria-label={t("premarket.col.add")} />
                      )}
                    </tr>
                  </thead>
                  <tbody>
                    {scan.hits.map((hit) => (
                      <tr key={hit.symbol}>
                        <td>
                          <strong>{hit.symbol}</strong>
                        </td>
                        <td title={hit.first_pass_utc}>
                          {newYorkTime(hit.first_pass_utc)}
                          <span
                            className="workspace-note"
                            title={t("premarket.rulesTitle")}
                          >
                            {" "}
                            {[
                              ...hit.at_first_pass.rise,
                              ...hit.at_first_pass.above,
                            ].join("")}
                          </span>
                        </td>
                        <td title={hit.first_found_at_utc}>
                          {newYorkTime(hit.first_found_at_utc)}
                        </td>
                        <td>
                          ${hit.at_first_pass.price}{" "}
                          {percentText(hit.at_first_pass.change_percent)} ·{" "}
                          {countText(hit.at_first_pass.volume)}
                        </td>
                        <td
                          title={t("premarket.latestTitle", {
                            at: newYorkTime(hit.latest.bar_end_utc),
                          })}
                        >
                          ${hit.latest.price}{" "}
                          {percentText(hit.latest.change_percent)}
                          {hit.latest.passing
                            ? ""
                            : ` · ${t("premarket.notPassing")}`}
                        </td>
                        <td>
                          {marks(t, hit).map((mark) => (
                            <span
                              key={mark.text}
                              className="chip"
                              title={mark.title}
                            >
                              {mark.text}
                            </span>
                          ))}
                        </td>
                        {readOnly ? null : (
                          <td>
                            {listed.has(hit.symbol) ? (
                              <span className="workspace-note">
                                {t("premarket.listed")}
                              </span>
                            ) : (
                              <button
                                type="button"
                                className="secondary"
                                disabled={!onAdd}
                                onClick={() => onAdd?.(hit.symbol)}
                              >
                                {t("premarket.add")}
                              </button>
                            )}
                          </td>
                        )}
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : null}
            </>
          ) : null}
        </>
      ) : null}
    </section>
  );
}
