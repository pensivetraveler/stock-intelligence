"""시세 유지선·피보나치 as backtest rule operands (`surge_hold`, ADR 0057, 2026-12-04)."""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from services.backtest.data import EngineBar, InstrumentInput
from services.backtest.data_indicators import data_indicators_used
from services.backtest.engine import RuleSignals
from services.backtest.jobs import BacktestRunner, RunConfigError
from services.backtest.store import BacktestStore
from services.backtest.strategy import StrategyError, validate_definition
from services.market_data.calendar import UsEquityCalendar
from services.market_data.provider import BarsQuery, BarsResult
from services.screening.surge_hold import backtest_levels
from tests.screening.test_surge_hold import CONDITION, daily, record_monday

NY = ZoneInfo("America/New_York")
SURGE = "us:surge:xnas:2026"
HOLD = {"indicator": "surge_hold", "output": "hold"}


def definition(left: dict[str, Any], right: dict[str, Any] | None = None) -> dict[str, Any]:
    return validate_definition(
        {
            "type": "rules",
            "entry": {"op": "gt", "left": left, "right": right or {"value": 0}},
            "exit": None,
            "sizing": {"mode": "fixed_shares", "value": 1},
        }
    )


def test_operand_validation() -> None:
    clean = definition({"indicator": "surge_hold", "output": "f618"})
    assert clean["entry"]["left"] == {"indicator": "surge_hold", "params": {}, "output": "f618"}
    assert definition({"indicator": "surge_hold"})["entry"]["left"]["output"] == "hold"
    assert data_indicators_used(clean) == {"surge_hold"}
    for bad, message in (
        ({"indicator": "surge_hold", "output": "f999"}, "no output"),
        ({"indicator": "surge_hold", "params": {"length": 3}}, "takes no params"),
        ({"indicator": "surge_hold", "source": "hl2"}, "unexpected operand fields"),
    ):
        with pytest.raises(StrategyError, match=message):
            definition(bad)


def session_bar(day: date, close: float) -> EngineBar:
    price = Decimal(str(close))
    start = int(datetime(day.year, day.month, day.day, 9, 30, tzinfo=NY).timestamp())
    end = int(datetime(day.year, day.month, day.day, 16, tzinfo=NY).timestamp())
    return EngineBar(start, end, price, price, price, price, Decimal(1000), True)


def test_levels_are_read_by_session_date_with_offset_and_mult() -> None:
    days = [date(2026, 11, 9), date(2026, 11, 10), date(2026, 11, 11)]
    item = InstrumentInput(SURGE, "America/New_York", [session_bar(d, 5.0) for d in days])
    item.data_levels["surge_hold"] = {
        "2026-11-10": {"hold": 4.0, "f618": 5.1},
        "2026-11-11": {"hold": 4.0, "f618": 5.3},
    }
    clean = definition(HOLD, {"indicator": "surge_hold", "output": "f618", "mult": "2"})
    evaluator = RuleSignals(clean, [item]).evaluators[SURGE]
    left, right = clean["entry"]["left"], clean["entry"]["right"]
    assert [evaluator.value(left, i) for i in range(3)] == [None, 4.0, 4.0]
    assert [evaluator.value(right, i) for i in range(3)] == [None, 10.2, 10.6]
    earlier = definition({**HOLD, "offset": 1})
    evaluator = RuleSignals(earlier, [item]).evaluators[SURGE]
    assert [evaluator.value(earlier["entry"]["left"], i) for i in range(3)] == [None, None, 4.0]


def test_levels_not_loaded_are_an_error() -> None:
    item = InstrumentInput(SURGE, "America/New_York", [session_bar(date(2026, 11, 9), 5.0)])
    clean = definition(HOLD)
    evaluator = RuleSignals(clean, [item]).evaluators[SURGE]
    with pytest.raises(StrategyError, match="was not loaded"):
        evaluator.value(clean["entry"]["left"], 0)


def test_runs_need_daily_bars_and_the_loader(tmp_path: Path) -> None:
    now = datetime(2026, 11, 20, tzinfo=timezone.utc)
    request = {
        "instrument_ids": [SURGE],
        "timeframe": "5m",
        "start_date": "2026-11-09",
        "end_date": "2026-11-12",
        "initial_capital": "10000",
        "currency": "USD",
    }
    for loader, timeframe, message in (
        (lambda *args: ({}, []), "5m", "needs daily bars"),
        (None, "1d", "not available"),
    ):
        runner = BacktestRunner(
            BacktestStore(tmp_path / f"{timeframe}.sqlite3", lambda: now),
            lambda: lambda query: BarsResult((), {}),
            data_levels=loader,
        )
        try:
            saved = runner.save_strategy(
                "hold",
                {
                    "type": "rules",
                    "entry": {"op": "gt", "left": {"price": "close"}, "right": HOLD},
                    "exit": None,
                    "sizing": {"mode": "fixed_shares", "value": 1},
                },
            )
            with pytest.raises(RunConfigError, match=message):
                runner.submit(saved["strategy_id"], None, {**request, "timeframe": timeframe})
        finally:
            runner.stop()


def test_backtest_levels_from_the_record(tmp_path: Path) -> None:
    record_monday(tmp_path)
    values = {
        date(2026, 11, 6): ("4.00", "4.10"),
        date(2026, 11, 9): ("4.20", "6.00"),
        date(2026, 11, 10): ("5.00", "5.50"),
    }

    def get_bars(query: BarsQuery) -> BarsResult:
        result = daily(query.instrument_id, values)
        return BarsResult(tuple({**bar, "high": bar["close"]} for bar in result.bars), {})

    now = datetime(2026, 11, 10, 22, tzinfo=timezone.utc)
    levels, notes = backtest_levels(
        tmp_path,
        UsEquityCalendar("XNAS"),
        "SURGE",
        SURGE,
        date(2026, 11, 9),
        date(2026, 11, 10),
        CONDITION.name,
        get_bars,
        now,
        records_begin=date(2026, 11, 9),
    )
    assert sorted(levels) == ["2026-11-09", "2026-11-10"]
    assert levels["2026-11-10"]["hold"] == 4.0
    assert levels["2026-11-10"]["high"] == 6.0
    assert levels["2026-11-10"]["f500"] == pytest.approx(5.0)
    # D0 11-09 set the high; 11-10 is day 2 of the short-covering window.
    assert levels["2026-11-10"]["cover"] == 6.0
    assert notes == ["surge_hold: 1 gap(s) in the condition record; entries there may be missing"]
