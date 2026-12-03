"""Larger-timeframe indicators in backtest rules (ADR 0039 amendment B3).

A run bar sees a larger bar's value only once that bar is final and published
(`max(interval end, available_at)`) by the run bar's own end, as on the chart (ADR 0027).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from packages.contracts.validator import validate_document
from services.backtest.data import (
    MAX_HIGHER_SESSIONS,
    EngineBar,
    HigherInput,
    InstrumentInput,
    load_higher,
    load_instrument,
)
from services.backtest.engine import RuleSignals, higher_lookbacks
from services.backtest.jobs import BacktestRunner
from services.backtest.store import BacktestStore
from services.backtest.strategy import (
    StrategyError,
    fingerprint,
    validate_definition,
    visible_index,
)
from services.market_data.daily import aggregate_weekly, day_bounds, sessions_for_span
from services.market_data.instruments import calendar_for
from services.market_data.provider import BarsQuery, BarsResult, InvalidBarsQueryError

NY = ZoneInfo("America/New_York")
AAPL = "us:aapl:xnas:2026"
NOW = datetime(2026, 10, 21, tzinfo=timezone.utc)
WEEKLY_CLOSE = {"indicator": "sma", "params": {"length": 1}, "timeframe": "1w"}


def utc(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def epoch(day: date, hour: int, minute: int = 0) -> int:
    return int(datetime(day.year, day.month, day.day, hour, minute, tzinfo=NY).timestamp())


def bar(
    start: int, end: int, close: float, final: bool = True, available: int | None = None
) -> EngineBar:
    price = Decimal(str(close))
    return EngineBar(start, end, price, price, price, price, Decimal(100), final, available)


def daily_run(days: list[date], timeframe: str = "1d") -> InstrumentInput:
    bars = [bar(epoch(d, 9, 30), epoch(d, 16), 1.0) for d in days]
    return InstrumentInput(AAPL, "America/New_York", bars, {"timeframe": timeframe})


def rules(left: dict[str, Any]) -> dict[str, Any]:
    return validate_definition(
        {
            "type": "rules",
            "entry": {"op": "gt", "left": left, "right": {"value": 0}},
            "exit": None,
            "sizing": {"mode": "fixed_shares", "value": 1},
        }
    )


def seen(item: InstrumentInput, operand: dict[str, Any] = WEEKLY_CLOSE) -> list[float | None]:
    definition = rules(operand)
    evaluator = RuleSignals(definition, [item]).evaluators[AAPL]
    left = definition["entry"]["left"]
    return [evaluator.value(left, i) for i in range(len(item.bars))]


# Two whole weeks, Monday 2026-03-09 to Friday 2026-03-20, and the next Monday.
WEEK1 = [date(2026, 3, 9) + timedelta(days=n) for n in range(5)]
WEEK2 = [date(2026, 3, 16) + timedelta(days=n) for n in range(5)]
MONDAY3 = date(2026, 3, 23)


def weeks(delay_minutes: int) -> list[EngineBar]:
    """Weekly bars for WEEK1 (close 10) and WEEK2 (close 20), published `delay_minutes`
    after Friday's close, and the forming third week."""
    return [
        bar(
            epoch(WEEK1[0], 9, 30),
            epoch(WEEK1[-1], 16),
            10.0,
            available=epoch(WEEK1[-1], 16, delay_minutes),
        ),
        bar(
            epoch(WEEK2[0], 9, 30),
            epoch(WEEK2[-1], 16),
            20.0,
            available=epoch(WEEK2[-1], 16, delay_minutes),
        ),
        # Not final: never read, even though "published" before the Monday's end.
        bar(
            epoch(MONDAY3, 9, 30),
            epoch(MONDAY3 + timedelta(days=4), 16),
            30.0,
            final=False,
            available=epoch(MONDAY3, 10),
        ),
    ]


# --- definitions ----------------------------------------------------------------------


def test_an_operand_keeps_its_timeframe_and_older_definitions_their_fingerprint() -> None:
    plain = rules({"indicator": "sma", "params": {"length": 1}})
    assert "timeframe" not in plain["entry"]["left"]
    weekly = rules(WEEKLY_CLOSE)
    assert weekly["entry"]["left"]["timeframe"] == "1w"
    assert fingerprint(weekly) != fingerprint(plain)
    with_offset = rules({**WEEKLY_CLOSE, "offset": 1, "mult": "2"})
    assert with_offset["entry"]["left"]["timeframe"] == "1w"


