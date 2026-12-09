"""Webull desktop Level 2 screen capture + local OCR: a time-limited personal trial (ADR 0065).

The user approved this on 2026-12-04 for personal use only, to judge whether paying for an
order-book API is worth it. The trial runs 2026-12-07..2026-12-18 and the script refuses to
capture outside it. The data is its own source (`webull_screen_ocr`); its time is the
capture time, which is only approximate. Nothing here feeds the runner or the screening.

Nothing leaves this Mac: `screencapture` grabs one window, Apple Vision reads it
(`vision_ocr.swift`, compiled on first use), and the rows go to a local SQLite file. The
script never touches Webull credentials; the user signs in to Webull themself.

Commands (run with `python3 scripts/webull_l2/webull_l2.py <command> -h` for options):

  windows               list on-screen Webull windows (needs Screen Recording permission)
  once                  capture and read one frame now, to check the layout (any day until the end)
  ocr <image>           read an existing screenshot (no capture)
  run                   capture every N seconds during the regular session, trial days only
  report                captures and parse results per day
  purge-images          delete the kept screenshots (run after the trial)

A template (JSON) maps the panel's columns to fields once the real layout is known:
  {"columns": [{"field": "bid_mpid", "x0": 0.00, "x1": 0.16}, ...], "min_confidence": 0.3}
Fields: bid_mpid, bid_price, bid_size, bid_orders, ask_mpid, ask_price, ask_size, ask_orders.
Without a template each row is split at the panel's middle into a bid half and an ask half
(`auto_left_right`), which is a guess until a real screenshot confirms the layout.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
import time
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

SOURCE_ID = "webull_screen_ocr"
TIME_PRECISION = "capture_time_approx"
TRIAL_START = date(2026, 12, 7)
TRIAL_END = date(2026, 12, 18)  # inclusive; ADR 0065
NEW_YORK = ZoneInfo("America/New_York")
HERE = Path(__file__).resolve().parent
SWIFT_SOURCE = HERE / "vision_ocr.swift"
DEFAULT_DATA_DIR = Path.home() / "Library" / "Application Support" / "siw-webull-l2-trial"
FIELDS = (
    "bid_mpid",
    "bid_price",
    "bid_size",
    "bid_orders",
    "ask_mpid",
    "ask_price",
    "ask_size",
    "ask_orders",
)
PRICE = re.compile(r"^\$?\d{1,3}(,\d{3})?\d{0,3}\.\d{2,4}$")
SIZE = re.compile(r"^\d{1,3}(,\d{3})*(\.\d+)?[KkMm]?$|^\d+(\.\d+)?[KkMm]?$")
MPID = re.compile(r"^[A-Z]{2,5}$")
SCHEMA = """
CREATE TABLE IF NOT EXISTS captures (
    id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL,
    time_precision TEXT NOT NULL,
    captured_at_utc TEXT NOT NULL,
    symbol TEXT NOT NULL,
    window_id INTEGER,
    image_path TEXT,
    image_sha256 TEXT,
    ocr_ms INTEGER,
    ocr_json TEXT NOT NULL,
    parse_mode TEXT NOT NULL,
    parse_status TEXT NOT NULL,
    levels_json TEXT NOT NULL,
    note TEXT
);
CREATE INDEX IF NOT EXISTS captures_time ON captures(captured_at_utc);
"""


class TrialError(RuntimeError):
    """A capture was asked for outside the approved trial, or a tool is missing."""


# --- reading OCR output -------------------------------------------------------------------


@dataclass(frozen=True)
class Box:
    text: str
    confidence: float
    x: float
    y: float
    w: float
    h: float

    @property
    def center_x(self) -> float:
        return self.x + self.w / 2

    @property
    def center_y(self) -> float:
        return self.y + self.h / 2


def clean_number_text(text: str) -> str:
    """Drop a stray trailing '.', '-' or ',' Vision adds to a number ("0.1680." seen 2026-12-07)."""
    if any(ch.isdigit() for ch in text):
        return text.rstrip(".-,") or text
    return text


def boxes_of(ocr: dict[str, Any], min_confidence: float = 0.0) -> list[Box]:
    out = []
    for item in ocr.get("items", []):
        text = str(item.get("text", "")).strip()
        confidence = float(item.get("confidence", 0))
        if not text or confidence < min_confidence:
            continue
        # Vision may read "NSDQ 150.96" as one box; split on spaces, sharing the width.
        parts = text.split()
        width = float(item["w"]) / max(1, len(text))
        offset = 0.0
        for part in parts:
            start = text.index(part, int(offset))
            out.append(
                Box(
                    clean_number_text(part),
                    confidence,
                    float(item["x"]) + start * width,
                    float(item["y"]),
                    len(part) * width,
                    float(item["h"]),
                )
            )
            offset = start + len(part)
    return out


def rows_of(boxes: Sequence[Box]) -> list[list[Box]]:
    """Group boxes into screen rows by their vertical centre, top to bottom."""
    if not boxes:
        return []
    heights = sorted(box.h for box in boxes)
    tolerance = heights[len(heights) // 2] * 0.5
    rows: list[list[Box]] = []
    for box in sorted(boxes, key=lambda b: b.center_y):
        if rows and abs(rows[-1][0].center_y - box.center_y) <= tolerance:
            rows[-1].append(box)
        else:
            rows.append([box])
    return [sorted(row, key=lambda b: b.x) for row in rows]


def number(text: str) -> Decimal | None:
    """A price or size as shown: "150.98", "$150.98", "1,250", "3.2K", "1.1M"."""
    cleaned = text.replace(",", "").replace("$", "").strip()
    scale = Decimal(1)
    if cleaned[-1:] in "KkMm" and cleaned[:-1]:
        scale = Decimal(1000) if cleaned[-1] in "Kk" else Decimal(1_000_000)
        cleaned = cleaned[:-1]
    try:
        return Decimal(cleaned) * scale
    except InvalidOperation:
        return None


def _side(cells: Sequence[Box]) -> dict[str, Any] | None:
    """One side of a row read by shape: an MPID, a price (has decimals), a size."""
    mpid = next((c.text for c in cells if MPID.match(c.text)), None)
    price = next((c.text for c in cells if PRICE.match(c.text)), None)
    size = next(
        (c.text for c in cells if c.text != price and SIZE.match(c.text) and "." not in c.text),
        None,
    ) or next((c.text for c in cells if c.text != price and SIZE.match(c.text)), None)
    if price is None:
        return None
    return {
        "mpid": mpid,
        "price": str(number(price)),
        "size": None if size is None else str(number(size)),
        "size_text": size,
        "price_text": price,
    }


def parse_auto(ocr: dict[str, Any], min_confidence: float = 0.3) -> dict[str, Any]:
    """Split each row at the panel's middle: left = bids, right = asks (a guess)."""
    middle = float(ocr.get("width", 0)) / 2
    bids, asks = [], []
    for row in rows_of(boxes_of(ocr, min_confidence)):
        bid = _side([c for c in row if c.center_x < middle])
        ask = _side([c for c in row if c.center_x >= middle])
        if bid:
            bids.append(bid)
        if ask:
            asks.append(ask)
    status = "parsed" if bids or asks else "no_levels"
    return {"mode": "auto_left_right", "status": status, "bids": bids, "asks": asks}


