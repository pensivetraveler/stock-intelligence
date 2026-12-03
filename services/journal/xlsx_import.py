"""Read one sheet of an Excel workbook (.xlsx) into the same rows the CSV import uses.

ADR 0064 §3.1: an .xlsx statement goes through the ADR 0011 preview, mapping,
duplicate-review and commit flow unchanged; only the parser differs. No LLM.

Reading rules (each one is tested):

- Only the standard library reads the file: it is a zip of XML parts. Declared and
  actual part sizes are capped (zip bombs), and any part with a DTD is refused, so
  entity expansion never runs.
- The user picks the sheet (default: the first) and the header row (default: 1).
  Columns are the header cells that have a name; cells under an unnamed header are
  never read, like unmapped CSV columns. A name used twice is refused.
- A merged range gives every cell in it the top-left value, so a date merged down
  several rows fills each row. A range that crosses from the header into the data is
  refused.
- Numbers keep the text Excel stored, rounded to Excel's 15 significant digits, so
  binary-float noise (12.300000000000001) never reaches a Decimal.
- A number with a date or time format becomes ISO text: `YYYY-MM-DD`, `HH:MM[:SS]` or
  both. Seconds are written only when the cell's format shows them, so a time shown
  to the minute stays minute-precision.
- Fully empty rows are skipped, as the CSV reader skips blank lines. Formulas use the
  value Excel last saved; one without a saved value reads as empty.
"""

from __future__ import annotations

import base64
import binascii
import io
import posixpath
import re
import zipfile
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from xml.etree import ElementTree

from services.journal.csv_import import MAX_FILE_BYTES, MAX_ROWS, StatementImportError

MAX_PART_BYTES = 20_000_000
MAX_TOTAL_BYTES = 40_000_000
MAX_COLUMNS = 200
MAX_HEADER_ROW = 50
# Base64 of a MAX_FILE_BYTES workbook, with padding.
MAX_XLSX_BASE64 = (MAX_FILE_BYTES + 2) // 3 * 4


