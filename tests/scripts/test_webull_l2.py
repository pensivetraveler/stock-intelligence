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
