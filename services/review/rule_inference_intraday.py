"""Rule candidates from 5-minute bars before each order (ADR 0064 §4, stage 2 follow-up).

The daily version asks "which days"; this one asks "which moments of the days I traded".

- **Decision time** is the broker's order time (`ordered_at_utc`) of the trade's first
  buy, not the fill time: a fill can come long after the decision (a resting limit),
  and Toss reports the order's *last* fill. Trades without an order time (Kiwoom
  domestic settlement lines, manual and imported records) are left out and counted.
- **Snapshot:** the last 5-minute bar of the regular session that had *ended* by the
  order time, read on that session's bars plus the previous session's for warm-up. A
  rule on 5-minute bars signals at that bar's close and enters at the next bar's open.
  Orders before the first bar of the session ended (pre-market, the opening minutes)
  have no snapshot and are counted.
- **Control:** the other bars of the same session, except the 15 minutes around any of
  that instrument's orders that day and the time a position was open. One block per
  instrument and day, so indicators never run across a gap between distant days.
- Bars come from the configured provider, one instrument from one source; the source is
  reported. Fills are never ordered or timed from the bars.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any

from services.backtest.indicators import Bar
from services.backtest.strategy import RuleEvaluator
from services.review.rule_inference import (
    Feature,
    _ind,
    _Instrument,
    candidates_for,
    exit_levels,
    register_features,
)

TIMEFRAME = "5m"
GUARD = timedelta(minutes=15)

INTRADAY_FEATURES: tuple[Feature, ...] = (
    Feature("m5_rsi14", "RSI(14, 5m)", _ind("rsi", length=14), None, 30),
    Feature("m5_close_vwap", "close/VWAP (5m)", {"price": "close"}, _ind("vwap"), 1),
    Feature("m5_close_ema20", "close/EMA(20, 5m)", {"price": "close"}, _ind("ema", length=20), 20),
    Feature(
        "m5_volume_avg20",
        "volume/avg volume(20, 5m)",
        {"price": "volume"},
        _ind("volma", "average", length=20),
        20,
    ),
    Feature(
        "m5_close_30min",
        "close/close 30 minutes ago",
        {"price": "close"},
        {"price": "close", "offset": 6},
        7,
    ),
    Feature(
        "m5_close_high12",
        "close/1-hour high (5m)",
        {"price": "close"},
        _ind("dc", "upper", length=12),
        12,
    ),
    Feature("m5_bbpb20", "Bollinger %B(20, 5m)", _ind("bbpb", length=20, mult=2), None, 20),
    Feature("m5_atr14_pct", "ATR(14, 5m)/close", _ind("atr", length=14), {"price": "close"}, 30),
)
register_features(INTRADAY_FEATURES)


@dataclass(frozen=True)
class IntradayTrade:
    """One trade of the selection, with the broker's order time of its first buy."""

    trade_id: str
    instrument_id: str
    long: bool
    ordered_at: datetime | None
    held_until: datetime | None  # the last fill, or None when still open / unknown
    return_pct: Any  # Decimal | None, for the exit levels
    holding_days: int | None


@dataclass(frozen=True)
class Block:
    """5-minute bars of the previous session and the entry session (time order)."""

    instrument_id: str
    session: Any  # date of the entry session
    bars: list[Bar]
    ends: list[int]  # each bar's end, epoch seconds
    first_index: int  # index of the entry session's first bar
    zone: str
    source: str


def _block_key(block: Block) -> str:
    return f"{block.instrument_id}@{block.session.isoformat()}"


def _utc(epoch: int) -> datetime:
    return datetime.fromtimestamp(epoch, timezone.utc)


def prepare_blocks(
    trades: Sequence[IntradayTrade], blocks: Mapping[tuple[str, Any], Block]
) -> tuple[dict[str, _Instrument], dict[str, int]]:
    """Instruments keyed by block, and how many entries were left out and why."""
    left_out: dict[str, int] = {}
    instruments: dict[str, _Instrument] = {}
    by_block: dict[tuple[str, Any], list[IntradayTrade]] = {}
    for trade in trades:
        if not trade.long:
            continue
        if trade.ordered_at is None:
            left_out["no broker order time"] = left_out.get("no broker order time", 0) + 1
            continue
        found = next(
            (
                key
                for key, block in blocks.items()
                if key[0] == trade.instrument_id
                and block.ends
                and _utc(block.ends[block.first_index]) - timedelta(minutes=5)
                <= trade.ordered_at
                <= _utc(block.ends[-1])
            ),
            None,
        )
        if found is None:
            left_out["outside the sessions read or no bars"] = (
                left_out.get("outside the sessions read or no bars", 0) + 1
            )
            continue
        by_block.setdefault(found, []).append(trade)
    for key, chosen in by_block.items():
        block = blocks[key]
        item = _Instrument(
            _block_key(block),
            block.bars,
            list[date](_utc(end) for end in block.ends),
            RuleEvaluator({}, block.bars, block.zone),
        )
        orders = sorted(t.ordered_at for t in chosen if t.ordered_at is not None)
        for order in orders:
            limit = int(order.timestamp())
            visible = [i for i, end in enumerate(block.ends) if end <= limit]
            if not visible or visible[-1] < block.first_index:
                left_out["order before the session's first bar ended"] = (
                    left_out.get("order before the session's first bar ended", 0) + 1
                )
                continue
            item.signal[order] = visible[-1]
        held = [
            (t.ordered_at, t.held_until or _utc(block.ends[-1]))
            for t in chosen
            if t.ordered_at is not None
        ]
        signals = set(item.signal.values())
        for i in range(block.first_index, len(block.bars) - 1):
            if i in signals:
                continue
            end = _utc(block.ends[i])
            if any(abs(end - order) <= GUARD for order in orders):
                continue
            if any(start <= end <= until for start, until in held):
                continue
            item.control.append(i)
        if item.signal:
            instruments[item.instrument_id] = item
    return instruments, left_out


def infer_intraday(
    trades: Sequence[IntradayTrade],
    blocks: Mapping[tuple[str, Any], Block],
    skipped: Sequence[dict[str, str]] = (),
    session_scope: str = "regular",
) -> dict[str, Any]:
    """`session_scope`: "regular", or "extended" when the blocks hold pre- and
    after-market bars too (a backtest still runs on regular-session bars only)."""
    instruments, left_out = prepare_blocks(trades, blocks)
    levels = exit_levels(trades)  # type: ignore[arg-type]
    sources = sorted({f"{b.instrument_id}: {b.source}" for b in blocks.values()})
    return candidates_for(
        instruments,
        levels,
        list(skipped),
        INTRADAY_FEATURES,
        timeframe=TIMEFRAME,
        snapshot="last_bar_before_order",
        warmup_unit="5-minute bars",
        extra={
            "left_out": [{"reason": r, "count": n} for r, n in sorted(left_out.items())],
            "bar_sources": sources,
            "session_scope": session_scope,
        },
    )


__all__ = ["INTRADAY_FEATURES", "TIMEFRAME", "Block", "IntradayTrade", "infer_intraday"]
