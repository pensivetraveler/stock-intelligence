"""Build small .xlsx workbooks in memory for import tests (no Excel library needed)."""

from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass, field
from xml.sax.saxutils import escape

# Cell value: str -> shared string, ("n", text, style) -> number with a style index,
# ("inline", text) -> inline string, ("f", text) -> formula with a cached number.
Cell = str | tuple[str, str] | tuple[str, str, int] | None

# Style indexes this builder writes into styles.xml.
GENERAL, DATE, DATETIME_SECONDS, DATETIME_MINUTES, TIME_SECONDS = 0, 1, 2, 3, 4


@dataclass
class Sheet:
    name: str
    rows: list[list[Cell]]
    merges: list[str] = field(default_factory=list)


def _column(index: int) -> str:
    letters = ""
    index += 1
    while index:
        index, remainder = divmod(index - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters


def build_xlsx(sheets: list[Sheet], *, date1904: bool = False, extra_xml: str = "") -> bytes:
    shared: list[str] = []
    sheet_parts: list[str] = []
    for sheet in sheets:
        rows_xml = []
        for row_index, row in enumerate(sheet.rows, start=1):
            cells = []
            for col_index, value in enumerate(row):
                ref = f"{_column(col_index)}{row_index}"
                if value is None:
                    continue
                if isinstance(value, str):
                    if value not in shared:
                        shared.append(value)
                    cells.append(f'<c r="{ref}" t="s"><v>{shared.index(value)}</v></c>')
                elif value[0] == "n":
                    style = value[2] if len(value) == 3 else GENERAL  # type: ignore[misc]
                    cells.append(f'<c r="{ref}" s="{style}"><v>{value[1]}</v></c>')
                elif value[0] == "inline":
                    cells.append(
                        f'<c r="{ref}" t="inlineStr"><is><t>{escape(value[1])}</t></is></c>'
                    )
                elif value[0] == "f":
                    cells.append(f'<c r="{ref}"><f>1+1</f><v>{value[1]}</v></c>')
            rows_xml.append(f'<row r="{row_index}">{"".join(cells)}</row>')
        merges = (
            f'<mergeCells count="{len(sheet.merges)}">'
            + "".join(f'<mergeCell ref="{ref}"/>' for ref in sheet.merges)
            + "</mergeCells>"
            if sheet.merges
            else ""
        )
        sheet_parts.append(
            '<?xml version="1.0" encoding="UTF-8"?>'
            f'{extra_xml}<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f"<sheetData>{''.join(rows_xml)}</sheetData>{merges}</worksheet>"
        )
    workbook = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        + ('<workbookPr date1904="1"/>' if date1904 else "")
        + "<sheets>"
        + "".join(
            f'<sheet name="{escape(sheet.name)}" sheetId="{i}" r:id="rId{i}"/>'
            for i, sheet in enumerate(sheets, start=1)
        )
        + "</sheets></workbook>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(
            f'<Relationship Id="rId{i}" Type="worksheet" Target="worksheets/sheet{i}.xml"/>'
            for i in range(1, len(sheets) + 1)
        )
        + "</Relationships>"
    )
    styles = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<numFmts count="2"><numFmt numFmtId="164" formatCode="yyyy\\-mm\\-dd hh:mm:ss"/>'
        '<numFmt numFmtId="165" '
        'formatCode="[$-412]yyyy&quot;년&quot; m&quot;월&quot; d&quot;일&quot; h:mm"/></numFmts>'
        '<cellXfs count="5"><xf numFmtId="0"/><xf numFmtId="14"/><xf numFmtId="164"/>'
        '<xf numFmtId="165"/><xf numFmtId="21"/></cellXfs></styleSheet>'
    )
    strings = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        + "".join(f"<si><t>{escape(text)}</t></si>" for text in shared)
        + "</sst>"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("xl/workbook.xml", workbook)
        archive.writestr("xl/_rels/workbook.xml.rels", rels)
        archive.writestr("xl/styles.xml", styles)
        archive.writestr("xl/sharedStrings.xml", strings)
        for i, part in enumerate(sheet_parts, start=1):
            archive.writestr(f"xl/worksheets/sheet{i}.xml", part)
    return buffer.getvalue()
