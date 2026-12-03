import type {
  BacktestResults,
  BacktestRun,
  BacktestStrategy,
  CustomIndicator,
} from "@siw/contracts/types";
import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it, vi } from "vitest";

import type { BacktestApi } from "./backtest-api";
import { BacktestScreen } from "./BacktestScreen";
import { registerCustom } from "./custom-indicators";
import type { InstrumentListing } from "./market-api";

// The canvas chart library needs browser APIs jsdom lacks; the curve is checked by points.
vi.mock("./BacktestChart", () => ({
  BacktestChart: ({ curve }: { curve: unknown[] }) => (
    <div data-testid="backtest-chart" data-points={curve.length} />
  ),
}));

const fixtures = resolve(
  import.meta.dirname,
  "../../../tests/fixtures/contracts/valid",
);
const fixture = <T,>(name: string): T =>
  JSON.parse(readFileSync(resolve(fixtures, name), "utf8")) as T;

const strategy = fixture<BacktestStrategy>("backtest-strategy.json");
const finished = fixture<BacktestRun>("backtest-run.json");
const results = fixture<BacktestResults>("backtest-results.json");

const listing = (id: string, symbol: string, currency: string) =>
  ({
    instrument: { instrument_id: id, symbol, currency },
  }) as InstrumentListing;
const instruments = [
  listing("us:aapl:xnas:2026", "AAPL", "USD"),
  listing("us:msft:xnas:2026", "MSFT", "USD"),
  listing("kr:005930:xkrx:2026", "005930", "KRW"),
];

function fakeApi(overrides: Partial<BacktestApi> = {}) {
  const queued: BacktestRun = {
    ...finished,
    status: "queued",
    progress: 0,
    summary: null,
    finished_at_utc: null,
  };
  let polls = 0;
  const api: BacktestApi = {
    strategies: vi.fn(async () => [strategy]),
    strategy: vi.fn(async () => strategy),
    saveStrategy: vi.fn(async (name, definition) => ({
      ...strategy,
      name,
      definition,
      strategy_type: definition.type,
    })),
    // The first listing is empty; once a run is queued it finishes on the next poll.
    runs: vi.fn(async () => (polls++ === 0 ? [] : [finished])),
    run: vi.fn(async () => finished),
    submit: vi.fn(async () => queued),
    results: vi.fn(async () => results),
    cancel: vi.fn(async () => ({ ...queued, status: "cancelled" as const })),
    ...overrides,
  };
  return api;
}

function renderScreen(
  api: BacktestApi,
  onShowFills = vi.fn(),
  onClose = vi.fn(),
) {
  render(
    <BacktestScreen
      api={api}
      instruments={instruments}
      activeInstrumentId="us:aapl:xnas:2026"
      real={{ manual: [], imported: [], broker: [] }}
      shownRunId={null}
      onShowFills={onShowFills}
      pollMs={20}
      onClose={onClose}
    />,
  );
  return onShowFills;
}