def parse_template(ocr: dict[str, Any], template: dict[str, Any]) -> dict[str, Any]:
    """Assign each box to the template column its centre falls in, row by row."""
    width = float(ocr.get("width", 0)) or 1.0
    columns = template["columns"]
    for column in columns:
        if column["field"] not in FIELDS:
            raise ValueError(f"unknown template field {column['field']!r}")
    bids, asks = [], []
    for row in rows_of(boxes_of(ocr, float(template.get("min_confidence", 0.3)))):
        values: dict[str, str] = {}
        for box in row:
            share = box.center_x / width
            for column in columns:
                if column["x0"] <= share < column["x1"]:
                    field = column["field"]
                    values[field] = f"{values[field]} {box.text}" if field in values else box.text
        for side, out in (("bid", bids), ("ask", asks)):
            price = values.get(f"{side}_price")
            if price is None or not PRICE.match(price):
                continue
            size = values.get(f"{side}_size")
            orders = values.get(f"{side}_orders")
            out.append(
                {
                    "mpid": values.get(f"{side}_mpid"),
                    "price": str(number(price)),
                    "size": None if size is None or number(size) is None else str(number(size)),
                    "orders": None
                    if orders is None or number(orders) is None
                    else str(number(orders)),
                    "price_text": price,
                    "size_text": size,
                }
            )
    status = "parsed" if bids or asks else "no_levels"
    return {"mode": "template", "status": status, "bids": bids, "asks": asks}


def parse(ocr: dict[str, Any], template: dict[str, Any] | None) -> dict[str, Any]:
    return parse_auto(ocr) if template is None else parse_template(ocr, template)


