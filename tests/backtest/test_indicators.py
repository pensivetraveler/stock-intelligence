"""The backtest indicators match the chart's and never look ahead."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.indicator_parity_fixture import build
from services.backtest.indicators import (
    INDICATORS,
    SOURCE_INDICATORS,
    Bar,
    compute,
    ema,
    sma,
    with_source,
)

FIXTURE = json.loads(
    (Path(__file__).parents[1] / "fixtures" / "indicators" / "parity.json").read_text()
)
BARS = [Bar(**bar) for bar in FIXTURE["bars"]]


@pytest.mark.parametrize(
    "case",
    FIXTURE["cases"],
    ids=lambda case: "-".join(filter(None, [case["id"], case.get("source")])),
)
def test_reproduces_the_shared_parity_fixture(case: dict) -> None:
    source = case.get("source", "close")
    outputs = compute(case["id"], BARS, case["params"], FIXTURE["time_zone"], source)
    assert set(outputs) == set(case["outputs"])
    for key, expected in case["outputs"].items():
        for actual, value in zip(outputs[key], expected, strict=True):
            assert (actual is None) == (value is None)
            if value is not None:
                assert actual == pytest.approx(value, abs=1e-9)


def test_the_fixture_covers_every_indicator() -> None:
    assert {case["id"] for case in FIXTURE["cases"]} == set(INDICATORS)
    assert FIXTURE["source_indicators"] == sorted(SOURCE_INDICATORS)
    assert any("source" in case for case in FIXTURE["cases"])


def test_source_replaces_the_close_like_the_chart() -> None:
    bars = [Bar(time=0, open=1, high=4, low=0, close=3, volume=9)]
    prices = {
        source: with_source(bars, source)[0].close
        for source in ("close", "open", "high", "low", "hl2", "hlc3", "ohlc4")
    }
    assert prices == {
        "close": 3, "open": 1, "high": 4, "low": 0, "hl2": 2, "hlc3": 7 / 3, "ohlc4": 2
    }  # fmt: skip
    assert compute("sma", BARS, {"length": 1}, source="hl2")["value"] == pytest.approx(
        [(bar.high + bar.low) / 2 for bar in BARS]
    )


def test_source_is_refused_where_the_chart_offers_none() -> None:
    with pytest.raises(ValueError, match="takes no source"):
        compute("atr", BARS, source="hl2")
    with pytest.raises(ValueError, match="source must be one of"):
        compute("sma", BARS, source="vwap")


@pytest.mark.parametrize("indicator_id", sorted(INDICATORS))
def test_appending_future_bars_never_changes_earlier_values(indicator_id: str) -> None:
    cut = 90
    early = compute(indicator_id, BARS[:cut])
    full = compute(indicator_id, BARS)
    for key, values in early.items():
        assert full[key][:cut] == values


def test_textbook_values_and_warm_up() -> None:
    assert sma([1, 2, 3, 4, 5], 3) == [None, None, 2, 3, 4]
    assert ema([1, 2, 3, 4, 5], 3) == [None, None, 2, 3, 4]


def test_upper_wick_pct_is_a_share_of_the_range() -> None:
    bars = [
        Bar(time=0, open=10, high=14, low=10, close=12, volume=1),  # (14 - 12) / 4
        Bar(time=60, open=12, high=14, low=10, close=11, volume=1),  # (14 - 12) / 4, red bar
        Bar(time=120, open=13, high=13, low=10, close=11, volume=1),  # no upper wick
        Bar(time=180, open=10, high=10, low=10, close=10, volume=1),  # no range, no wick
    ]
    assert compute("upper_wick_pct", bars)["value"] == [50, 50, 0, 0]


def test_rejects_unknown_indicators_and_parameters() -> None:
    with pytest.raises(ValueError, match="unknown indicator"):
        compute("nope", BARS)
    with pytest.raises(ValueError, match="does not take"):
        compute("sma", BARS, {"window": 3})
    with pytest.raises(ValueError, match="whole number"):
        compute("sma", BARS, {"length": 2.5})


def test_ichimoku_offers_no_look_ahead_output() -> None:
    # The chart's lagging span is a later close drawn in the past: never a backtest input.
    assert "lagging" not in INDICATORS["ichimoku"].outputs
    assert set(compute("ichimoku", BARS)) == {"conversion", "base", "spanA", "spanB"}


def test_fractional_settings_are_range_checked() -> None:
    with pytest.raises(ValueError, match="between"):
        compute("psar", BARS, {"maximum": 5})
    with pytest.raises(ValueError, match="between"):
        compute("supertrend", BARS, {"factor": 0})
    with pytest.raises(ValueError, match="between"):
        compute("bb", BARS, {"mult": -2})
    with pytest.raises(ValueError, match="between"):
        compute("bb", BARS, {"mult": 11})


def test_the_fixture_script_reproduces_the_fixture() -> None:
    assert build(FIXTURE) == FIXTURE