@pytest.mark.parametrize(
    ("operand", "message"),
    [
        ({**WEEKLY_CLOSE, "timeframe": "5m"}, "timeframe must be one of"),
        ({**WEEKLY_CLOSE, "timeframe": "1M"}, "timeframe must be one of"),
        ({"price": "close", "timeframe": "1w"}, "an operand must be"),
        ({"indicator": "py:abc@1", "params": {}, "timeframe": "1w"}, ""),
    ],
)
def test_bad_timeframes_are_refused(operand: dict[str, Any], message: str) -> None:
    with pytest.raises(StrategyError, match=message):
        rules(operand)


def test_lookbacks_cover_every_variant() -> None:
    first = rules({**WEEKLY_CLOSE, "params": {"length": 20}})
    second = rules(
        {
            "indicator": "macd",
            "params": {"fast": 12, "slow": 26, "signal": 9},
            "output": "macd",
            "timeframe": "1w",
        }
    )
    daily = rules({"indicator": "sma", "params": {"length": 50}, "timeframe": "1d"})
    assert higher_lookbacks([first, second, daily]) == {"1w": 47, "1d": 50}
    assert higher_lookbacks([rules({"price": "close"})]) == {}


# --- what a run bar sees --------------------------------------------------------------


def test_visible_index_waits_for_publication() -> None:
    assert visible_index([100, 200], [99, 100, 150, 200, 300]) == [-1, 0, 0, 1, 1]
    assert visible_index([], [1, 2]) == [-1, -1]


def test_a_week_published_after_fridays_close_is_seen_from_the_next_session() -> None:
    item = daily_run([*WEEK1, *WEEK2, MONDAY3])
    item.higher["1w"] = HigherInput("1w", weeks(delay_minutes=15), {})
    values = seen(item)
    # Week 1, Friday included: no week has been published yet.
    assert values[:5] == [None] * 5
    # From Monday of week 2: week 1's close. Friday of week 2 still sees week 1.
    assert values[5:10] == [10.0] * 5
    # Monday of week 3: week 2, never the forming week 3.
    assert values[10] == 20.0


def test_a_week_published_at_fridays_close_is_seen_on_that_friday() -> None:
    item = daily_run([*WEEK1, *WEEK2, MONDAY3])
    item.higher["1w"] = HigherInput("1w", weeks(delay_minutes=0), {})
    values = seen(item)
    assert values[:4] == [None] * 4
    assert values[4:9] == [10.0] * 5
    assert values[9:] == [20.0, 20.0]


def test_an_earlier_bar_reads_the_value_one_run_bar_back() -> None:
    item = daily_run([*WEEK1, *WEEK2, MONDAY3])
    item.higher["1w"] = HigherInput("1w", weeks(delay_minutes=15), {})
    values = seen(item, {**WEEKLY_CLOSE, "offset": 1})
    assert values[5] is None and values[6] == 10.0 and values[10] == 10.0


def test_the_timeframe_must_be_larger_than_the_runs() -> None:
    item = daily_run(WEEK1, timeframe="1w")
    item.higher["1w"] = HigherInput("1w", weeks(0), {})
    with pytest.raises(StrategyError, match="smaller timeframe than 1w"):
        seen(item)
    with pytest.raises(StrategyError, match="smaller timeframe than 1d"):
        seen(daily_run(WEEK1), {"indicator": "sma", "params": {"length": 1}, "timeframe": "1d"})


def test_bars_that_were_not_loaded_are_an_error_not_a_silent_value() -> None:
    with pytest.raises(StrategyError, match="1w bars were not loaded"):
        seen(daily_run(WEEK1))


# --- loading --------------------------------------------------------------------------