# --- the trial window ---------------------------------------------------------------------


def check_trial_day(now_utc: datetime, *, layout_check: bool = False) -> None:
    """Captures run on trial days only; a layout check (`once`) is allowed before the start."""
    today = now_utc.astimezone(NEW_YORK).date()
    if today > TRIAL_END:
        raise TrialError(
            f"the trial ended on {TRIAL_END.isoformat()} (ADR 0065); run purge-images and report"
        )
    if today < TRIAL_START and not layout_check:
        raise TrialError(f"the trial starts on {TRIAL_START.isoformat()} (ADR 0065)")


def regular_session(now_utc: datetime) -> tuple[datetime, datetime] | None:
    """Today's regular session in UTC from the shared calendar (early closes included)."""
    sys.path.insert(0, str(HERE.parent.parent))
    from services.market_data.calendar import UsEquityCalendar

    window = UsEquityCalendar("XNAS").window_for_date(now_utc.astimezone(NEW_YORK).date())
    return None if window is None else (window.regular_open_utc, window.regular_close_utc)


# --- tools on this Mac --------------------------------------------------------------------


def vision_binary(data_dir: Path) -> Path:
    """Compile vision_ocr.swift once (and again when the source changes)."""
    binary = data_dir / "bin" / "vision_ocr"
    if binary.exists() and binary.stat().st_mtime >= SWIFT_SOURCE.stat().st_mtime:
        return binary
    binary.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        ["swiftc", "-O", str(SWIFT_SOURCE), "-o", str(binary)], capture_output=True, text=True
    )
    if result.returncode != 0:
        raise TrialError(f"could not compile vision_ocr.swift: {result.stderr.strip()[:400]}")
    return binary


def run_json(command: Sequence[str]) -> Any:
    result = subprocess.run(list(command), capture_output=True, text=True)
    if result.returncode != 0:
        raise TrialError(f"{Path(command[0]).name} failed: {result.stderr.strip()[:400]}")
    return json.loads(result.stdout)


def webull_windows(binary: Path, owner: str = "Webull") -> list[dict[str, Any]]:
    return list(run_json([str(binary), "windows", owner]))


def pick_window(windows: Sequence[dict[str, Any]], title: str | None) -> dict[str, Any]:
    chosen = [w for w in windows if title is None or title.lower() in str(w["title"]).lower()]
    if not chosen:
        raise TrialError(
            "no matching Webull window on screen; open the Level 2 panel, keep it visible, and "
            "allow Screen Recording for this terminal (System Settings > Privacy & Security)"
        )
    if len(chosen) > 1 and title is None:
        names = ", ".join(f"{w['id']}:{w['title']!r}" for w in chosen)
        raise TrialError(f"several Webull windows ({names}); pass --window-id or --title")
    return chosen[0]