describe("backtest screen", () => {
  it("runs on a number of bars from a start date", async () => {
    const api = fakeApi();
    renderScreen(api);
    fireEvent.change(screen.getByLabelText("Range"), {
      target: { value: "count" },
    });
    fireEvent.change(screen.getByLabelText("Start date"), {
      target: { value: "2012-03-01" },
    });
    fireEvent.change(screen.getByLabelText("Bars (up to 5,000)"), {
      target: { value: "300" },
    });
    expect(screen.queryByLabelText("End date")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Save and run" }));
    await waitFor(() => expect(api.submit).toHaveBeenCalled());
    const [, , config] = vi.mocked(api.submit).mock.calls[0];
    expect(config).toMatchObject({ start_date: "2012-03-01", bar_count: 300 });
  });

  it("saves a rules strategy, runs it and shows the results", async () => {
    const api = fakeApi();
    const onShowFills = renderScreen(api);
    fireEvent.click(screen.getByLabelText("MSFT"));
    fireEvent.click(screen.getByRole("button", { name: "Save and run" }));

    await waitFor(() => expect(api.submit).toHaveBeenCalled());
    const [name, definition] = vi.mocked(api.saveStrategy).mock.calls[0];
    expect(name).toBe("EMA 10 / SMA 30");
    expect(definition).toMatchObject({ type: "rules", max_positions: 5 });
    const [strategyId, version, config] = vi.mocked(api.submit).mock.calls[0];
    expect([strategyId, version]).toEqual([
      strategy.strategy_id,
      strategy.version,
    ]);
    expect(config).toMatchObject({
      instrument_ids: ["us:aapl:xnas:2026", "us:msft:xnas:2026"],
      currency: "USD",
      timeframe: "1d",
      fee_rate: "0.0005",
      slippage_bps: "5",
      adjustment: "split_adjusted",
    });

    // The queued run is polled until it finishes, then its results load.
    expect(
      await screen.findByRole(
        "table",
        { name: "Backtest trades" },
        { timeout: 4000 },
      ),
    ).toBeInTheDocument();
    expect(api.results).toHaveBeenCalledWith(finished.run_id);
    expect(screen.getByText("Max drawdown")).toBeInTheDocument();
    expect(screen.getByTestId("backtest-chart")).toHaveAttribute(
      "data-points",
      String(results.equity_curve.length),
    );
    expect(screen.getByLabelText("Warnings")).toHaveTextContent("survivorship");
    const compare = screen.getByRole("table", {
      name: "Compared with your real fills",
    });
    expect(within(compare).getAllByRole("row")).toHaveLength(3);
    expect(screen.getByText("Pinned Python indicators")).toBeInTheDocument();

    fireEvent.click(
      screen.getByRole("button", { name: "Show fills on charts" }),
    );
    expect(onShowFills).toHaveBeenCalledWith({
      runId: finished.run_id,
      fills: results.fills,
    });
  });

  it("offers saved Python indicators as rule operands", async () => {
    const saved = fixture<CustomIndicator>("custom-indicator.json");
    registerCustom([saved]);
    const api = fakeApi();
    renderScreen(api);
    const [picker] = screen.getAllByLabelText("Condition 1 right indicator");
    expect(
      within(picker).getByRole("option", { name: "RSI band (Python v1)" }),
    ).toBeInTheDocument();
    fireEvent.change(picker, { target: { value: saved.type } });
    fireEvent.click(screen.getByRole("button", { name: "Save and run" }));
    await waitFor(() => expect(api.saveStrategy).toHaveBeenCalled());
    const [, definition] = vi.mocked(api.saveStrategy).mock.calls[0];
    expect((definition.entry as { right: unknown }).right).toEqual({
      indicator: saved.type,
      params: { length: 14, high: 70 },
      output: "rsi",
    });
  });

  it("saves an earlier bar, a time condition and a trailing stop", async () => {
    const api = fakeApi();
    renderScreen(api);
    fireEvent.change(
      screen.getAllByLabelText("Condition 1 left bars back")[0],
      {
        target: { value: "2" },
      },
    );
    fireEvent.change(
      screen.getAllByLabelText("Condition 1 right multiple")[0],
      {
        target: { value: "1.3" },
      },
    );
    fireEvent.click(
      screen.getAllByRole("button", { name: "Add time condition" })[0],
    );
    fireEvent.change(screen.getAllByLabelText("Condition 2 from")[0], {
      target: { value: "09:45" },
    });
    fireEvent.change(screen.getByLabelText("ATR stop multiple"), {
      target: { value: "1.5" },
    });
    fireEvent.change(screen.getByLabelText("Trailing stop"), {
      target: { value: "pct" },
    });
    fireEvent.change(screen.getByLabelText("Trailing %"), {
      target: { value: "5" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save and run" }));
    await waitFor(() => expect(api.saveStrategy).toHaveBeenCalled());
    const [, definition] = vi.mocked(api.saveStrategy).mock.calls[0];
    const { all } = definition.entry as {
      all: [
        { left: { offset: number }; right: { mult?: string } },
        { time: object },
      ];
    };
    expect(all[0].left.offset).toBe(2);
    expect(all[0].right.mult).toBe("1.3");
    expect(all[0].left).not.toHaveProperty("mult");
    expect(all[1].time).toEqual({ from: "09:45", to: "16:00" });
    expect(definition.stop_loss_atr).toEqual({ length: 14, mult: "1.5" });
    expect(definition.trailing_stop).toEqual({ mode: "pct", value: "5" });
  });

  it("saves an indicator source and offers none where the chart has none", async () => {
    const api = fakeApi();
    renderScreen(api);
    fireEvent.change(screen.getAllByLabelText("Condition 1 left source")[0], {
      target: { value: "hl2" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save and run" }));
    await waitFor(() => expect(api.saveStrategy).toHaveBeenCalled());
    const [, definition] = vi.mocked(api.saveStrategy).mock.calls[0];
    const entry = definition.entry as {
      left: { source?: string };
      right: object;
    };
    expect(entry.left.source).toBe("hl2");
    expect(entry.right).not.toHaveProperty("source");
    // Entry and exit each have a condition 1: switching the entry's to ATR (no
    // source on the chart) leaves only the exit's source.
    const before = screen.getAllByLabelText("Condition 1 left source").length;
    fireEvent.change(
      screen.getAllByLabelText("Condition 1 left indicator")[0],
      {
        target: { value: "atr" },
      },
    );
    expect(screen.getAllByLabelText("Condition 1 left source")).toHaveLength(
      before - 1,
    );
  });

  it("saves a larger timeframe and leaves the run's own out", async () => {
    const api = fakeApi();
    renderScreen(api);
    fireEvent.change(
      screen.getAllByLabelText("Condition 1 right timeframe")[0],
      { target: { value: "1w" } },
    );
    fireEvent.click(screen.getByRole("button", { name: "Save and run" }));
    await waitFor(() => expect(api.saveStrategy).toHaveBeenCalled());
    const [, definition] = vi.mocked(api.saveStrategy).mock.calls[0];
    const entry = definition.entry as {
      left: object;
      right: { timeframe?: string };
    };
    expect(entry.right.timeframe).toBe("1w");
    expect(entry.left).not.toHaveProperty("timeframe");
  });

  it("refuses to mix currencies in one run", () => {
    renderScreen(fakeApi());
    fireEvent.click(screen.getByLabelText("005930"));
    expect(screen.getAllByText(/one currency/)[0]).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save and run" })).toBeDisabled();
  });

  it("sends Python code with its parameters and reports API errors", async () => {
    const api = fakeApi({
      saveStrategy: vi.fn(async () => {
        throw new Error("code does not compile: line 1: invalid syntax");
      }),
    });
    renderScreen(api);
    fireEvent.change(screen.getByDisplayValue("Rules"), {
      target: { value: "python" },
    });
    fireEvent.change(screen.getByLabelText("Strategy code"), {
      target: { value: "def on_bar(ctx) pass" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "does not compile",
    );
    expect(vi.mocked(api.saveStrategy).mock.calls[0][1]).toEqual({
      type: "python",
      code: "def on_bar(ctx) pass",
      params: { length: 14 },
    });
    expect(api.submit).not.toHaveBeenCalled();
  });

  it("loads a saved strategy into the form", async () => {
    renderScreen(fakeApi());
    const picker = await screen.findByDisplayValue("New strategy");
    await waitFor(() =>
      expect(within(picker).getAllByRole("option")).toHaveLength(2),
    );
    fireEvent.change(picker, { target: { value: strategy.strategy_id } });
    expect(screen.getByLabelText("Name")).toHaveValue(strategy.name);
    expect(screen.getAllByLabelText("Condition 1 comparison")[0]).toHaveValue(
      "cross_above",
    );
  });
  it("closes on Escape wherever the focus is", () => {
    const onClose = vi.fn();
    renderScreen(fakeApi(), vi.fn(), onClose);
    fireEvent.keyDown(window, { key: "Escape" });
    expect(onClose).toHaveBeenCalledTimes(1);
  });
  it("offers split-adjusted but not dividend-adjusted prices for Korean stocks", async () => {
    const api = fakeApi();
    renderScreen(api);
    fireEvent.click(screen.getByLabelText("AAPL"));
    fireEvent.click(screen.getByLabelText("005930"));
    const prices = screen.getByLabelText("Prices");
    expect(prices).toBeEnabled();
    expect(prices).toHaveValue("split_adjusted");
    const options = [...prices.querySelectorAll("option")].map((o) => o.value);
    expect(options).toEqual(["split_adjusted", "raw"]);
    fireEvent.click(screen.getByRole("button", { name: "Save and run" }));
    await waitFor(() => expect(api.submit).toHaveBeenCalled());
    expect(vi.mocked(api.submit).mock.calls[0][2]).toMatchObject({
      instrument_ids: ["kr:005930:xkrx:2026"],
      currency: "KRW",
      adjustment: "split_adjusted",
    });
  });
});