class Daily:
    """Daily bars for every regular session in a query (weekly ones aggregated), each
    available `delay` after its close; records each query."""

    def __init__(self, delay: timedelta = timedelta(minutes=15)) -> None:
        self.delay = delay
        self.queries: list[BarsQuery] = []

    def daily(self, query: BarsQuery) -> BarsResult:
        windows = sessions_for_span(calendar_for(AAPL), query.start_utc, query.end_utc, "regular")
        bars = []
        for window in windows:
            start, end = day_bounds(window, "regular")
            close = f"{100 + (window.session_date - date(2025, 1, 1)).days / 10}"  # by date
            bars.append(
                {
                    "interval_start_utc": utc(start),
                    "interval_end_utc": utc(end),
                    "open": close,
                    "high": close,
                    "low": close,
                    "close": close,
                    "volume": "1000",
                    "session": "regular",
                    "is_final": True,
                    "available_at_utc": utc(end + self.delay),
                }
            )
        coverage = {
            "missing_intervals": [],
            "adjustment": "raw",
            "source_id": "synthetic",
            "source_feed_scope": "synthetic-1d",
            "dataset_revision": "synthetic-r1",
            "expected_interval_count": len(bars),
        }
        return BarsResult(tuple(bars), coverage)

    def __call__(self, query: BarsQuery) -> BarsResult:
        self.queries.append(query)
        if query.timeframe == "1w":
            daily = self.daily(replace(query, timeframe="1d"))
            return aggregate_weekly(query, daily, calendar_for(AAPL))
        return self.daily(query)


def test_weeks_are_read_whole_and_a_week_cut_by_the_run_is_not_seen_early() -> None:
    get_bars = Daily()
    # A daily run from Wednesday 2026-03-11 to Wednesday 2026-03-18.
    run = load_instrument(get_bars, AAPL, "1d", date(2026, 3, 11), date(2026, 3, 18))
    run.pin["timeframe"] = "1d"
    higher = load_higher(get_bars, run, "1w", lookback=1)
    query = get_bars.queries[-1]
    assert query.timeframe == "1w"
    start = query.start_utc.astimezone(NY).date()
    end = query.end_utc.astimezone(NY).date()
    assert start.weekday() == 0  # a Monday
    assert end >= date(2026, 3, 20)  # through the last week's Friday
    assert higher.pin["warmup_bars"] == 8  # 1 * 3 + 5 weeks that closed before the run
    assert len(higher.pin["bars_sha256"]) == 64
    run.higher["1w"] = higher
    values = seen(run, {**WEEKLY_CLOSE, "params": {"length": 1}})
    closes = {b.time: float(b.close) for b in higher.bars}
    week_of = {d: closes[epoch(d, 9, 30)] for d in (date(2026, 3, 2), date(2026, 3, 9))}
    # Wed 3/11 - Fri 3/13: the week of 3/2 (the week of 3/9 is published after Friday's
    # close). Mon 3/16 - Wed 3/18: the week of 3/9; the week of 3/16 is never seen.
    assert values == pytest.approx(
        [week_of[date(2026, 3, 2)]] * 3 + [week_of[date(2026, 3, 9)]] * 3
    )


def test_a_holiday_week_ends_on_its_last_session() -> None:
    # Good Friday 2026-04-03: that week closes on Thursday 2026-04-02.
    get_bars = Daily(delay=timedelta(0))
    run = load_instrument(get_bars, AAPL, "1d", date(2026, 3, 30), date(2026, 4, 6))
    run.pin["timeframe"] = "1d"
    run.higher["1w"] = load_higher(get_bars, run, "1w", lookback=1)
    monday = epoch(date(2026, 3, 30), 9, 30)
    (holiday_week,) = [b for b in run.higher["1w"].bars if b.time == monday]
    assert holiday_week.end == epoch(date(2026, 4, 2), 16)
    values = seen(run)
    # Mon-Wed: the week before. Thursday's close publishes the holiday week.
    assert values[3] == pytest.approx(float(holiday_week.close))
    assert values[2] != pytest.approx(values[3])
    assert len(values) == 5  # Mon, Tue, Wed, Thu and the next Monday


