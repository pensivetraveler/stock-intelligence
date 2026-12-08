import type { ScreeningSessions } from "@siw/contracts/types";
import {
  type KeyboardEvent,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";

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

type Session = ScreeningSessions["sessions"][number];
type Source = Session["sources"][number];
type View = "table" | "calendar";
type Filter = "all" | "checks" | "gaps";

/** Fixed places, so an empty place says that record is missing (디자인-siw-cand-1). */
const SOURCES: Source[] = ["condition", "manual", "checks"];
/** How often an open panel reads the day list again (counts grow during a session). */
const SESSIONS_REFRESH_MS = 5 * 60_000;

/**
 * A day's summary from the API (디자인-siw-cand-1). A value is missing when the API could
 * not read that day's record (or is an older API); its column then stays hidden.
 */
type DaySummary = Partial<
  Pick<Session, "candidate_count" | "stage2_pass_count" | "gap_count">
>;

function summaryOf(item: Session | undefined): DaySummary {
  return item ?? {};
}

function errorText(reason: unknown): string {
  return reason instanceof Error ? reason.message : String(reason);
}

// Dates stay strings: the weekday is read from the date itself, no time zone involved.
function utc(day: string): Date {
  const [year, month, date] = day.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, date));
}

function iso(date: Date): string {
  return date.toISOString().slice(0, 10);
}

function weekday(day: string): number {
  return utc(day).getUTCDay();
}

/** Saturday or Sunday. */
function weekend(day: string): boolean {
  const day7 = weekday(day);
  return day7 === 0 || day7 === 6;
}

function addDays(day: string, days: number): string {
  return iso(new Date(utc(day).getTime() + days * 86400000));
}

/** Monday-based week number, to draw a line where a week starts. */
function weekOf(day: string): number {
  return Math.floor((utc(day).getTime() / 86400000 + 3) / 7);
}

function nextWeekday(day: string, step: 1 | -1): string {
  let next = addDays(day, step);
  while (weekend(next)) next = addDays(next, step);
  return next;
}

function shiftMonth(month: string, step: number): string {
  const [year, number] = month.split("-").map(Number);
  return iso(new Date(Date.UTC(year, number - 1 + step, 1))).slice(0, 7);
}

/** Weekdays of a month, with the empty places before its first weekday. */
function monthCells(month: string): (string | null)[] {
  const first = `${month}-01`;
  const lead = weekend(first) ? 0 : weekday(first) - 1;
  const cells: (string | null)[] = Array.from({ length: lead }, () => null);
  for (let day = first; day.startsWith(month); day = addDays(day, 1)) {
    if (!weekend(day)) cells.push(day);
  }
  return cells;
}

function SourcePlaces({ sources }: { sources: readonly Source[] }) {
  const { t } = useI18n();
  const label = sources.length
    ? sources.map((source) => t(`candidateDays.source.${source}`)).join(" · ")
    : t("candidateDays.noRecord");
  return (
    <span className="cd-pips" role="img" aria-label={label} title={label}>
      {SOURCES.map((source) => (
        <span
          key={source}
          className={`cd-pip cd-pip-${source}`}
          data-on={sources.includes(source) ? "" : undefined}
          aria-hidden="true"
        >
          {t(`candidateDays.short.${source}`)}
        </span>
      ))}
    </span>
  );
}

