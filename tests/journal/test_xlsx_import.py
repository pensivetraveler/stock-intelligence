"""ADR 0064 §3.1: .xlsx statements through the ADR 0011 import flow."""

from __future__ import annotations

import base64
import hashlib
import io
import zipfile
from collections.abc import Iterator
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from packages.contracts.validator import validate_document
from services.api.main import create_app
from services.journal.csv_import import StatementImportError, parse_timestamp
from services.journal.store import JournalStore
from services.journal.xlsx_import import decode_xlsx, read_xlsx
from tests.journal.xlsx_builder import (
    DATE,
    DATETIME_MINUTES,
    DATETIME_SECONDS,
    TIME_SECONDS,
    Cell,
    Sheet,
    build_xlsx,
)

NOW = datetime(2026, 10, 12, tzinfo=timezone.utc)
EPOCH = datetime(1899, 12, 30)


def serial(moment: datetime) -> str:
    delta = moment - EPOCH
    return str(Decimal(delta.days) + Decimal(delta.seconds) / Decimal(86400))


HEADER: list[Cell] = ["Executed At", "Symbol", "Action", "Quantity", "Price", "Fees", "Account"]


def statement_rows() -> list[list[Cell]]:
    return [
        HEADER,
        [
            ("n", serial(datetime(2026, 10, 9, 10, 15, 30)), DATETIME_SECONDS),
            "SYNTH",
            "Bought",
            ("n", "10"),
            ("n", "50.100000000000001"),
            ("n", "1"),
            ("n", "12345678"),
        ],
        [None] * 7,
        [
            ("n", serial(datetime(2026, 10, 9, 11, 30)), DATETIME_SECONDS),
            "SYNTH",
            ("inline", "Sold"),
            ("n", "-4"),
            ("n", "50.4"),
            ("n", "-0.5"),
            ("n", "12345678"),
        ],
    ]


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


# --- reader -----------------------------------------------------------------------------


def test_reads_dates_numbers_and_skips_blank_rows() -> None:
    names, sheet, columns, rows = read_xlsx(build_xlsx([Sheet("Fills", statement_rows())]), None, 1)

    assert (names, sheet) == (["Fills"], "Fills")
    assert columns == ["Executed At", "Symbol", "Action", "Quantity", "Price", "Fees", "Account"]
    assert len(rows) == 2
    assert rows[0]["Executed At"] == "2026-10-09 10:15:30"
    # Excel's 15 significant digits: float noise never reaches the Decimal.
    assert rows[0]["Price"] == "50.1"
    assert rows[1]["Action"] == "Sold"
    assert rows[1]["Quantity"] == "-4"


def test_time_shown_to_the_minute_stays_minute_precision() -> None:
    workbook = build_xlsx(
        [
            Sheet(
                "s",
                [
                    ["When", "Date", "Clock"],
                    [
                        ("n", serial(datetime(2026, 10, 9, 9, 31, 0)), DATETIME_MINUTES),
                        ("n", serial(datetime(2026, 10, 9)), DATE),
                        ("n", str(Decimal(9 * 3600 + 31 * 60 + 5) / 86400), TIME_SECONDS),
                    ],
                ],
            )
        ]
    )
    _, _, _, rows = read_xlsx(workbook, None, 1)

    assert rows == [{"When": "2026-10-09 09:31", "Date": "2026-10-09", "Clock": "09:31:05"}]
    assert parse_timestamp(rows[0]["When"], "Asia/Seoul", NOW)[1] == "minute"
    assert parse_timestamp(f"{rows[0]['Date']} {rows[0]['Clock']}", "Asia/Seoul", NOW) == (
        "2026-10-09T00:31:05Z",
        "exact",
    )


def test_1904_date_system() -> None:
    days_1904 = (datetime(2026, 10, 9) - datetime(1904, 1, 1)).days
    workbook = build_xlsx([Sheet("s", [["Date"], [("n", str(days_1904), DATE)]])], date1904=True)

    assert read_xlsx(workbook, None, 1)[3] == [{"Date": "2026-10-09"}]


def test_header_row_sheet_choice_and_merged_dates_fill_down() -> None:
    title: list[Cell] = ["체결내역 (계좌 1234-5678)"]
    rows: list[list[Cell]] = [
        title,
        ["체결일", "종목", "구분", "수량", "단가"],
        [("n", serial(datetime(2026, 10, 9)), DATE), "SYNTH", "매수", ("n", "3"), ("n", "50")],
        [None, "SYNTH", "매도", ("n", "3"), ("n", "51")],
    ]
    workbook = build_xlsx([Sheet("요약", [["x"]]), Sheet("체결", rows, merges=["A1:E1", "A3:A4"])])

    names, sheet, columns, data = read_xlsx(workbook, "체결", 2)

    assert names == ["요약", "체결"]
    assert sheet == "체결"
    assert columns == ["체결일", "종목", "구분", "수량", "단가"]
    assert [row["체결일"] for row in data] == ["2026-10-09", "2026-10-09"]
    assert [row["구분"] for row in data] == ["매수", "매도"]


def test_cells_under_an_unnamed_header_are_never_read() -> None:
    workbook = build_xlsx([Sheet("s", [["Symbol", None, "Side"], ["SYNTH", "1234567890", "Buy"]])])

    columns, rows = read_xlsx(workbook, None, 1)[2:]

    assert columns == ["Symbol", "Side"]
    assert rows == [{"Symbol": "SYNTH", "Side": "Buy"}]