def decode_xlsx(content: str) -> bytes:
    """The workbook bytes the browser sent as base64."""
    try:
        data = base64.b64decode(content, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise StatementImportError("the .xlsx content is not valid base64") from exc
    if not data:
        raise StatementImportError("the file is empty")
    if len(data) > MAX_FILE_BYTES:
        raise StatementImportError(
            f"files larger than {MAX_FILE_BYTES // 1000} KB are not supported"
        )
    return data


_MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_PKG_REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
_CELL_REF = re.compile(r"^([A-Z]{1,3})(\d+)$")

# Built-in number formats that show a date or time (ECMA-376 §18.8.30).
_BUILTIN_FORMATS = {
    14: "mm-dd-yy",
    15: "d-mmm-yy",
    16: "d-mmm",
    17: "mmm-yy",
    18: "h:mm AM/PM",
    19: "h:mm:ss AM/PM",
    20: "h:mm",
    21: "h:mm:ss",
    22: "m/d/yy h:mm",
    45: "mm:ss",
    46: "[h]:mm:ss",
    47: "mmss.0",
}


class _Workbook:
    def __init__(self, data: bytes) -> None:
        if not zipfile.is_zipfile(io.BytesIO(data)):
            raise StatementImportError(
                "the file is not an .xlsx workbook (old .xls and password-protected files "
                "are not supported; save it as .xlsx or CSV)"
            )
        self._zip = zipfile.ZipFile(io.BytesIO(data))
        self._read_total = 0

    def part(self, name: str) -> ElementTree.Element | None:
        try:
            info = self._zip.getinfo(name)
        except KeyError:
            return None
        if info.file_size > MAX_PART_BYTES:
            raise StatementImportError("the workbook is too large to read")
        with self._zip.open(info) as handle:
            raw = handle.read(MAX_PART_BYTES + 1)
        self._read_total += len(raw)
        if len(raw) > MAX_PART_BYTES or self._read_total > MAX_TOTAL_BYTES:
            raise StatementImportError("the workbook is too large to read")
        if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
            raise StatementImportError("the workbook contains a DTD, which is not allowed")
        try:
            return ElementTree.fromstring(raw)
        except ElementTree.ParseError as exc:
            raise StatementImportError(f"the workbook part {name} is not valid XML") from exc


def _text_of(element: ElementTree.Element | None) -> str:
    """Text of a string item, without phonetic (furigana) runs."""
    if element is None:
        return ""
    parts: list[str] = []
    for child in element:
        if child.tag == f"{_MAIN}t":
            parts.append(child.text or "")
        elif child.tag == f"{_MAIN}r":
            parts.extend(t.text or "" for t in child.iter(f"{_MAIN}t"))
    return "".join(parts)


def _column_index(letters: str) -> int:
    index = 0
    for letter in letters:
        index = index * 26 + (ord(letter) - 64)
    return index - 1


def _range(ref: str) -> tuple[int, int, int, int]:
    """(first row, first col, last row, last col), zero-based, of `A1:B3`."""
    start, _, end = ref.partition(":")
    end = end or start
    first, last = _CELL_REF.match(start), _CELL_REF.match(end)
    if first is None or last is None:
        raise StatementImportError(f"unreadable merged range: {ref}")
    return (
        int(first.group(2)) - 1,
        _column_index(first.group(1)),
        int(last.group(2)) - 1,
        _column_index(last.group(1)),
    )


def _strip_format(code: str) -> str:
    """Format code without quoted text, escapes and colour/locale brackets."""
    code = re.sub(r'"[^"]*"', "", code)
    code = re.sub(r"\\.", "", code)
    code = re.sub(r"\[(?![hms]+\])[^\]]*\]", "", code, flags=re.IGNORECASE)
    return code.split(";")[0].lower()


def _date_kind(code: str) -> tuple[bool, bool, bool] | None:
    """(shows date, shows time, shows seconds), or None when not a date/time format."""
    stripped = _strip_format(code)
    if not stripped or "general" in stripped or not re.search(r"[ydhms]", stripped):
        return None
    has_time = bool(re.search(r"[hs]", stripped))
    has_date = bool(re.search(r"[yd]", stripped)) or (not has_time and "m" in stripped)
    return has_date, has_time, "s" in stripped


def _number_text(raw: str) -> str:
    try:
        value = Decimal(raw)
    except InvalidOperation:
        return raw
    if not value.is_finite():
        return raw
    if value != 0:
        digits = len(value.as_tuple().digits)
        if digits > 15:
            value = round(value, 15 - value.adjusted() - 1)
    text = format(value.normalize(), "f")
    return text


def _serial_text(raw: str, kind: tuple[bool, bool, bool], date1904: bool) -> str:
    shows_date, shows_time, shows_seconds = kind
    try:
        serial = Decimal(raw)
    except InvalidOperation:
        return raw
    base = datetime(1904, 1, 1) if date1904 else datetime(1899, 12, 30)
    days = int(serial)
    seconds = int((serial - days) * 86400 + Decimal("0.5"))
    moment = base + timedelta(days=days, seconds=seconds)
    clock = moment.strftime("%H:%M:%S" if shows_seconds else "%H:%M")
    if not shows_date or (days == 0 and shows_time):
        return clock
    if not shows_time:
        return moment.strftime("%Y-%m-%d")
    return f"{moment.strftime('%Y-%m-%d')} {clock}"


def _sheet_paths(book: _Workbook) -> tuple[list[tuple[str, str]], bool]:
    workbook = book.part("xl/workbook.xml")
    rels = book.part("xl/_rels/workbook.xml.rels")
    if workbook is None or rels is None:
        raise StatementImportError("the workbook has no sheets")
    targets = {rel.get("Id"): rel.get("Target", "") for rel in rels.iter(f"{_PKG_REL}Relationship")}
    sheets: list[tuple[str, str]] = []
    for sheet in workbook.iter(f"{_MAIN}sheet"):
        target = targets.get(sheet.get(f"{_REL}id"))
        if not target:
            continue
        path = target.lstrip("/") if target.startswith("/") else posixpath.join("xl", target)
        sheets.append((sheet.get("name", ""), posixpath.normpath(path)))
    if not sheets:
        raise StatementImportError("the workbook has no sheets")
    properties = workbook.find(f"{_MAIN}workbookPr")
    date1904 = properties is not None and properties.get("date1904") in ("1", "true")
    return sheets, date1904


def _styles(book: _Workbook) -> list[tuple[bool, bool, bool] | None]:
    styles = book.part("xl/styles.xml")
    if styles is None:
        return []
    custom = {
        int(item.get("numFmtId", "-1")): item.get("formatCode", "")
        for item in styles.iter(f"{_MAIN}numFmt")
    }
    kinds: list[tuple[bool, bool, bool] | None] = []
    cell_xfs = styles.find(f"{_MAIN}cellXfs")
    for xf in cell_xfs if cell_xfs is not None else []:
        number_format = int(xf.get("numFmtId", "0"))
        code = custom.get(number_format, _BUILTIN_FORMATS.get(number_format, ""))
        kinds.append(_date_kind(code) if code else None)
    return kinds


def read_xlsx(
    data: bytes, sheet: str | None, header_row: int
) -> tuple[list[str], str, list[str], list[dict[str, str]]]:
    """Sheet names, the sheet read, its columns, and its data rows as text cells."""
    if not 1 <= header_row <= MAX_HEADER_ROW:
        raise StatementImportError(f"the header row must be between 1 and {MAX_HEADER_ROW}")
    book = _Workbook(data)
    sheets, date1904 = _sheet_paths(book)
    names = [name for name, _ in sheets]
    if sheet is None:
        chosen_name, path = sheets[0]
    else:
        found = [entry for entry in sheets if entry[0] == sheet]
        if not found:
            raise StatementImportError(f"the workbook has no sheet named {sheet!r}")
        chosen_name, path = found[0]
    shared_root = book.part("xl/sharedStrings.xml")
    shared = (
        [_text_of(item) for item in shared_root.iter(f"{_MAIN}si")]
        if shared_root is not None
        else []
    )
    kinds = _styles(book)
    root = book.part(path)
    if root is None:
        raise StatementImportError(f"sheet {chosen_name!r} is missing from the workbook")

    cells: dict[int, dict[int, str]] = {}
    next_row = 0
    for row in root.iter(f"{_MAIN}row"):
        row_index = int(row.get("r", next_row + 1)) - 1
        next_row = row_index + 1
        next_col = 0
        for cell in row.iter(f"{_MAIN}c"):
            ref = _CELL_REF.match(cell.get("r", ""))
            col_index = _column_index(ref.group(1)) if ref else next_col
            next_col = col_index + 1
            if col_index >= MAX_COLUMNS:
                raise StatementImportError(
                    f"sheets wider than {MAX_COLUMNS} columns are not supported"
                )
            kind = cell.get("t", "n")
            value = cell.find(f"{_MAIN}v")
            raw = value.text if value is not None and value.text is not None else ""
            if kind == "s":
                try:
                    text = shared[int(raw)]
                except (ValueError, IndexError) as exc:
                    raise StatementImportError("the workbook has a broken shared string") from exc
            elif kind == "inlineStr":
                text = _text_of(cell.find(f"{_MAIN}is"))
            elif kind == "b":
                text = "TRUE" if raw == "1" else "FALSE"
            elif kind in ("str", "e", "d"):
                text = raw
            elif raw:
                style = int(cell.get("s", "0"))
                date_kind = kinds[style] if style < len(kinds) else None
                text = _serial_text(raw, date_kind, date1904) if date_kind else _number_text(raw)
            else:
                text = ""
            text = text.strip()
            if text:
                cells.setdefault(row_index, {})[col_index] = text
        if len(cells) > MAX_ROWS + MAX_HEADER_ROW + 1:
            raise StatementImportError(f"files with more than {MAX_ROWS} rows are not supported")

    header = header_row - 1
    merges = root.find(f"{_MAIN}mergeCells")
    for merge in merges if merges is not None else []:
        first_row, first_col, last_row, last_col = _range(merge.get("ref", ""))
        if first_row <= header < last_row:
            raise StatementImportError(
                f"merged range {merge.get('ref')} runs from the header row into the data"
            )
        if last_row - first_row > MAX_ROWS or last_col >= MAX_COLUMNS:
            raise StatementImportError(f"merged range {merge.get('ref')} is too large")
        top_left = cells.get(first_row, {}).get(first_col)
        if top_left is None:
            continue
        for row_index in range(first_row, last_row + 1):
            for col_index in range(first_col, last_col + 1):
                cells.setdefault(row_index, {})[col_index] = top_left

    named = sorted(cells.get(header, {}).items())
    columns = [name for _, name in named]
    if not columns:
        raise StatementImportError(f"row {header_row} of sheet {chosen_name!r} has no column names")
    if len(set(columns)) != len(columns):
        raise StatementImportError("the header row must name every column exactly once")
    rows: list[dict[str, str]] = []
    for row_index in sorted(index for index in cells if index > header):
        values = {name: cells[row_index].get(col, "") for col, name in named}
        if not any(values.values()):
            continue
        if len(rows) == MAX_ROWS:
            raise StatementImportError(f"files with more than {MAX_ROWS} rows are not supported")
        rows.append(values)
    return names, chosen_name, columns, rows


__all__ = ["MAX_HEADER_ROW", "MAX_XLSX_BASE64", "decode_xlsx", "read_xlsx"]
