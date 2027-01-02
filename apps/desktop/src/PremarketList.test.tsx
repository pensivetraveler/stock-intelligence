import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { PremarketList } from "./PremarketList";
import type {
  PremarketHit,
  PremarketScan,
  ScreeningApi,
} from "./screening-api";

const RUN = {
  cutoff_utc: "2027-01-04T13:05:00.000Z",
  started_at_utc: "2027-01-04T13:05:15.000Z",
  finished_at_utc: "2027-01-04T13:05:40.000Z",
  after_the_fact: false,
  rules_version: "siw-premarket-scan-1",
  status: "ok" as const,
  error: null,
  symbols_asked: 9000,
  symbols_with_bars: 1200,
};

function hit(symbol: string, extra: Partial<PremarketHit> = {}): PremarketHit {
  return {
    symbol,
    first_pass_utc: "2027-01-04T09:01:00.000Z",
    first_found_at_utc: "2027-01-04T09:01:20.000Z",
    found_after_the_fact: false,
    in_last_scan: true,
    at_first_pass: {
      price: "1.23",
      change_percent: "31.5",
      volume: "120000",
      rise: ["R"],
      above: ["T", "U"],
    },
    latest: {
      bar_end_utc: "2027-01-04T13:05:00.000Z",
      price: "1.40",
      change_percent: "49.7",
      open: "1.00",
      high: "1.50",
      low: "0.98",
      volume: "900000",
      passing: true,
    },
    previous_close: "0.935",
    possible_split: false,
    market_cap: { usd: "50000000", within_limit: true },
    ...extra,
  };
}

function scan(extra: Partial<PremarketScan> = {}): PremarketScan {
  return {
    kind: "premarket_scan",
    session_date: "2027-01-04",
    source_id: "alpaca-sip",
    rules_version: "siw-premarket-scan-1",
    warnings: [
      "Alpaca SIP 1분봉으로 다시 계산한 목록이다. 키움 조건검색 결과가 아니다.",
    ],
    scans: 5,
    failed_scans: 0,
    last_scan: RUN,
    last_good_scan: RUN,
    hits: [],
    ...extra,
  };
}

function api(found: PremarketScan | Error) {
  return {
    premarket: vi.fn(() =>
      found instanceof Error ? Promise.reject(found) : Promise.resolve(found),
    ),
  } as unknown as ScreeningApi & { premarket: ReturnType<typeof vi.fn> };
}

function show(
  found: PremarketScan | Error,
  props: Partial<Parameters<typeof PremarketList>[0]> = {},
) {
  const fake = api(found);
  render(
    <PremarketList
      api={fake}
      sessionDate="2027-01-04"
      listed={new Set()}
      onAdd={vi.fn()}
      {...props}
    />,
  );
  return fake;
}

describe("PremarketList", () => {
  it("says a session was not scanned yet, not that it found nothing", async () => {
    const fake = show(
      scan({ scans: 0, last_scan: null, last_good_scan: null }),
    );
    expect(await screen.findByText("Not scanned yet")).toBeTruthy();
    expect(fake.premarket).toHaveBeenCalledWith("2027-01-04");
    expect(screen.queryByText(/0 found/)).toBeNull();
    // The source and the warnings are shown.
    expect(
      screen.getByText("Source: alpaca-sip · apart from Kiwoom"),
    ).toBeTruthy();
    expect(screen.getByText(/키움 조건검색 결과가 아니다/)).toBeTruthy();
  });

  it("tells zero hits from failed scans", async () => {
    show(scan());
    expect(await screen.findByText(/^0 found/)).toBeTruthy();
  });

  it("shows a scan that never worked as failed", async () => {
    const failed = {
      ...RUN,
      status: "error" as const,
      error: "ProviderAuthError",
    };
    show(
      scan({
        scans: 2,
        failed_scans: 2,
        last_scan: failed,
        last_good_scan: null,
      }),
    );
    expect(await screen.findByText("Every scan failed (2)")).toBeTruthy();
    expect(
      screen.getByText(/The scan failed at .*ProviderAuthError/),
    ).toBeTruthy();
  });

  it("keeps the last good list when the last scan failed, and says so", async () => {
    const failed = { ...RUN, status: "error" as const, error: "timeout" };
    show(scan({ failed_scans: 1, last_scan: failed, hits: [hit("TWG")] }));
    expect(await screen.findByText("TWG")).toBeTruthy();
    expect(
      screen.getByText(/The last scan failed \(1 failed in all\): timeout/),
    ).toBeTruthy();
  });

  it("marks every hit a reader must doubt, hiding none", async () => {
    show(
      scan({
        hits: [
          hit("OVER", {
            market_cap: { usd: "2500000000", within_limit: false },
          }),
          hit("UNK", {
            market_cap: {
              usd: null,
              within_limit: null,
              reason: "share count not read yet",
            },
          }),
          hit("SPL", { possible_split: true }),
          hit("GONE", { in_last_scan: false }),
          hit("LATE", { found_after_the_fact: true }),
          hit("OK"),
        ],
      }),
    );
    expect(await screen.findByText("6 found (scan to 08:05 ET)")).toBeTruthy();
    expect(screen.getByText("cap > $1B")).toBeTruthy();
    expect(screen.getByTitle("share count not read yet").textContent).toBe(
      "cap ?",
    );
    expect(screen.getByText("split?")).toBeTruthy();
    expect(screen.getByText("not in last scan")).toBeTruthy();
    expect(screen.getByText("after the fact")).toBeTruthy();
    expect(screen.getByText("OK")).toBeTruthy();
  });

  it("adds a hit to the candidates by hand, and not one already there", async () => {
    const onAdd = vi.fn();
    show(scan({ hits: [hit("TWG"), hit("JEM")] }), {
      listed: new Set(["JEM"]),
      onAdd,
    });
    await screen.findByText("TWG");
    const buttons = screen.getAllByRole("button", {
      name: "Add to candidates",
    });
    expect(buttons).toHaveLength(1);
    fireEvent.click(buttons[0]);
    expect(onAdd).toHaveBeenCalledWith("TWG");
    expect(screen.getByText("in candidates")).toBeTruthy();
  });

  it("only reads a past session: no add", async () => {
    show(scan({ hits: [hit("TWG")] }), { readOnly: true });
    await screen.findByText("TWG");
    expect(
      screen.queryByRole("button", { name: "Add to candidates" }),
    ).toBeNull();
  });

  it("says when the list cannot be read", async () => {
    show(new Error("offline"));
    expect(
      await screen.findByText(/Could not read the premarket scan: offline/),
    ).toBeTruthy();
  });
});