@pytest.mark.parametrize(
    ("workbook", "sheet", "header_row", "message"),
    [
        (b"Date,Symbol\n", None, 1, "not an .xlsx workbook"),
        (build_xlsx([Sheet("s", [["A", "A"], ["1", "2"]])]), None, 1, "exactly once"),
        (build_xlsx([Sheet("s", [["A"]])]), "missing", 1, "no sheet named"),
        (build_xlsx([Sheet("s", [["A"], ["1"]])]), None, 3, "has no column names"),
        (build_xlsx([Sheet("s", [["A"], ["1"]], merges=["A1:A2"])]), None, 1, "into the data"),
        (
            build_xlsx([Sheet("s", [["A"]])], extra_xml='<!DOCTYPE x [<!ENTITY a "b">]>'),
            None,
            1,
            "DTD",
        ),
    ],
)
def test_unreadable_workbooks_are_refused(
    workbook: bytes, sheet: str | None, header_row: int, message: str
) -> None:
    with pytest.raises(StatementImportError, match=message):
        read_xlsx(workbook, sheet, header_row)


def test_zip_bomb_part_is_refused() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("xl/workbook.xml", b" " * 25_000_000)
    with pytest.raises(StatementImportError, match="too large"):
        read_xlsx(buffer.getvalue(), None, 1)


def test_decode_rejects_bad_base64_and_large_files() -> None:
    with pytest.raises(StatementImportError, match="base64"):
        decode_xlsx("not base64!")
    with pytest.raises(StatementImportError, match="larger than"):
        decode_xlsx(b64(b"x" * 1_000_001))


# --- API --------------------------------------------------------------------------------


@pytest.fixture
def journal_dir(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def client(journal_dir: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.delenv("SIW_DATA_DIR", raising=False)
    app = create_app(journal_store=JournalStore(journal_dir), clock=lambda: NOW)
    with TestClient(app) as test_client:
        yield test_client


def xlsx_body(workbook: bytes, **changes: Any) -> dict[str, Any]:
    values: dict[str, Any] = {
        "file_name": "statement.xlsx",
        "file_format": "xlsx",
        "content": b64(workbook),
        "broker_label": "Example Broker",
    }
    values.update(changes)
    return values


def test_xlsx_preview_and_commit_use_the_statement_ledger(
    client: TestClient, journal_dir: Path
) -> None:
    workbook = build_xlsx([Sheet("Fills", statement_rows())])

    preview = client.post("/v1/imports/trades/preview", json=xlsx_body(workbook))
    first = client.post("/v1/imports/trades/commit", json=xlsx_body(workbook))
    again = client.post("/v1/imports/trades/commit", json=xlsx_body(workbook))

    assert preview.status_code == 200, preview.text
    document = preview.json()
    validate_document(document)
    assert document["file_format"] == "xlsx"
    assert document["sheets"] == ["Fills"]
    assert (document["sheet"], document["header_row"]) == ("Fills", 1)
    assert document["file_sha256"] == hashlib.sha256(workbook).hexdigest()
    assert document["summary"]["new"] == 2
    assert document["mapping"]["executed_at"] == "Executed At"
    assert document["mapping"]["side"] == "Action"
    assert "12345678" not in preview.text
    assert first.status_code == 201
    assert (again.status_code, again.json()) == (200, first.json())
    executions = client.get("/v1/trades/imported").json()["executions"]
    assert [(item["side"], item["quantity"], item["price"]) for item in executions] == [
        ("buy", "10", "50.1"),
        ("sell", "4", "50.4"),
    ]
    assert {item["verification_status"] for item in executions} == {"statement_imported"}
    assert b"12345678" not in (journal_dir / "journal.sqlite3").read_bytes()


def test_xlsx_errors_are_422(client: TestClient) -> None:
    bad = client.post(
        "/v1/imports/trades/preview", json=xlsx_body(b"plain text", content=b64(b"plain"))
    )
    wrong_sheet = client.post(
        "/v1/imports/trades/preview",
        json=xlsx_body(build_xlsx([Sheet("Fills", statement_rows())]), sheet="Other"),
    )
    header_row = client.post(
        "/v1/imports/trades/preview",
        json=xlsx_body(build_xlsx([Sheet("Fills", statement_rows())]), header_row=99),
    )

    assert (bad.status_code, bad.json()["error"]["code"]) == (422, "invalid_import")
    assert wrong_sheet.status_code == 422
    assert header_row.status_code == 422


def test_large_csv_text_is_still_refused(client: TestClient) -> None:
    response = client.post(
        "/v1/imports/trades/preview",
        json={
            "file_name": "big.csv",
            "broker_label": "Example Broker",
            "content": "a" * 1_000_001,
        },
    )

    assert response.status_code == 422


def test_korean_side_words_and_year_first_dates() -> None:
    assert parse_timestamp("2026/10/09 09:31:05", "Asia/Seoul", NOW) == (
        "2026-10-09T00:31:05Z",
        "exact",
    )
    assert parse_timestamp("2026.10.09 09:31", "Asia/Seoul", NOW)[1] == "minute"
    from services.journal.csv_import import _side

    assert [_side(word) for word in ("매수", "현금매도", "신용매수")] == ["buy", "sell", "buy"]
