import type { ScreeningSessions } from "@siw/contracts/types";
import { useEffect, useState } from "react";

import { CandidatesPanel, type ScreeningOverlay } from "./CandidatesPanel";
import { useI18n } from "./i18n";
import { Notice } from "./PanelParts";
import type { InstrumentListing } from "./market-api";
import type { ScreeningApi } from "./screening-api";

interface CandidateDaysScreenProps {
  api: ScreeningApi;
  onPick: (listing: InstrumentListing) => void;
  onShowLevels?: (overlay: ScreeningOverlay | null) => void;
  overlay?: ScreeningOverlay | null;
  onClose: () => void;
}

function errorText(reason: unknown): string {
  return reason instanceof Error ? reason.message : String(reason);
}

/** Saturday or Sunday, read from the date itself (no time zone involved). */
function weekend(day: string): boolean {
  const [year, month, date] = day.split("-").map(Number);
  const weekday = new Date(Date.UTC(year, month - 1, date)).getUTCDay();
  return weekday === 0 || weekday === 6;
}

/**
 * Candidates by date (대시보드 451): each US session's candidates and checks, apart from
 * the discover panel. Today's session works as the discover panel does; a past session is
 * only read, cut at its post-close by the API, so nothing later is mixed in.
 */
export function CandidateDaysScreen({
  api,
  onPick,
  onShowLevels,
  overlay = null,
  onClose,
}: CandidateDaysScreenProps) {
  const { t } = useI18n();
  const [days, setDays] = useState<ScreeningSessions | null>(null);
  const [loadError, setLoadError] = useState<unknown>(null);
  const [chosen, setChosen] = useState<string | null>(null);
  const [typed, setTyped] = useState("");
  const [typedError, setTypedError] = useState<string | null>(null);

  useEffect(() => {
    const read = api.sessions?.bind(api);
    if (!read) return;
    let current = true;
    read()
      .then((found) => {
        if (!current) return;
        setDays(found);
        setChosen((day) => day ?? found.latest_session_date);
      })
      .catch((reason: unknown) => current && setLoadError(reason));
    return () => {
      current = false;
    };
  }, [api]);

  const latest = days?.latest_session_date ?? null;
  const recorded = days?.sessions ?? [];
  const showTyped = () => {
    if (!typed) return;
    if (weekend(typed)) {
      setTypedError(t("candidateDays.weekend", { date: typed }));
      return;
    }
    if (latest !== null && typed > latest) {
      setTypedError(t("candidateDays.future", { date: typed, latest }));
      return;
    }
    // A US holiday is left to the API, which says the date has no session.
    setTypedError(null);
    setChosen(typed);
  };
  const today = chosen !== null && chosen === latest;

  return (
    <div
      className="modal-backdrop bt-backdrop"
      onPointerDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <section
        className="modal bt-screen cd-screen"
        role="dialog"
        aria-label={t("candidateDays.title")}
      >
        <header className="modal-head">
          <h2>{t("candidateDays.title")}</h2>
          <span className="workspace-note">{t("candidateDays.note")}</span>
          <button
            type="button"
            className="tb-button"
            aria-label={t("candidates.close")}
            onClick={onClose}
          >
            ✕
          </button>
        </header>
        {loadError ? (
          <Notice tone="fail">
            {t("candidateDays.loadFailed", { error: errorText(loadError) })}
          </Notice>
        ) : null}
        {/* Stage 5 has no API yet: it comes with the stage 6 contract (대시보드 359). */}
        <p className="workspace-note cd-stage5">{t("candidateDays.stage5")}</p>
        <div className="cd-body">
          <nav className="cd-days" aria-label={t("candidateDays.recorded")}>
            <form
              className="trade-fields"
              // The screen says why a day is refused, rather than the browser.
              noValidate
              onSubmit={(event) => {
                event.preventDefault();
                showTyped();
              }}
            >
              <label>
                {t("candidateDays.other")}
                <input
                  type="date"
                  value={typed}
                  max={latest ?? undefined}
                  onChange={(event) => setTyped(event.target.value)}
                />
              </label>
              <button type="submit" className="secondary">
                {t("candidateDays.show")}
              </button>
            </form>
            {typedError ? <Notice tone="caution">{typedError}</Notice> : null}
            {latest ? (
              <button
                type="button"
                className="secondary cd-day"
                aria-pressed={chosen === latest}
                onClick={() => setChosen(latest)}
              >
                {t("candidateDays.today")} · {latest}
              </button>
            ) : null}
            <h3>{t("candidateDays.recorded")}</h3>
            {days && recorded.length === 0 ? (
              <p className="workspace-note">{t("candidateDays.none")}</p>
            ) : null}
            <ul>
              {recorded.map((item) => (
                <li key={item.session_date}>
                  <button
                    type="button"
                    className="secondary cd-day"
                    aria-pressed={chosen === item.session_date}
                    onClick={() => setChosen(item.session_date)}
                  >
                    <b>{item.session_date}</b>
                    <small>
                      {item.sources
                        .map((source) => t(`candidateDays.source.${source}`))
                        .join(" · ")}
                    </small>
                  </button>
                </li>
              ))}
            </ul>
          </nav>
          {chosen ? (
            <CandidatesPanel
              // A new day starts from a clean panel: no open row or detail of another day.
              key={chosen}
              api={api}
              sessionDate={chosen}
              readOnly={!today}
              title={t("candidateDays.panelTitle", { date: chosen })}
              onPick={onPick}
              onShowLevels={onShowLevels}
              overlay={overlay}
            />
          ) : null}
        </div>
      </section>
    </div>
  );
}
