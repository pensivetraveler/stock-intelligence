"""Stage 6 — the buy/sell script for one candidate and one session (ADR 0057 §6).

A pure function: it fits one candidate's stage 5 price levels into the fixed strategy
frames (stage 2 normal/conservative x entry pullback/breakout x holding intraday/multi-day)
and writes what the stage 7 runner (SIW Agent, paper) should do. It places, changes or
approves no order; turning a script into paper order intents is the runner's job
(dashboard 373, ADR 0044 extension).

Rules (ADR 0057 §6 "2026-11-23 사용자 결정(대시보드 -258)" and §7 -320, newest wins):

- Two entries, one pullback and one breakout, each its own limit buy; they do not cancel
  each other. The pullback rests now. The breakout is not a STOP order (the Kiwoom paper
  server refuses STOP and STOP LIMIT with RC4065, ADR 0044): it is a trigger price plus a
  limit intent, and the runner watches the price and sends the limit when it is reached.
  The limit is the trigger price + 5% (2026-12-03 user decision Q1); the runner rounds it
  to a valid tick.
- Exits per entry: first take-profit at buy +25% selling 80% (conservative +12.5%, 90%);
  the rest trails 8% under the high, and the trailing replaces the fixed stop (basis x
  0.92). The stop is watched by the runner and sent as a limit (no broker stop in paper).
- Holding: at the intraday exit time a position that has taken its first profit carries
  over as multi-day (at most 5 trading days, sold at the same time on the 5th); one that
  has not is sold in full. The exit time is the runner's setting, not part of the script
  (a broker fact: changing it must not make a revision); the script records the ADR
  default 19:50 ET and that the paper server has not confirmed it (dashboard 316: late
  after-hours orders were refused with RC4058 on 2026-11-27).
- The first take-profit is a percentage of the average fill price (the runner recomputes
  it); the price here is a reference from the planned limit. The stop is a fixed price.
- Shares are a request: the runner may reduce or refuse them under its limits. Each entry
  carries an `entry_id` that stays the same across revisions, so a correction continues
  the same order; `script_id` names the revision.
- The breakout trigger and the trailing high are watched on final 1m bars (the runner has
  no trade feed); the trailing high moves on regular-session bars only (ADR 0044).
- An unfilled buy is cancelled 60 minutes after it was first placed or at the regular
  close (16:00 ET), whichever comes first. A correction does not restart the clock.
- A gap down that opens under the stop or the trailing line sells with a limit at that
  bar's open - 2% (2026-12-03 user decision Q2); the runner rounds it to a valid tick.
- Excluded at stage 3: resting buys and positions stay; no new buy.
- An entry that a new revision turns to `none`: its unfilled buy is cancelled; a filled
  position stays (2026-12-03 user decision Q3).
- Revisions: a changed script is a new document with `revision + 1` pointing at the
  previous one; nothing is overwritten. When the executable part (`fingerprint`) did not
  change, no new revision is made.

No future data: stage 5 levels made after `as_of` are refused, and a stage 3 state
judged after `as_of` is not used (new buys are then not allowed).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from datetime import date, datetime, timezone
from decimal import ROUND_FLOOR, Decimal
from typing import Any, Literal

from services.screening.price_levels import price_levels

VERSION = "stage6-script-3"
RULES_VERSION = "adr-0057-stage6-2026-12-03b"
LABEL = "매수·매도 스크립트(6단계)"
SCHEMA_VERSION = "0.1"

Strategy = Literal["normal", "conservative"]

ADR_INTRADAY_EXIT_ET = "19:50"
REGULAR_CLOSE_ET = "16:00"
ENTRY_EXPIRY_MINUTES = 60
MULTI_DAY_MAX_TRADING_DAYS = 5
EXIT_TIME_CHECK = "stock-intelligence-316"
ENTRIES = ("pullback", "breakout")
# 2026-12-03 user decision (Q1, "1. 5%"): the breakout limit is the trigger price + 5%.
# Tick rounding is the runner's job.
BREAKOUT_LIMIT_OFFSET_PCT = Decimal("5")
# 2026-12-03 user decision (Q2, "시가−2%"): a gap down that opens under the stop or the
# trailing line sells at that bar's open x 0.98. Tick rounding is the runner's job.
GAP_DOWN_EXIT_BELOW_OPEN_PCT = Decimal("2")

NOTE_PROPOSAL = "스크립트는 실행 계획이다. 주문은 7단계 SIW Agent(모의)가 이 문서를 받아 따로 낸다."
NOTE_EXIT_TIME = (
    "당일 청산 시각은 실행기 설정이다(ADR 기본 19:50 ET). 키움 해외 모의가 그 시각의 장외 "
    "주문을 받는지 확인되지 않았다(stock-intelligence-316: 2026-11-27 늦은 애프터마켓 주문은 "
    "RC4058로 거절)."
)
NOTE_BREAKOUT_TRIGGER = (
    "돌파는 STOP 주문이 아니다: 실행기가 발동 가격 도달을 감시하다 지정가(발동 가격 + 5%, "
    "호가 반올림은 실행기)를 낸다(키움 모의 STOP 거절 RC4065)."
)


def _utc(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _parse(text: Any) -> datetime:
    return datetime.fromisoformat(str(text).replace("Z", "+00:00"))


def _text(value: Decimal) -> str:
    text = format(value.normalize(), "f")
    return "0" if text in ("-0", "") else text


def script_id(session_date: str, symbol: str, revision: int) -> str:
    return f"{session_date}:{symbol}:r{revision}"


def frame_id(strategy: str, entry: str, holding: str) -> str:
    """One of the eight frames, such as `normal.pullback.intraday`."""
    return f"{strategy}.{entry}.{holding}"


def _policy() -> dict[str, Any]:
    return {
        "on_stage3_exclusion": "keep_resting_no_new_buys",
        "entries_cancel_each_other": False,
        "entry_expiry": {
            "minutes_after_placed": ENTRY_EXPIRY_MINUTES,
            "regular_close_et": REGULAR_CLOSE_ET,
            "rule": "earlier_of",
            "clock_from": "first_placed",
        },
        "stop_execution": "watched_limit",
        "breakout_limit": {
            "from": "trigger_price",
            "offset_pct": _text(BREAKOUT_LIMIT_OFFSET_PCT),
            "tick_rounding": "runner",
        },
        "on_revision_entry_none": "cancel_unfilled_keep_filled",
        "gap_down_exit": {
            "when": "opens_below_stop_or_trailing",
            "limit_from": "bar_open",
            "below_pct": _text(GAP_DOWN_EXIT_BELOW_OPEN_PCT),
            "tick_rounding": "runner",
        },
        "trailing": {
            "from_high_pct": "8",
            "starts": "after_first_target",
            "replaces_stop": True,
            "high_source": "regular_final_1m_high",
        },
        "holding": {
            "choice": "by_first_target_at_exit_time",
            "multi_day_max_trading_days": MULTI_DAY_MAX_TRADING_DAYS,
            # The exit time is the runner's setting (a broker fact, dashboard 316), not part
            # of the script, so changing it makes no revision. The ADR default is recorded.
            "exit_time_from": "runner_setting",
            "adr_default_exit_time_et": ADR_INTRADAY_EXIT_ET,
            "exit_time_verified_in_paper": False,
            "verification_ref": EXIT_TIME_CHECK,
        },
    }


def _first_target(frame: Mapping[str, Any], shares: int) -> dict[str, Any]:
    target = frame["first_target"]
    sell_pct = Decimal(str(target["sell_pct"]))
    planned = int((shares * sell_pct / 100).to_integral_value(ROUND_FLOOR))
    planned = min(shares, max(1, planned)) if shares > 0 else 0
    return {
        "price": target["price"],
        "gain_pct": target["gain_pct"],
        "sell_pct": target["sell_pct"],
        "rule": target["rule"],
        "rounding": "floor_min_1",
        "planned_sell_shares": planned,
        "planned_trailing_shares": shares - planned,
        "price_from": "planned_limit",
        "recompute_from": "average_fill_price",
    }


def _none_entry(entry_id: str, entry: str, code: str, reason: str | None) -> dict[str, Any]:
    return {
        "entry_id": entry_id,
        "state": "none",
        "reason_code": code,
        "reason": reason,
        "placement": "rest_now" if entry == "pullback" else "on_trigger",
        "order_type": "limit",
        "limit_price": None,
        "trigger": None,
        "quantity": None,
        "basis": None,
        "stop": None,
        "first_target": None,
        "frame_ids": None,
        "notes": [],
    }


def entry_id(session_date: str, symbol: str, entry: str) -> str:
    """The entry's id across revisions: a correction continues the same order."""
    return f"{session_date}:{symbol}:{entry}"