def capture_window(window_id: int, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        ["screencapture", "-x", "-o", "-l", str(window_id), str(path)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0 or not path.exists():
        raise TrialError(f"screencapture failed: {result.stderr.strip()[:200]}")


# --- storage ------------------------------------------------------------------------------


def open_store(data_dir: Path) -> sqlite3.Connection:
    data_dir.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(data_dir / "webull_l2.sqlite3")
    connection.executescript(SCHEMA)
    return connection


def store(
    connection: sqlite3.Connection,
    *,
    captured_at: datetime,
    symbol: str,
    window_id: int | None,
    image: Path | None,
    ocr: dict[str, Any],
    ocr_ms: int,
    parsed: dict[str, Any],
    note: str | None = None,
) -> int:
    digest = None if image is None else hashlib.sha256(image.read_bytes()).hexdigest()
    cursor = connection.execute(
        "INSERT INTO captures (source_id, time_precision, captured_at_utc, symbol, window_id,"
        " image_path, image_sha256, ocr_ms, ocr_json, parse_mode, parse_status, levels_json,"
        " note) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            SOURCE_ID,
            TIME_PRECISION,
            captured_at.astimezone(timezone.utc).isoformat(timespec="milliseconds"),
            symbol.upper(),
            window_id,
            None if image is None else str(image),
            digest,
            ocr_ms,
            json.dumps(ocr, separators=(",", ":")),
            parsed["mode"],
            parsed["status"],
            json.dumps({"bids": parsed["bids"], "asks": parsed["asks"]}, separators=(",", ":")),
            note,
        ),
    )
    connection.commit()
    return int(cursor.lastrowid or 0)


# --- commands -----------------------------------------------------------------------------


def load_template(path: str | None) -> dict[str, Any] | None:
    return None if path is None else dict(json.loads(Path(path).read_text()))


STRIP_HEIGHT = 520  # pixels; about 13 rows of the Webull panel on a Retina screen
STRIP_OVERLAP = 60  # a row cut by one strip's edge is read whole by the next


def strips(
    crop: str, height: int = STRIP_HEIGHT, overlap: int = STRIP_OVERLAP
) -> list[tuple[int, int, int, int, int, int]]:
    """Cut a tall crop into overlapping horizontal strips.

    Vision drops whole columns when one tall, mostly dark panel is read at once (seen on
    2026-12-07: the bid column of a thin book vanished). Strips of ~13 rows read reliably.
    Each strip is (x, top, w, h, keep_from, keep_to): boxes whose centre falls in
    [keep_from, keep_to) (crop coordinates) belong to that strip, so overlaps are not doubled.
    """
    x, y, w, h = (int(float(part)) for part in crop.split(","))
    out = []
    start = 0
    while start < h:
        end = min(h, start + height)
        top = max(0, start - overlap // 2)
        bottom = min(h, end + overlap // 2)
        out.append((x, y + top, w, bottom - top, start - top, end - top))
        start = end
    return out


def ocr_many(binary: Path, image: Path, crops: Sequence[str]) -> list[dict[str, Any]]:
    """Read many crops of one screenshot in one helper call (the PNG is decoded once)."""
    return list(run_json([str(binary), "ocr-many", str(image), *crops])["results"])


def strip_crops(crop: str) -> list[str]:
    return [f"{x},{top},{w},{h}" for x, top, w, h, _, _ in strips(crop)]


def merge_strips(crop: str, parts: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Join strip results; item coordinates become relative to the whole crop."""
    _, crop_y, width, height = (int(float(part)) for part in crop.split(","))
    items: list[dict[str, Any]] = []
    for (_, top, _, _, keep_from, keep_to), part in zip(strips(crop), parts, strict=True):
        for item in part.get("items", []):
            centre = float(item["y"]) + float(item["h"]) / 2
            if keep_from <= centre < keep_to:
                items.append({**item, "y": float(item["y"]) + top - crop_y})
    return {"width": width, "height": height, "items": items}


def ocr_crop(binary: Path, image: Path, crop: str | None) -> dict[str, Any]:
    """OCR the crop in strips; item coordinates stay relative to the whole crop."""
    if not crop:
        return dict(run_json([str(binary), "ocr", str(image)]))
    return merge_strips(crop, ocr_many(binary, image, strip_crops(crop)))


def read_frame(
    binary: Path, image: Path, crop: str | None, template: dict[str, Any] | None
) -> tuple[dict[str, Any], int, dict[str, Any]]:
    started = time.monotonic()
    ocr = ocr_crop(binary, image, crop)
    elapsed = int((time.monotonic() - started) * 1000)
    return ocr, elapsed, parse(ocr, template)


TICKER = re.compile(r"^[A-Z][A-Z.\-]{0,5}$")


class StaleFrame(TrialError):
    """The screenshot is identical to the previous one."""


def load_layout(path: str | None) -> dict[str, Any] | None:
    return None if path is None else dict(json.loads(Path(path).read_text()))


def panel_symbol(ocr: dict[str, Any]) -> str | None:
    """The ticker in a panel header such as "Q INV 0.1307 -0.1443 ..." (Q is the search icon)."""
    for box in sorted(boxes_of(ocr, 0.3), key=lambda b: b.x):
        if box.text != "Q" and TICKER.match(box.text):
            return box.text
    return None


def layout_panels(layout: dict[str, Any]) -> list[dict[str, str]]:
    """Header and table crops (x,y,w,h) of each panel in a layout file.

    Each panel may override the global header/table y with per-panel keys:
    ``header_y``, ``table_y``, ``table_h`` — useful for multi-row layouts.
    """
    header, table = layout["header"], layout["table"]
    return [
        {
            "header": f"{p['x']},{p.get('header_y', header['y'])},{p['w']},{header['h']}",
            "table": (
                f"{p['x']},{p.get('table_y', table['y'])},"
                f"{p['w']},{p.get('table_h', table['h'])}"
            ),
        }
        for p in layout["panels"]
    ]


def read_panels(
    binary: Path, image: Path, panels: Sequence[dict[str, str]], template: dict[str, Any] | None
) -> list[tuple[str | None, dict[str, Any], int, dict[str, Any]]]:
    """All panels of one screenshot in one helper call: header + table strips per panel."""
    crops: list[str] = []
    for panel in panels:
        crops += [panel["header"], *strip_crops(panel["table"])]
    started = time.monotonic()
    results = ocr_many(binary, image, crops)
    ocr_ms = int((time.monotonic() - started) * 1000)
    out = []
    at = 0
    for panel in panels:
        count = len(strips(panel["table"]))
        header, parts = results[at], results[at + 1 : at + 1 + count]
        at += 1 + count
        ocr = merge_strips(panel["table"], parts)
        out.append((panel_symbol(header), ocr, ocr_ms, parse(ocr, template)))
    return out


def capture_once(
    args: argparse.Namespace,
    binary: Path,
    connection: sqlite3.Connection,
    window_id: int,
    template: dict[str, Any] | None,
    now: Callable[[], datetime],
    layout: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """One screenshot; one stored row per panel (one panel without a layout)."""
    captured_at = now()
    stamp = captured_at.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    image = Path(args.data_dir) / "images" / captured_at.astimezone(NEW_YORK).date().isoformat()
    label = "PANELS" if layout else str(args.symbol).upper()
    image = image / f"{label}-{stamp}.png"
    capture_window(window_id, image)
    digest = hashlib.sha256(image.read_bytes()).hexdigest()
    if digest == getattr(args, "last_digest", None):
        # macOS returns the last drawn picture when the window is hidden or the screen is
        # locked; storing it again would look like an unchanged book.
        image.unlink(missing_ok=True)
        raise StaleFrame("the window did not redraw since the last frame (hidden or locked?)")
    args.last_digest = digest
    # frame_id: 같은 캡처에서 나온 모든 패널 행을 묶는 식별자
    frame_id = f"{stamp[:15]}_{digest[:8]}"
    results: list[dict[str, Any]] = []
    try:
        if layout:
            reads = read_panels(binary, image, layout_panels(layout), template)
        else:
            ocr, ocr_ms, parsed = read_frame(binary, image, args.crop, template)
            reads = [(str(args.symbol), ocr, ocr_ms, parsed)]
        for index, (symbol, ocr, ocr_ms, parsed) in enumerate(reads):
            row_id = store(
                connection,
                captured_at=captured_at,
                symbol=symbol or f"PANEL{index + 1}",
                window_id=window_id,
                image=image if args.keep_images else None,
                ocr=ocr,
                ocr_ms=ocr_ms,
                parsed=parsed,
                note=f"panel {index + 1}" if layout else None,
            )
            results.append(
                {
                    "frame_id": frame_id,
                    "id": row_id,
                    "symbol": (symbol or f"PANEL{index + 1}").upper(),
                    "ocr_ms": ocr_ms,
                }
                | parsed
            )
    finally:
        if not args.keep_images:
            image.unlink(missing_ok=True)
    return results


def command_windows(args: argparse.Namespace) -> int:
    print(json.dumps(webull_windows(vision_binary(Path(args.data_dir))), indent=2))
    return 0


def command_ocr(args: argparse.Namespace) -> int:
    binary = vision_binary(Path(args.data_dir))
    ocr, ocr_ms, parsed = read_frame(
        binary, Path(args.image), args.crop, load_template(args.template)
    )
    print(json.dumps({"ocr_ms": ocr_ms, "boxes": len(ocr.get("items", [])), **parsed}, indent=2))
    if args.rows:
        for row in rows_of(boxes_of(ocr)):
            print(" | ".join(f"{b.text}@{b.center_x / float(ocr['width']):.2f}" for b in row))
    return 0


def _window_id(args: argparse.Namespace, binary: Path) -> int:
    if args.window_id is not None:
        return int(args.window_id)
    return int(pick_window(webull_windows(binary), args.title)["id"])


def command_once(
    args: argparse.Namespace, now: Callable[[], datetime] = lambda: datetime.now(timezone.utc)
) -> int:
    check_trial_day(now(), layout_check=True)
    binary = vision_binary(Path(args.data_dir))
    connection = open_store(Path(args.data_dir))
    layout = load_layout(args.layout)
    results = capture_once(
        args,
        binary,
        connection,
        _window_id(args, binary),
        load_template(args.template),
        now,
        layout,
    )
    print(json.dumps(results if layout else results[0], indent=2))
    return 0


def command_run(
    args: argparse.Namespace, now: Callable[[], datetime] = lambda: datetime.now(timezone.utc)
) -> int:
    check_trial_day(now())
    session = regular_session(now())
    if session is None:
        raise TrialError("no regular session today (holiday or weekend)")
    open_utc, close_utc = session
    binary = vision_binary(Path(args.data_dir))
    connection = open_store(Path(args.data_dir))
    template = load_template(args.template)
    layout = load_layout(args.layout)
    window_id = _window_id(args, binary)
    what = f"{len(layout['panels'])} panels" if layout else str(args.symbol).upper()
    print(
        f"capturing {what} from window {window_id} every {args.interval}s until "
        f"{close_utc.astimezone(NEW_YORK):%H:%M} ET (Ctrl-C stops)",
        flush=True,
    )
    frames = failures = 0
    while True:
        current = now()
        if current >= close_utc:
            break
        if current < open_utc:
            time.sleep(min(30.0, (open_utc - current).total_seconds()))
            continue
        try:
            results = capture_once(args, binary, connection, window_id, template, now, layout)
            frames += 1
            if frames % 30 == 1:
                seconds = (now() - current).total_seconds()
                summary = " ".join(
                    f"{r['symbol']}:{len(r['bids'])}/{len(r['asks'])}" for r in results
                )
                print(
                    f"{current.astimezone(NEW_YORK):%H:%M:%S} #{results[0]['id']} "
                    f"{summary} frame={seconds:.1f}s",
                    flush=True,
                )
        except TrialError as exc:
            failures += 1
            print(f"{current.astimezone(NEW_YORK):%H:%M:%S} skipped: {exc}", flush=True)
            if failures >= 20 and frames == 0:
                raise
        elapsed = (now() - current).total_seconds()
        time.sleep(max(0.0, args.interval - elapsed))
    print(f"session closed: {frames} frames, {failures} skipped")
    return 0


def report_rows(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = connection.execute(
        "SELECT substr(captured_at_utc, 1, 10), symbol, parse_status, count(*),"
        " avg(ocr_ms) FROM captures GROUP BY 1, 2, 3 ORDER BY 1, 2, 3"
    ).fetchall()
    return [
        {"day_utc": d, "symbol": s, "status": st, "frames": n, "avg_ocr_ms": round(ms or 0)}
        for d, s, st, n, ms in rows
    ]


def command_report(args: argparse.Namespace) -> int:
    print(json.dumps(report_rows(open_store(Path(args.data_dir))), indent=2))
    return 0


def purge_images(data_dir: Path, connection: sqlite3.Connection) -> int:
    removed = 0
    for path in sorted((data_dir / "images").glob("**/*.png")):
        path.unlink()
        removed += 1
    connection.execute("UPDATE captures SET image_path = NULL WHERE image_path IS NOT NULL")
    connection.commit()
    return removed


def command_purge(args: argparse.Namespace) -> int:
    data_dir = Path(args.data_dir)
    print(f"deleted {purge_images(data_dir, open_store(data_dir))} screenshots")
    return 0


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--data-dir", default=str(DEFAULT_DATA_DIR))
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("windows").set_defaults(func=command_windows)

    ocr = sub.add_parser("ocr")
    ocr.add_argument("image")
    ocr.add_argument("--crop", help="x,y,w,h in image pixels (the Level 2 panel only)")
    ocr.add_argument("--template")
    ocr.add_argument("--rows", action="store_true", help="print each OCR row with x shares")
    ocr.set_defaults(func=command_ocr)

    for name, func in (("once", command_once), ("run", command_run)):
        each = sub.add_parser(name)
        each.add_argument("--symbol", help="the ticker shown in the panel (without --layout)")
        each.add_argument(
            "--layout",
            help="panels JSON (header/table rows and each panel's x,w); symbols are read from "
            "each panel header, one screenshot per frame",
        )
        each.add_argument("--window-id", type=int)
        each.add_argument("--title", help="part of the Webull window title")
        each.add_argument("--crop", help="x,y,w,h in screenshot pixels (the Level 2 panel only)")
        each.add_argument("--template")
        each.add_argument(
            "--no-keep-images",
            dest="keep_images",
            action="store_false",
            help="delete each screenshot after reading (kept by default to check OCR)",
        )
        if name == "run":
            each.add_argument("--interval", type=float, default=2.0)
        each.set_defaults(func=func)

    sub.add_parser("report").set_defaults(func=command_report)
    sub.add_parser("purge-images").set_defaults(func=command_purge)

    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.command in ("once", "run") and not (args.symbol or args.layout):
        parser.error("once/run need --symbol (one panel) or --layout (several panels)")
    try:
        return int(args.func(args))
    except TrialError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
