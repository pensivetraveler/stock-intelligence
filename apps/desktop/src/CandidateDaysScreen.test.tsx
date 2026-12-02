import type {
  ScreeningCandidates,
  ScreeningFlowWatch,
  ScreeningSessions,
} from "@siw/contracts/types";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { CandidateDaysScreen } from "./CandidateDaysScreen";
import type { ScreeningApi } from "./screening-api";

const listing = {
  instrument: {
    kind: "instrument_ref",
    schema_version: "0.1",
    instrument_id: "us:aapl:xnas:2026",
    symbol: "AAPL",
    venue: "XNAS",
    asset_class: "us_equity",
    currency: "USD",
    identity_as_of: "2026-01-01T00:00:00Z",
  },
  source_id: "test",
  dataset_revision: "test-r1",
  session_dates: [],
} as unknown as NonNullable<ScreeningCandidates["candidates"][0]["listing"]>;

const SESSIONS: ScreeningSessions = {
  kind: "screening_sessions",
  schema_version: "0.1",
  condition_name: "SIW_당일급등주",
  latest_session_date: "2026-11-10",
  created_at_utc: "2026-11-10T15:00:00.000Z",
  sessions: [
    { session_date: "2026-11-10", sources: ["condition"] },
    { session_date: "2026-11-09", sources: ["condition", "checks"] },
  ],
};

function day(sessionDate: string): ScreeningCandidates {
  return {
    kind: "screening_candidates",
    schema_version: "0.1",
    session_date: sessionDate,
    cutoff_utc: `${sessionDate}T15:00:00.000Z`,
    selection_noon_utc: `${sessionDate}T17:00:00.000Z`,
    condition_name: "SIW_당일급등주",
    recorded: true,
    record_source: {
      origin: "local",
      device: "this_mac",
      snapshot_at_utc: null,
      pulled_at_utc: null,
      age_seconds: null,
      recording_at_snapshot: null,
      also_recorded_in: [],
    },
    watch_coverage: {
      watches: 1,
      interrupted: 0,
      first_started_utc: `${sessionDate}T09:01:00.000Z`,
      last_heard_utc: `${sessionDate}T15:00:00.000Z`,
      open_now: false,
      gaps: [],
    },
    candidates: [
      {
        symbol: "AAPL",
        sources: ["condition"],
        first_seen_utc: `${sessionDate}T09:01:00.000Z`,
        in_list: true,
        kiwoom_exchange: "ND",
        first_seen_how: "enter_event",
        entered_after_utc: null,
        enter_count: 1,
        seconds_in_list: 600,
        listing,
        checks: {
          dilution: {
            check_id: 3,
            status: "pending",
            created_at_utc: `${sessionDate}T15:00:00.000Z`,
          },
        },
      },
    ],
  } as ScreeningCandidates;
}

function api() {
  const flow = vi.fn((): Promise<ScreeningFlowWatch> =>
    Promise.reject(new Error("no flow")),
  );
  const fake = {
    sessions: vi.fn(() => Promise.resolve(SESSIONS)),
    candidates: vi.fn((sessionDate?: string) =>
      Promise.resolve(day(sessionDate ?? "2026-11-10")),
    ),
    flow,
    addCandidate: vi.fn(),
    check: vi.fn(),
    runDilutionCheck: vi.fn(),
    refreshCheck: vi.fn(),
    runNewsCheck: vi.fn(),
    refreshNewsCheck: vi.fn(),
    runOffExchangeCheck: vi.fn(),
    runStructureCheck: vi.fn(),
    runMomentumCheck: vi.fn(),
  };
  return fake;
}

describe("CandidateDaysScreen", () => {
  it("opens on today's session, which can run checks", async () => {
    const fake = api();
    render(
      <CandidateDaysScreen
        api={fake as unknown as ScreeningApi}
        onPick={vi.fn()}
        onClose={vi.fn()}
      />,
    );
    await screen.findByRole("heading", { name: "Candidates of 2026-11-10" });
    // The panel asks for the candidates in an effect after the heading is drawn.
    await waitFor(() =>
      expect(fake.candidates).toHaveBeenCalledWith("2026-11-10", undefined),
    );
    expect(screen.getByRole("button", { name: "Refresh" })).toBeTruthy();
    expect(screen.queryByText("Read only")).toBeNull();
    expect(
      screen.getByText("Stage 5 price levels: not shown yet (follow-up)."),
    ).toBeTruthy();
    // The recorded days, newest first, with what each holds.
    const days = screen
      .getAllByRole("listitem")
      .map((item) => item.textContent);
    expect(days).toEqual([
      "2026-11-10condition record",
      "2026-11-09condition record · checks",
    ]);
  });

  it("only reads a past session: no check run, refresh, add or look-again", async () => {
    const fake = api();
    render(
      <CandidateDaysScreen
        api={fake as unknown as ScreeningApi}
        onPick={vi.fn()}
        onClose={vi.fn()}
      />,
    );
    await screen.findByRole("heading", { name: "Candidates of 2026-11-10" });
    fireEvent.click(screen.getByRole("button", { name: /^2026-11-09/ }));
    await screen.findByRole("heading", { name: "Candidates of 2026-11-09" });
    // No as_of: the API cuts a past session at its post-close itself.
    await waitFor(() =>
      expect(fake.candidates).toHaveBeenLastCalledWith("2026-11-09", undefined),
    );
    await waitFor(() =>
      expect(fake.flow).toHaveBeenLastCalledWith("2026-11-09"),
    );
    expect(screen.getByText("Read only")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Refresh" })).toBeNull();
    expect(screen.queryByRole("button", { name: /Check all/ })).toBeNull();
    expect(screen.queryByRole("button", { name: "Add" })).toBeNull();
    fireEvent.click(
      screen.getByRole("button", { name: "AAPL stage progress" }),
    );
    expect(
      screen.queryByRole("button", { name: /AAPL .*: Check$/ }),
    ).toBeNull();
    // A pending check opens its stored result instead of asking the analyzer again.
    fake.check.mockReturnValue(new Promise(() => {}));
    fireEvent.click(screen.getByRole("button", { name: /^AAPL Dilution/ }));
    expect(fake.check).toHaveBeenCalledWith(3);
    expect(fake.refreshCheck).not.toHaveBeenCalled();
    expect(fake.runDilutionCheck).not.toHaveBeenCalled();
  });

  it("refuses a weekend or a day after today before asking the API", async () => {
    const fake = api();
    render(
      <CandidateDaysScreen
        api={fake as unknown as ScreeningApi}
        onPick={vi.fn()}
        onClose={vi.fn()}
      />,
    );
    await screen.findByRole("heading", { name: "Candidates of 2026-11-10" });
    const input = screen.getByLabelText("Another trading day");
    fireEvent.change(input, { target: { value: "2026-11-08" } });
    fireEvent.click(screen.getByRole("button", { name: "Show" }));
    expect(screen.getByText(/2026-11-08 is a weekend/)).toBeTruthy();
    fireEvent.change(input, { target: { value: "2026-11-11" } });
    fireEvent.click(screen.getByRole("button", { name: "Show" }));
    expect(screen.getByText(/after today.s session/)).toBeTruthy();
    expect(fake.candidates).toHaveBeenCalledTimes(1);
    fireEvent.change(input, { target: { value: "2026-11-06" } });
    fireEvent.click(screen.getByRole("button", { name: "Show" }));
    await screen.findByRole("heading", { name: "Candidates of 2026-11-06" });
  });
});