def _entry(
    made_id: str, entry: str, frame: Mapping[str, Any], strategy: str, current: Decimal | None
) -> dict[str, Any]:
    if frame.get("state") != "set" or frame.get("buy") is None:
        return _none_entry(made_id, entry, "no_price", frame.get("reason"))
    quantity = frame["quantity"]
    shares = int(quantity["shares"])
    if shares <= 0:
        return _none_entry(made_id, entry, "zero_shares", quantity.get("reason"))
    buy = frame["buy"]
    limit = Decimal(str(buy["price"]))
    notes = list(frame.get("notes") or [])
    trigger = None
    if entry == "breakout":
        trigger_price = limit
        trigger = {
            "price": buy["price"],
            "condition": "price_at_or_above",
            "watch_source": "final_1m_bar_high",
        }
        limit = trigger_price * (Decimal(100) + BREAKOUT_LIMIT_OFFSET_PCT) / Decimal(100)
        if current is not None and current >= trigger_price:
            notes.append("기준 시각 현재가가 이미 발동 가격 이상이다.")
    first_target = _first_target(frame, shares)
    if first_target["planned_trailing_shares"] == 0:
        notes.append("수량이 적어 첫 익절에서 모두 팔린다: 트레일링할 수량이 없다.")
    stop = frame["stop"]
    return {
        "entry_id": made_id,
        "state": "ready",
        "reason_code": None,
        "reason": None,
        "placement": "rest_now" if entry == "pullback" else "on_trigger",
        "order_type": "limit",
        "limit_price": _text(limit),
        "trigger": trigger,
        "quantity": {
            "shares": shares,
            "budget_usd": quantity["budget_usd"],
            "cost_usd": quantity["cost_usd"],
        },
        "basis": {"rule": buy["rule"], **(buy.get("basis") or {})},
        "stop": {
            "price": stop["price"],
            "rule": stop["rule"],
            "basis_price": stop["basis_price"],
            "active": "until_first_target",
        },
        "first_target": first_target,
        "frame_ids": {
            "intraday": frame_id(strategy, entry, "intraday"),
            "multi_day": frame_id(strategy, entry, "multi_day"),
        },
        "notes": notes,
    }


