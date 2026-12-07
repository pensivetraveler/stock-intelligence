"""Webull L2 screen trial script (ADR 0065): parsing, trial window and storage, no capture.

The OCR input is shaped like `vision_ocr.swift` output (pixel boxes, origin top left).
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from scripts.webull_l2 import webull_l2 as trial


def box(text: str, x: float, y: float, w: float = 60, h: float = 20, c: float = 1.0) -> dict:
    return {"text": text, "confidence": c, "x": x, "y": y, "w": w, "h": h}


# Two rows of a side-by-side book (bids left, asks right), one with MPIDs, sizes in K.
BOOK = {
    "width": 800,
    "height": 200,
    "items": [
        box("NSDQ", 10, 40),
        box("150.96", 120, 41),
        box("1,250", 250, 39),
        box("150.98", 430, 40),
        box("3.2K", 560, 42),
        box("ARCX", 690, 40),
        box("EDGX", 10, 80),
        box("150.95", 120, 81),
        box("300", 250, 80),
        box("150.99", 430, 79),
        box("800", 560, 80),
        box("NSDQ", 690, 81),
        box("noise", 300, 150, c=0.1),
    ],
}


def test_rows_group_by_line_and_sort_left_to_right() -> None:
    rows = trial.rows_of(trial.boxes_of(BOOK, 0.3))
    assert [[b.text for b in row] for row in rows] == [
        ["NSDQ", "150.96", "1,250", "150.98", "3.2K", "ARCX"],
        ["EDGX", "150.95", "300", "150.99", "800", "NSDQ"],
    ]


def test_a_merged_box_is_split_into_words() -> None:
    merged = {"width": 400, "height": 50, "items": [box("NSDQ 150.96", 0, 0, w=110)]}
    words = trial.boxes_of(merged)
    assert [b.text for b in words] == ["NSDQ", "150.96"]
    assert words[0].x < words[1].x


def test_numbers_as_shown_become_decimals() -> None:
    assert str(trial.number("1,250")) == "1250"
    assert str(trial.number("3.2K")) == "3200.0"
    assert str(trial.number("1.1M")) == "1100000.0"
    assert str(trial.number("$150.98")) == "150.98"
    assert trial.number("NSDQ") is None


def test_auto_splits_rows_into_bid_and_ask_halves() -> None:
    parsed = trial.parse(BOOK, None)
    assert parsed["mode"] == "auto_left_right" and parsed["status"] == "parsed"
    assert parsed["bids"][0] == {
        "mpid": "NSDQ",
        "price": "150.96",
        "size": "1250",
        "size_text": "1,250",
        "price_text": "150.96",
    }
    assert parsed["asks"][0]["mpid"] == "ARCX" and parsed["asks"][0]["size"] == "3200.0"
    assert len(parsed["bids"]) == len(parsed["asks"]) == 2


def test_a_template_maps_columns_by_position() -> None:
    template = {
        "columns": [
            {"field": "bid_mpid", "x0": 0.0, "x1": 0.12},
            {"field": "bid_price", "x0": 0.12, "x1": 0.28},
            {"field": "bid_size", "x0": 0.28, "x1": 0.5},
            {"field": "ask_price", "x0": 0.5, "x1": 0.68},
            {"field": "ask_size", "x0": 0.68, "x1": 0.84},
            {"field": "ask_mpid", "x0": 0.84, "x1": 1.0},
        ]
    }
    parsed = trial.parse(BOOK, template)
    assert parsed["mode"] == "template"
    assert parsed["bids"][1]["mpid"] == "EDGX" and parsed["bids"][1]["size"] == "300"
    assert parsed["asks"][1] == {
        "mpid": "NSDQ",
        "price": "150.99",
        "size": "800",
        "orders": None,
        "price_text": "150.99",
        "size_text": "800",
    }
    with pytest.raises(ValueError):
        trial.parse(BOOK, {"columns": [{"field": "spread", "x0": 0, "x1": 1}]})


def test_an_empty_frame_has_no_levels() -> None:
    assert trial.parse({"width": 100, "height": 100, "items": []}, None)["status"] == "no_levels"


def test_captures_only_inside_the_approved_trial() -> None:
    before = datetime(2026, 12, 4, 15, 0, tzinfo=timezone.utc)
    inside = datetime(2026, 12, 8, 15, 0, tzinfo=timezone.utc)
    last_day = datetime(2026, 12, 19, 3, 0, tzinfo=timezone.utc)  # 12-18 22:00 ET
    after = datetime(2026, 12, 19, 15, 0, tzinfo=timezone.utc)
    trial.check_trial_day(inside)
    trial.check_trial_day(last_day)
    trial.check_trial_day(before, layout_check=True)  # a layout check before the start
    with pytest.raises(trial.TrialError, match="starts"):
        trial.check_trial_day(before)
    for layout_check in (False, True):
        with pytest.raises(trial.TrialError, match="ended"):
            trial.check_trial_day(after, layout_check=layout_check)


def test_frames_are_stored_as_their_own_source_and_images_can_be_purged(tmp_path: Path) -> None:
    connection = trial.open_store(tmp_path)
    image = tmp_path / "images" / "2026-12-08" / "AMD-1.png"
    image.parent.mkdir(parents=True)
    image.write_bytes(b"png")
    captured = datetime(2026, 12, 8, 15, 0, 0, 250000, tzinfo=timezone.utc)
    row_id = trial.store(
        connection,
        captured_at=captured,
        symbol="amd",
        window_id=7,
        image=image,
        ocr=BOOK,
        ocr_ms=500,
        parsed=trial.parse(BOOK, None),
    )
    source, precision, at, symbol, levels, digest = connection.execute(
        "SELECT source_id, time_precision, captured_at_utc, symbol, levels_json, image_sha256"
        " FROM captures WHERE id = ?",
        (row_id,),
    ).fetchone()
    assert (source, precision) == ("webull_screen_ocr", "capture_time_approx")
    assert at == "2026-12-08T15:00:00.250+00:00" and symbol == "AMD" and digest
    assert len(json.loads(levels)["bids"]) == 2
    assert trial.report_rows(connection)[0]["frames"] == 1
    assert trial.purge_images(tmp_path, connection) == 1
    assert not image.exists()
    assert connection.execute("SELECT image_path FROM captures").fetchone() == (None,)


def test_stray_punctuation_after_a_number_is_dropped() -> None:
    assert trial.clean_number_text("0.1680.") == "0.1680"
    assert trial.clean_number_text("0.1815-") == "0.1815"
    assert trial.clean_number_text("--") == "--"
    assert trial.clean_number_text("Ask") == "Ask"


def test_tall_crops_are_read_in_overlapping_strips(monkeypatch: pytest.MonkeyPatch) -> None:
    parts = trial.strips("100,500,690,1100", height=520, overlap=60)
    assert [(top, h) for _, top, _, h, _, _ in parts] == [(500, 550), (990, 580), (1510, 90)]
    assert [(keep_from, keep_to) for *_, keep_from, keep_to in parts] == [
        (0, 520),
        (30, 550),
        (30, 90),
    ]

    # A row at crop y 515 (centre 525) sits in both the first and second strip; it is kept once.
    def strip_result(crop: str) -> dict:
        top = int(crop.split(",")[1])
        row = 1015 - top  # the row's top in this strip's pixels
        items = [box("1.680", 300, row, h=20)] if 0 <= row <= 560 else []
        return {"width": 690, "height": 0, "items": items}

    calls: list[list[str]] = []

    def fake_run_json(command: list[str]) -> dict:
        calls.append(command)
        assert command[1] == "ocr-many"
        return {"results": [strip_result(crop) for crop in command[3:]]}

    monkeypatch.setattr(trial, "run_json", fake_run_json)
    ocr = trial.ocr_crop(Path("vision_ocr"), Path("x.png"), "100,500,690,1100")
    assert ocr["width"] == 690 and ocr["height"] == 1100
    assert [(item["text"], item["y"]) for item in ocr["items"]] == [("1.680", 515)]
    assert len(calls) == 1  # one helper call decodes the screenshot once


def test_panels_are_read_with_their_symbols_in_one_call(monkeypatch: pytest.MonkeyPatch) -> None:
    layout = {
        "header": {"y": 0, "h": 40},
        "table": {"y": 100, "h": 400},
        "panels": [{"x": 0, "w": 690}, {"x": 700, "w": 690}],
    }

    def fake_run_json(command: list[str]) -> dict:
        out = []
        for crop in command[3:]:
            x, y = (int(v) for v in crop.split(",")[:2])
            if y == 0:
                out.append(
                    {"items": [box("Q", 5, 5, w=10), box("INV" if x == 0 else "QXL", 20, 5)]}
                )
            else:
                out.append({"items": [box("100", 12, 20), box("1.680", 272, 22)]})
        return {"results": out}

    monkeypatch.setattr(trial, "run_json", fake_run_json)
    template = json.loads(
        (Path(trial.__file__).parent / "templates" / "order_book_l2.json").read_text()
    )
    reads = trial.read_panels(
        Path("vision_ocr"), Path("x.png"), trial.layout_panels(layout), template
    )
    assert [(symbol, len(parsed["bids"])) for symbol, _, _, parsed in reads] == [
        ("INV", 1),
        ("QXL", 1),
    ]
    assert trial.panel_symbol({"items": [box("Q", 0, 0), box("1.84", 50, 0)]}) is None


def test_the_order_book_template_reads_a_webull_row() -> None:
    template = json.loads(
        (Path(trial.__file__).parent / "templates" / "order_book_l2.json").read_text()
    )
    row = {
        "width": 690,
        "height": 60,
        "items": [
            box("100", 12, 20),
            box("1.680", 272, 22),
            box("50", 335, 20, w=20),
            box("2.000.", 352, 20),
            box("2,137", 600, 20),
        ],
    }
    parsed = trial.parse(row, template)
    assert [(b["size"], b["price"]) for b in parsed["bids"]] == [("100", "1.680")]
    assert [(a["price"], a["size"]) for a in parsed["asks"]] == [("2.000", "2137")]


def test_an_unchanged_screenshot_is_not_stored_twice(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fake_capture(window_id: int, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"same picture")

    monkeypatch.setattr(trial, "capture_window", fake_capture)
    monkeypatch.setattr(
        trial, "read_frame", lambda *a: ({"items": []}, 1, trial.parse({"items": []}, None))
    )
    args = type("Args", (), {"data_dir": str(tmp_path), "symbol": "amd", "crop": None})()
    args.keep_images = False
    connection = trial.open_store(tmp_path)
    clock = lambda: datetime(2026, 12, 8, 15, 0, tzinfo=timezone.utc)  # noqa: E731
    assert len(trial.capture_once(args, Path("bin"), connection, 1, None, clock)) == 1
    with pytest.raises(trial.StaleFrame):
        trial.capture_once(args, Path("bin"), connection, 1, None, clock)
    assert connection.execute("SELECT count(*) FROM captures").fetchone()[0] == 1
    assert not list(tmp_path.glob("images/**/*.png"))