class Minutes:
    """Bars of the query's timeframe across each regular session, published at their end."""

    def __init__(self) -> None:
        self.queries: list[BarsQuery] = []

    def __call__(self, query: BarsQuery) -> BarsResult:
        self.queries.append(query)
        minutes = int(query.timeframe.rstrip("m"))
        bars: list[dict[str, Any]] = []
        start = query.start_utc
        while start < query.end_utc:
            end = min(start + timedelta(minutes=minutes), query.end_utc)
            close = f"{len(bars) + 1}"
            bars.append(
                {
                    "interval_start_utc": utc(start),
                    "interval_end_utc": utc(end),
                    "open": close,
                    "high": close,
                    "low": close,
                    "close": close,
                    "volume": "100",
                    "is_final": True,
                    "available_at_utc": utc(end),
                }
            )
            start = end
        coverage = {
            "missing_intervals": [],
            "adjustment": "raw",
            "source_id": "synthetic",
            "source_feed_scope": "synthetic",
            "dataset_revision": "synthetic-r1",
            "expected_interval_count": len(bars),
        }
        return BarsResult(tuple(bars), coverage)


def test_larger_intraday_buckets_warm_up_on_earlier_sessions() -> None:
    get_bars = Minutes()
    run = load_instrument(get_bars, AAPL, "5m", date(2026, 3, 16), date(2026, 3, 17))
    run.pin["timeframe"] = "5m"
    before = len(get_bars.queries)
    higher = load_higher(get_bars, run, "60m", lookback=10)
    sessions = get_bars.queries[before:]
    # (10 * 3 + 5) / 7 buckets a session, rounded up, plus one: 6 earlier sessions.
    assert len(sessions) == 6 + 2
    assert higher.pin["warmup_bars"] == 6 * 7
    run.higher["60m"] = higher
    values = seen(run, {"indicator": "sma", "params": {"length": 1}, "timeframe": "60m"})
    # Run bars end 9:35, 9:40, ...: the 9:30-10:30 bucket first shows on the bar ending 10:30.
    first_today = 6 * 7  # index of 2026-03-16's first bucket among the larger bars
    assert values[10] == float(higher.bars[first_today - 1].close)  # yesterday's last
    assert values[11] == float(higher.bars[first_today].close)


def test_larger_intraday_buckets_refuse_a_run_longer_than_the_session_limit() -> None:
    days = [date(2025, 1, 2) + timedelta(days=n) for n in range(200)]
    bars = [bar(epoch(d, 9, 30), epoch(d, 9, 35), 1.0) for d in days if d.weekday() < 5]
    item = InstrumentInput(AAPL, "America/New_York", bars, {"timeframe": "5m"})
    with pytest.raises(InvalidBarsQueryError, match=f"at most {MAX_HIGHER_SESSIONS} sessions"):
        load_higher(Minutes(), item, "60m", lookback=1)


# --- a whole run ----------------------------------------------------------------------


def test_a_run_pins_the_larger_bars_and_validates(tmp_path: Path) -> None:
    get_bars = Daily()
    runner = BacktestRunner(
        BacktestStore(tmp_path / "backtests.sqlite3", lambda: NOW),
        lambda: get_bars,
    )
    try:
        strategy = runner.save_strategy(
            "weekly trend",
            {
                "type": "rules",
                "entry": {
                    "op": "gt",
                    "left": {"price": "close"},
                    "right": {"indicator": "sma", "params": {"length": 4}, "timeframe": "1w"},
                },
                "exit": None,
                "sizing": {"mode": "fixed_shares", "value": 1},
            },
        )
        run = runner.submit(
            strategy["strategy_id"],
            strategy["version"],
            {
                "instrument_ids": [AAPL],
                "timeframe": "1d",
                "start_date": "2026-03-02",
                "end_date": "2026-06-30",
                "initial_capital": "10000",
                "currency": "USD",
            },
        )
        assert runner.wait_idle()
        stored = runner.store.run(run["run_id"])
        assert stored["status"] == "succeeded", stored["error"]
        results = runner.store.results(run["run_id"])
        assert results is not None
    finally:
        runner.stop()
    validate_document(results)
    (pin,) = results["inputs"]
    (weekly,) = pin["higher_timeframes"]
    assert weekly["timeframe"] == "1w"
    assert weekly["warmup_bars"] == 4 * 3 + 5
    assert len(weekly["bars_sha256"]) == 64
    # The rising synthetic closes stay above their weekly average: it enters.
    assert results["metrics"]["trade_count"] >= 1 or results["fills"]