def _stage3(stage3: Mapping[str, Any] | None, as_of: datetime) -> tuple[dict[str, Any], str | None]:
    """The stage 3 source and, when new buys are not allowed, why."""
    if stage3 is None:
        return (
            {"state": None, "as_of_utc": None, "rules": None, "used": False},
            "3단계 상태가 없다.",
        )
    judged = stage3.get("as_of_utc")
    source = {
        "state": stage3.get("state"),
        "as_of_utc": judged,
        "rules": (stage3.get("rules") or {}).get("version"),
        "used": True,
    }
    if judged is not None and _parse(judged) > as_of:
        return (
            {**source, "used": False},
            "3단계 판정이 기준 시각보다 늦다(미래 자료): 쓰지 않는다.",
        )
    if judged is None:
        return {**source, "used": False}, "3단계가 아직 판정하지 않았다."
    if not stage3.get("new_buys_allowed"):
        return (
            source,
            f"3단계 상태가 {stage3.get('state')}이다: 새 매수 없음, 걸린 매수·보유는 그대로.",
        )
    return source, None


def fingerprint(document: Mapping[str, Any]) -> str:
    """A hash of what the runner acts on: entries, policy, strategy and new buys."""
    part = {
        "strategy": document["strategy"],
        "new_buys_allowed": document["new_buys"]["allowed"],
        "policy": document["policy"],
        "entries": {
            name: {key: value for key, value in entry.items() if key != "notes"}
            for name, entry in document["entries"].items()
        },
    }
    canonical = json.dumps(part, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def script_from_levels(
    *,
    symbol: str,
    levels: Mapping[str, Any],
    stage3: Mapping[str, Any] | None,
    as_of: datetime,
    created_at: datetime,
    instrument_id: str | None = None,
    previous: Mapping[str, Any] | None = None,
    revision_reason: str | None = None,
) -> dict[str, Any]:
    """One candidate's stage 6 script at `as_of` from its stage 5 levels.

    `levels` is a `price_levels` document; `stage3` the candidate's stage 3 result (state,
    `new_buys_allowed`, `as_of_utc`, rules) or None. With `previous` (the last script of the
    same symbol and session) the result is its next revision; when nothing the runner acts
    on changed, `previous` itself is returned."""
    if as_of.tzinfo is None or created_at.tzinfo is None:
        raise ValueError("as_of and created_at must be timezone-aware")
    if _parse(levels["as_of_utc"]) > as_of:
        raise ValueError("stage 5 levels were made after as_of (future data)")
    session_date = str(levels["session_date"])
    strategy = str(levels["strategy"])
    if previous is not None:
        if previous["symbol"] != symbol or previous["session_date"] != session_date:
            raise ValueError("previous script is for another symbol or session")
        if _parse(previous["as_of_utc"]) > as_of:
            raise ValueError("previous script is later than as_of")
    market = levels.get("market") or {}
    current = None if market.get("price") is None else Decimal(str(market["price"]))
    stage3_source, blocked = _stage3(stage3, as_of)
    entries = {
        name: _entry(
            entry_id(session_date, symbol, name), name, levels["frames"][name], strategy, current
        )
        for name in ENTRIES
    }
    user_set = any((entry.get("basis") or {}).get("source") == "user" for entry in entries.values())
    revision = 1 if previous is None else int(previous["revision"]) + 1
    reason = revision_reason or (
        "initial" if previous is None else ("user_set" if user_set else "levels_changed")
    )
    sources = levels.get("sources") or {}
    dilution = sources.get("dilution") or {}
    off_exchange = sources.get("off_exchange") or {}
    notes = [NOTE_PROPOSAL, NOTE_EXIT_TIME]
    if entries["breakout"]["state"] == "ready":
        notes.append(NOTE_BREAKOUT_TRIGGER)
    document: dict[str, Any] = {
        "kind": "screening_script",
        "schema_version": SCHEMA_VERSION,
        "label": LABEL,
        "version": VERSION,
        "rules": RULES_VERSION,
        "script_id": script_id(session_date, symbol, revision),
        "revision": revision,
        "previous_script_id": None if previous is None else previous["script_id"],
        "revision_reason": reason,
        "fingerprint": "",
        "symbol": symbol,
        "instrument_id": instrument_id,
        "market": "us",
        "session_date": session_date,
        "as_of_utc": _utc(as_of),
        "created_at_utc": _utc(created_at),
        "strategy": strategy,
        "sources": {
            "stage5": {
                "version": levels["version"],
                "rules": levels["rules"],
                "as_of_utc": levels["as_of_utc"],
                "price": market.get("price"),
                "price_bar_utc": market.get("price_bar_utc"),
            },
            "stage4": {
                "dilution_check_id": dilution.get("check_id"),
                "dilution_state": dilution.get("state"),
                "off_exchange_check_id": off_exchange.get("check_id"),
                "off_exchange_state": off_exchange.get("state"),
            },
            "stage3": stage3_source,
        },
        "new_buys": {"allowed": blocked is None, "reason": blocked},
        "policy": _policy(),
        "entries": entries,
        "notes": notes,
    }
    document["fingerprint"] = fingerprint(document)
    if previous is not None and previous.get("fingerprint") == document["fingerprint"]:
        return dict(previous)
    return document


def stage6_script(
    *,
    symbol: str,
    strategy: Strategy,
    session_date: date,
    as_of: datetime,
    created_at: datetime,
    bars: Sequence[Mapping[str, Any]],
    dilution: Mapping[str, Any] | None,
    off_exchange: Mapping[str, Any] | None,
    stage3: Mapping[str, Any] | None,
    instrument_id: str | None = None,
    user_buy: Mapping[str, Any] | None = None,
    previous: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Stage 5 levels at `as_of` (only bars and checks known by then), then the script."""
    levels = price_levels(
        strategy=strategy,
        session_date=session_date,
        as_of=as_of,
        bars=bars,
        dilution=dilution,
        off_exchange=off_exchange,
        stage3_pass_utc=None,
        user_buy=user_buy,
    )
    return script_from_levels(
        symbol=symbol,
        levels=levels,
        stage3=stage3,
        as_of=as_of,
        created_at=created_at,
        instrument_id=instrument_id,
        previous=previous,
    )