/**
 * Candidates by date (대시보드 451): each US session's candidates and checks, apart from
 * the discover panel. Today's session works as the discover panel does; a past session is
 * only read, cut at its post-close by the API, so nothing later is mixed in.
 * The days show as a summary table (default) or a weekday calendar (디자인-siw-cand-1 r2).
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
  const [view, setView] = useState<View>("table");
  const [filter, setFilter] = useState<Filter>("all");
  const [jumpOpen, setJumpOpen] = useState(false);
  const [month, setMonth] = useState<string | null>(null);
  const [focusDay, setFocusDay] = useState<string | null>(null);
  const listRef = useRef<HTMLDivElement>(null);
  const focusNext = useRef<string | null>(null);

  useEffect(() => {
    const read = api.sessions?.bind(api);
    if (!read) return;
    let current = true;
    let loaded = false;
    const load = () =>
      read()
        .then((found) => {
          if (!current) return;
          loaded = true;
          setDays(found);
          setLoadError(null);
          setChosen((day) => day ?? found.latest_session_date);
        })
        .catch((reason: unknown) => {
          // A failed re-read keeps the list already shown.
          if (current && !loaded) setLoadError(reason);
        });
    void load();
    // The panel can stay open across sessions and deploys: read the list again now and
    // then, and when the window comes back, so today's row and the summaries follow.
    const timer = setInterval(() => void load(), SESSIONS_REFRESH_MS);
    const onVisible = () => {
      if (document.visibilityState === "visible") void load();
    };
    window.addEventListener("focus", onVisible);
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      current = false;
      clearInterval(timer);
      window.removeEventListener("focus", onVisible);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [api]);

  const latest = days?.latest_session_date ?? null;
  const recorded = useMemo(() => days?.sessions ?? [], [days]);
  const byDay = useMemo(
    () => new Map(recorded.map((item) => [item.session_date, item])),
    [recorded],
  );
  // A summary column shows only once the API sends that value.
  const has = useMemo(
    () => ({
      count: recorded.some(
        (item) => summaryOf(item).candidate_count !== undefined,
      ),
      stage2: recorded.some(
        (item) => summaryOf(item).stage2_pass_count !== undefined,
      ),
      gaps: recorded.some((item) => summaryOf(item).gap_count !== undefined),
    }),
    [recorded],
  );
  const maxCount = Math.max(
    1,
    ...recorded.map((item) => summaryOf(item).candidate_count ?? 0),
  );
  const weekdays = t("candidateDays.weekdays").split(",");
  const monthNames = t("candidateDays.months").split(",");
  const monthTitle = (key: string) =>
    t("candidateDays.month", {
      year: key.slice(0, 4),
      month: monthNames[Number(key.slice(5)) - 1],
    });

  const choose = (day: string, focus = false) => {
    setChosen(day);
    setFocusDay(day);
    setMonth(day.slice(0, 7));
    if (focus) focusNext.current = day;
  };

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
    choose(typed);
  };
  const today = chosen !== null && chosen === latest;

  // Keyboard moves keep the focus on the day they moved to.
  useEffect(() => {
    const day = focusNext.current;
    if (!day) return;
    focusNext.current = null;
    const target = listRef.current?.querySelector<HTMLElement>(
      `[data-day="${day}"]`,
    );
    target?.focus();
    target?.scrollIntoView?.({ block: "nearest" });
  });

  // Summary table: today first, then the recorded days newest first, by month.
  const kept = (item: Session) =>
    filter === "checks"
      ? item.sources.includes("checks")
      : filter === "gaps"
        ? (summaryOf(item).gap_count ?? 0) > 0
        : true;
  const past = recorded.filter(
    (item) => item.session_date !== latest && kept(item),
  );
  const rowDays = [
    ...(latest ? [latest] : []),
    ...past.map((item) => item.session_date),
  ];
  const tabDay = chosen && rowDays.includes(chosen) ? chosen : rowDays[0];
  const columns = 2 + Number(has.count) + Number(has.stage2) + Number(has.gaps);

  const onTableKey = (event: KeyboardEvent<HTMLElement>) => {
    const at = rowDays.indexOf(chosen ?? "");
    let next: string | undefined;
    if (event.key === "ArrowDown")
      next = rowDays[Math.min(at + 1, rowDays.length - 1)];
    if (event.key === "ArrowUp") next = rowDays[Math.max(at - 1, 0)];
    if (event.key === "Home") next = rowDays[0];
    if (event.key === "End") next = rowDays[rowDays.length - 1];
    if (event.key === "PageDown" || event.key === "PageUp") {
      // The first day of the next (older) or previous (newer) month.
      const step = event.key === "PageDown" ? 1 : -1;
      const here = (chosen ?? "").slice(0, 7);
      for (
        let index = at + step;
        index >= 0 && index < rowDays.length;
        index += step
      ) {
        const there = rowDays[index].slice(0, 7);
        if (there !== here) {
          next =
            rowDays.find((day, i) => i > 0 && day.startsWith(there)) ??
            rowDays[index];
          break;
        }
      }
    }
    if (next) {
      event.preventDefault();
      choose(next, true);
    }
  };

  const dayLabel = (day: string) => {
    const item = byDay.get(day);
    const sources = item
      ? item.sources
          .map((source) => t(`candidateDays.source.${source}`))
          .join(" · ")
      : t("candidateDays.noRecord");
    return `${day} ${weekdays[weekday(day)]} · ${sources}`;
  };

  const tableRow = (day: string, isToday: boolean, weekStart: boolean) => {
    const item = byDay.get(day);
    const summary = summaryOf(item);
    return (
      <tr
        key={day}
        className={`cd-row${isToday ? " cd-row-today" : ""}${weekStart ? " cd-week" : ""}`}
        aria-selected={chosen === day}
        onClick={() => choose(day)}
      >
        <td>
          <button
            type="button"
            className="cd-day"
            data-day={day}
            aria-pressed={chosen === day}
            aria-label={dayLabel(day)}
            tabIndex={day === tabDay ? 0 : -1}
          >
            {isToday ? (
              <span className="cd-badge">{t("candidateDays.todayBadge")}</span>
            ) : null}
            <b>{isToday ? day.slice(5) : day.slice(8)}</b>
            <span className="cd-weekday">{weekdays[weekday(day)]}</span>
          </button>
        </td>
        <td>
          <SourcePlaces sources={item?.sources ?? []} />
        </td>
        {has.count ? (
          <td className="cd-num">
            {summary.candidate_count !== undefined ? (
              <span className="cd-bar">
                <i
                  style={{
                    width: `${Math.round((summary.candidate_count / maxCount) * 100)}%`,
                  }}
                />
                <span>{summary.candidate_count}</span>
              </span>
            ) : null}
          </td>
        ) : null}
        {has.stage2 ? (
          <td className="cd-num">
            {summary.stage2_pass_count === null
              ? "–"
              : summary.stage2_pass_count}
          </td>
        ) : null}
        {has.gaps ? (
          <td className="cd-num">
            {summary.gap_count ? (
              <span
                className="cd-gap"
                title={t("candidateDays.gapMark", { count: summary.gap_count })}
              >
                ▲{summary.gap_count}
              </span>
            ) : null}
          </td>
        ) : null}
      </tr>
    );
  };

  const tableBody = () => {
    const rows = latest ? [tableRow(latest, true, false)] : [];
    let monthKey: string | null = null;
    let lastWeek: number | null = null;
    for (const item of past) {
      const day = item.session_date;
      const key = day.slice(0, 7);
      if (key !== monthKey) {
        monthKey = key;
        lastWeek = null;
        const inMonth = past.filter((other) =>
          other.session_date.startsWith(key),
        );
        const total = inMonth.reduce(
          (sum, other) => sum + (summaryOf(other).candidate_count ?? 0),
          0,
        );
        rows.push(
          <tr key={key} className="cd-month">
            <th colSpan={columns} scope="rowgroup">
              {monthTitle(key)}
              <span>
                {t("candidateDays.monthDays", { days: inMonth.length })}
                {has.count
                  ? ` · ${t("candidateDays.monthCandidates", { count: total })}`
                  : ""}
              </span>
            </th>
          </tr>,
        );
      }
      rows.push(
        tableRow(day, false, lastWeek !== null && weekOf(day) !== lastWeek),
      );
      lastWeek = weekOf(day);
    }
    return rows;
  };

  // Calendar: one month of weekdays; the arrows move the focus and Enter opens a day.
  const shownMonth = month ?? (chosen ?? latest ?? "").slice(0, 7);
  const latestMonth = latest?.slice(0, 7) ?? null;
  const recordedMonths = [
    ...new Set(recorded.map((item) => item.session_date.slice(0, 7))),
  ];
  const calendarFocus = focusDay ?? chosen ?? latest;

  const onCalendarKey = (event: KeyboardEvent<HTMLElement>) => {
    if (!calendarFocus || !latest) return;
    let next: string | undefined;
    if (event.key === "ArrowRight") next = nextWeekday(calendarFocus, 1);
    if (event.key === "ArrowLeft") next = nextWeekday(calendarFocus, -1);
    if (event.key === "ArrowDown") next = addDays(calendarFocus, 7);
    if (event.key === "ArrowUp") next = addDays(calendarFocus, -7);
    if (event.key === "Home") next = latest;
    if (next) {
      event.preventDefault();
      const day = next > latest ? latest : next;
      setFocusDay(day);
      setMonth(day.slice(0, 7));
      focusNext.current = day;
    }
  };

  const chosenItem = chosen ? byDay.get(chosen) : undefined;
  const chosenSummary = summaryOf(chosenItem);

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
            <div className="cd-days-head">
              <div
                className="cd-seg cd-view"
                role="group"
                aria-label={t("candidateDays.view")}
              >
                {(["table", "calendar"] as const).map((key) => (
                  <button
                    key={key}
                    type="button"
                    aria-pressed={view === key}
                    onClick={() => setView(key)}
                  >
                    {t(`candidateDays.view.${key}`)}
                  </button>
                ))}
              </div>
              <button
                type="button"
                className="cd-link"
                aria-expanded={jumpOpen}
                onClick={() => setJumpOpen((open) => !open)}
              >
                {t("candidateDays.jump")}
              </button>
            </div>
            {jumpOpen ? (
              <div className="cd-jump">
                <form
                  // The screen says why a day is refused, rather than the browser.
                  noValidate
                  onSubmit={(event) => {
                    event.preventDefault();
                    showTyped();
                  }}
                >
                  <input
                    type="date"
                    aria-label={t("candidateDays.other")}
                    value={typed}
                    max={latest ?? undefined}
                    onChange={(event) => setTyped(event.target.value)}
                  />
                  <button type="submit" className="secondary">
                    {t("candidateDays.show")}
                  </button>
                </form>
              </div>
            ) : null}
            {typedError ? <Notice tone="caution">{typedError}</Notice> : null}
            {days && recorded.length === 0 ? (
              <p className="workspace-note cd-none">
                {t("candidateDays.none")}
              </p>
            ) : null}
            {view === "table" ? (
              <>
                <div className="cd-tools">
                  <div
                    className="cd-seg"
                    role="group"
                    aria-label={t("candidateDays.filter")}
                  >
                    {(
                      [
                        "all",
                        "checks",
                        ...(has.gaps ? ["gaps"] : []),
                      ] as Filter[]
                    ).map((key) => (
                      <button
                        key={key}
                        type="button"
                        aria-pressed={filter === key}
                        onClick={() => setFilter(key)}
                      >
                        {t(`candidateDays.filter.${key}`)}
                      </button>
                    ))}
                  </div>
                </div>
                <div className="cd-scroll" ref={listRef}>
                  <table
                    className="cd-table"
                    aria-label={t("candidateDays.recorded")}
                  >
                    <thead>
                      <tr>
                        <th scope="col">{t("candidateDays.col.date")}</th>
                        <th scope="col">{t("candidateDays.col.sources")}</th>
                        {has.count ? (
                          <th
                            scope="col"
                            title={t("candidateDays.col.candidatesHint")}
                          >
                            {t("candidateDays.col.candidates")}
                          </th>
                        ) : null}
                        {has.stage2 ? (
                          <th
                            scope="col"
                            title={t("candidateDays.col.stage2Hint")}
                          >
                            {t("candidateDays.col.stage2")}
                          </th>
                        ) : null}
                        {has.gaps ? (
                          <th
                            scope="col"
                            title={t("candidateDays.col.gapsHint")}
                          >
                            {t("candidateDays.col.gaps")}
                          </th>
                        ) : null}
                      </tr>
                    </thead>
                    <tbody onKeyDown={onTableKey}>{tableBody()}</tbody>
                  </table>
                </div>
                <p className="cd-totals">
                  {t("candidateDays.shown", {
                    shown: rowDays.length,
                    total:
                      recorded.length + (latest && !byDay.has(latest) ? 1 : 0),
                  })}
                </p>
              </>
            ) : (
              <>
                <div className="cd-tools">
                  <button
                    type="button"
                    className="cd-link"
                    aria-label={t("candidateDays.prevMonth")}
                    onClick={() => setMonth(shiftMonth(shownMonth, -1))}
                  >
                    ‹
                  </button>
                  <h3>{shownMonth ? monthTitle(shownMonth) : null}</h3>
                  <button
                    type="button"
                    className="cd-link"
                    onClick={() => latest && choose(latest)}
                  >
                    {t("candidateDays.goToday")}
                  </button>
                  <button
                    type="button"
                    className="cd-link"
                    aria-label={t("candidateDays.nextMonth")}
                    disabled={latestMonth === null || shownMonth >= latestMonth}
                    onClick={() => setMonth(shiftMonth(shownMonth, 1))}
                  >
                    ›
                  </button>
                </div>
                <div className="cd-scroll cd-calendar-box" ref={listRef}>
                  {shownMonth ? (
                    <div
                      className="cd-calendar"
                      role="group"
                      aria-label={t("candidateDays.calendar")}
                      onKeyDown={onCalendarKey}
                    >
                      {weekdays.slice(1, 6).map((name) => (
                        <span key={name} className="cd-dow" aria-hidden="true">
                          {name}
                        </span>
                      ))}
                      {monthCells(shownMonth).map((day, index) => {
                        if (!day)
                          return (
                            <span
                              key={`lead-${index}`}
                              className="cd-cell-out"
                            />
                          );
                        const item = byDay.get(day);
                        const summary = summaryOf(item);
                        return (
                          <button
                            key={day}
                            type="button"
                            className={`cd-cell${item ? " cd-cell-rec" : ""}${day === latest ? " cd-cell-today" : ""}`}
                            data-day={day}
                            disabled={latest !== null && day > latest}
                            aria-pressed={chosen === day}
                            aria-label={dayLabel(day)}
                            tabIndex={day === calendarFocus ? 0 : -1}
                            onClick={() => choose(day)}
                          >
                            <b>{Number(day.slice(8))}</b>
                            {summary.gap_count ? (
                              <span className="cd-gap cd-cell-gap">▲</span>
                            ) : null}
                            {item ? (
                              <span className="cd-cell-foot">
                                <SourcePlaces sources={item.sources} />
                                {summary.candidate_count !== undefined ? (
                                  <span className="cd-num">
                                    {summary.candidate_count}
                                  </span>
                                ) : null}
                              </span>
                            ) : null}
                          </button>
                        );
                      })}
                    </div>
                  ) : null}
                  <div
                    className="cd-months"
                    role="group"
                    aria-label={t("candidateDays.monthsWithRecord")}
                  >
                    {recordedMonths.map((key) => (
                      <button
                        key={key}
                        type="button"
                        aria-pressed={key === shownMonth}
                        onClick={() => setMonth(key)}
                      >
                        {monthNames[Number(key.slice(5)) - 1]}{" "}
                        <span>
                          {
                            recorded.filter((item) =>
                              item.session_date.startsWith(key),
                            ).length
                          }
                        </span>
                      </button>
                    ))}
                  </div>
                  {chosen ? (
                    <section className="cd-detail" aria-live="polite">
                      <h4>
                        {chosen} {weekdays[weekday(chosen)]}
                        <span className={today ? "cd-badge" : "cd-readonly"}>
                          {today
                            ? t("candidateDays.today")
                            : t("candidates.readOnly")}
                        </span>
                      </h4>
                      <SourcePlaces sources={chosenItem?.sources ?? []} />
                      {has.count || has.stage2 || has.gaps ? (
                        <dl>
                          {has.count ? (
                            <>
                              <dt>{t("candidateDays.detail.candidates")}</dt>
                              <dd>{chosenSummary.candidate_count ?? "–"}</dd>
                            </>
                          ) : null}
                          {has.stage2 ? (
                            <>
                              <dt>{t("candidateDays.detail.stage2")}</dt>
                              <dd>
                                {chosenSummary.stage2_pass_count === null
                                  ? t("candidateDays.detail.noChecks")
                                  : (chosenSummary.stage2_pass_count ?? "–")}
                              </dd>
                            </>
                          ) : null}
                          {has.gaps ? (
                            <>
                              <dt>{t("candidateDays.detail.gaps")}</dt>
                              <dd>
                                {chosenSummary.gap_count
                                  ? t("candidateDays.gapMark", {
                                      count: chosenSummary.gap_count,
                                    })
                                  : t("candidateDays.detail.none")}
                              </dd>
                            </>
                          ) : null}
                        </dl>
                      ) : null}
                    </section>
                  ) : null}
                  <p className="cd-note">{t("candidateDays.calendarNote")}</p>
                </div>
              </>
            )}
            <p className="cd-legend">
              {SOURCES.map((source) => (
                <span key={source}>
                  <span
                    className={`cd-pip cd-pip-${source}`}
                    data-on=""
                    aria-hidden="true"
                  >
                    {t(`candidateDays.short.${source}`)}
                  </span>
                  {t(`candidateDays.source.${source}`)}
                </span>
              ))}
              <span>
                <span className="cd-pip" aria-hidden="true" />
                {t("candidateDays.legend.empty")}
              </span>
              {has.gaps ? (
                <span>
                  <span className="cd-gap" aria-hidden="true">
                    ▲
                  </span>
                  {t("candidateDays.legend.gap")}
                </span>
              ) : null}
            </p>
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
