import type { ImportPreviewResponse } from "@siw/contracts/types";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it, vi } from "vitest";

import { ImportPanel } from "./ImportPanel";
import type { MarketApi, StatementImportRequest } from "./market-api";

const preview = JSON.parse(
  readFileSync(
    resolve(
      import.meta.dirname,
      "../../../tests/fixtures/contracts/valid/import-preview-response.json",
    ),
    "utf8",
  ),
) as ImportPreviewResponse;

describe("ImportPanel with an Excel workbook (ADR 0064 §3.1)", () => {
  it("sends the workbook as base64 and lets the user pick the sheet and header row", async () => {
    const requests: StatementImportRequest[] = [];
    const api = {
      previewImport: vi.fn((request: StatementImportRequest) => {
        requests.push(request);
        return Promise.resolve({
          ...preview,
          file_format: "xlsx",
          sheets: ["요약", "체결"],
          sheet: request.sheet ?? "요약",
          header_row: request.header_row ?? 1,
        } satisfies ImportPreviewResponse);
      }),
    } as unknown as MarketApi;
    render(<ImportPanel api={api} onImported={() => {}} />);

    const workbook = new File(
      [new Uint8Array([0x50, 0x4b, 0x03, 0x04])],
      "체결내역.xlsx",
    );
    fireEvent.change(screen.getByLabelText("CSV or .xlsx file"), {
      target: { files: [workbook] },
    });
    fireEvent.change(screen.getByLabelText(/Broker label/), {
      target: { value: "키움" },
    });
    // A workbook has no delimiter; it has a sheet and a header row instead.
    await waitFor(() =>
      expect(screen.getByLabelText("Header row")).toBeInTheDocument(),
    );
    expect(screen.queryByLabelText("Delimiter")).not.toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Header row"), {
      target: { value: "2" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Preview" }));

    await waitFor(() => expect(requests).toHaveLength(1));
    expect(requests[0]).toMatchObject({
      file_name: "체결내역.xlsx",
      file_format: "xlsx",
      content: "UEsDBA==",
      sheet: null,
      header_row: 2,
      mapping: null,
    });

    const sheet = await screen.findByLabelText("Sheet");
    await waitFor(() => expect(sheet).toBeEnabled());
    fireEvent.change(sheet, { target: { value: "체결" } });
    await waitFor(() => expect(requests).toHaveLength(2));
    expect(requests[1]).toMatchObject({ sheet: "체결", header_row: 2 });
  });

  it("keeps sending a CSV as text with its delimiter", async () => {
    const requests: StatementImportRequest[] = [];
    const api = {
      previewImport: vi.fn((request: StatementImportRequest) => {
        requests.push(request);
        return Promise.resolve(preview);
      }),
    } as unknown as MarketApi;
    render(<ImportPanel api={api} onImported={() => {}} />);

    fireEvent.change(screen.getByLabelText("CSV or .xlsx file"), {
      target: {
        files: [
          new File(["Symbol\nSYNTH\n"], "fills.csv", { type: "text/csv" }),
        ],
      },
    });
    fireEvent.change(screen.getByLabelText(/Broker label/), {
      target: { value: "Example Broker" },
    });
    const button = screen.getByRole("button", { name: "Preview" });
    await waitFor(() => expect(button).toBeEnabled());
    fireEvent.click(button);

    await waitFor(() => expect(requests).toHaveLength(1));
    expect(requests[0].content).toBe("Symbol\nSYNTH\n");
    expect(requests[0].delimiter).toBe(",");
    expect(requests[0]).not.toHaveProperty("file_format");
  });
});
