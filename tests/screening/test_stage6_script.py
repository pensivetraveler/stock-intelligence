"""Stage 6 scripts (ADR 0057 §6, decisions of 2026-11-23 and -320)."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

import pytest

from packages.contracts.validator import validate_document
from services.screening.price_levels import price_levels
from services.screening.stage6_script import (
    script_from_levels,
    stage6_script,
)

SESSION = date(2026, 11, 24)
OPEN = datetime(2026, 11, 24, 14, 30, tzinfo=timezone.utc)
AS_OF = OPEN + timedelta(minutes=30, seconds=20)
CREATED = AS_OF + timedelta(seconds=5)


def _bars(closes: list[str], highs: list[str] | None = None) -> list[dict[str, Any]]:
    highs = highs or closes
    return [
        {
            "interval_start_utc": (OPEN + timedelta(minutes=i)).isoformat().replace("+00:00", "Z"),
            "close": close,
            "high": high,
            "is_final": False,
        }
        for i, (close, high) in enumerate(zip(closes, highs, strict=True))
    ]


def _dilution(*amounts: str) -> dict[str, Any]:
    return {
        "check_id": 11,
        "status": "ok",
        "created_at_utc": "2026-11-24T14:01:00Z",
        "analysis_as_of": "2026-11-24",
        "securities": [
            {
                "id": f"s{i}",
                "kind": "warrant",
                "price": {"amount": amount, "unit": "usd_per_share", "status": "confirmed"},
                "conditions": [],
            }
            for i, amount in enumerate(amounts)
        ],
        "incomplete_reasons": [],
    }


def _off(*bins: tuple[str, str]) -> dict[str, Any]:
    return {
        "check_id": 22,
        "status": "ok",
        "created_at_utc": "2026-11-24T14:01:00Z",
        "data_until_utc": "2026-11-24T14:00:00Z",
        "levels": [{"price_low": low, "price_high": high, "share_pct": "10"} for low, high in bins],
    }


def _stage3(
    state: str = "eligible", at: datetime = AS_OF - timedelta(seconds=20)
) -> dict[str, Any]:
    return {
        "state": state,
        "as_of_utc": at.isoformat().replace("+00:00", "Z"),
        "new_buys_allowed": state == "eligible",
        "rules": {"version": "adr-0057-stage3-test"},
    }


def _run(**kwargs: Any) -> dict[str, Any]:
    kwargs.setdefault("symbol", "ABCD")
    kwargs.setdefault("strategy", "normal")
    kwargs.setdefault("session_date", SESSION)
    kwargs.setdefault("as_of", AS_OF)
    kwargs.setdefault("created_at", CREATED)
    kwargs.setdefault("bars", _bars(["5.00"] * 30, ["5.00"] * 29 + ["5.40"]))
    kwargs.setdefault("dilution", _dilution("6.00"))
    kwargs.setdefault("off_exchange", _off(("4.80", "4.90"), ("5.50", "5.60")))
    kwargs.setdefault("stage3", _stage3())
    made = stage6_script(**kwargs)
    validate_document(made)
    return made


def test_normal_script_has_both_entries_and_the_fixed_policy() -> None:
    made = _run()
    assert made["kind"] == "screening_script"
    assert made["script_id"] == "2026-11-24:ABCD:r1"
    assert made["revision"] == 1 and made["previous_script_id"] is None
    assert made["revision_reason"] == "initial"
    assert made["as_of_utc"] == "2026-11-24T15:00:20Z"
    assert made["new_buys"] == {"allowed": True, "reason": None}
    assert made["sources"]["stage4"] == {
        "dilution_check_id": 11,
        "dilution_state": "used",
        "off_exchange_check_id": 22,
        "off_exchange_state": "used",
    }
    assert made["sources"]["stage3"]["used"] is True
    pull, brk = made["entries"]["pullback"], made["entries"]["breakout"]
    assert pull["state"] == "ready" and pull["placement"] == "rest_now"
    assert pull["limit_price"] == "4.87" and pull["trigger"] is None
    assert pull["stop"]["price"] == "4.46" and pull["stop"]["active"] == "until_first_target"
    assert pull["first_target"]["price"] == "6.09"
    assert pull["first_target"]["sell_pct"] == "80"
    assert pull["quantity"]["shares"] == 205
    assert pull["first_target"]["planned_sell_shares"] == 164  # 205 x 0.8
    assert pull["first_target"]["planned_trailing_shares"] == 41
    assert pull["frame_ids"] == {
        "intraday": "normal.pullback.intraday",
        "multi_day": "normal.pullback.multi_day",
    }
    # Breakout: a trigger plus a limit, not a STOP order.
    assert brk["placement"] == "on_trigger"
    assert brk["trigger"] == {
        "price": "5.57",
        "condition": "price_at_or_above",
        "watch_source": "final_1m_bar_high",
    }
    # 2026-12-03 user decision Q1: limit = trigger + 5%, tick rounding left to the runner.
    assert brk["limit_price"] == "5.8485"
    policy = made["policy"]
    assert policy["breakout_limit"] == {
        "from": "trigger_price",
        "offset_pct": "5",
        "tick_rounding": "runner",
    }
    # Q3: an entry a new revision turns to none has its unfilled buy cancelled.
    assert policy["on_revision_entry_none"] == "cancel_unfilled_keep_filled"
    # Q2: a gap down under the stop or trailing line sells at that bar's open - 2%.
    assert policy["gap_down_exit"] == {
        "when": "opens_below_stop_or_trailing",
        "limit_from": "bar_open",
        "below_pct": "2",
        "tick_rounding": "runner",
    }
    assert policy["entries_cancel_each_other"] is False
    assert policy["entry_expiry"]["minutes_after_placed"] == 60
    assert policy["entry_expiry"]["regular_close_et"] == "16:00"
    assert policy["trailing"]["from_high_pct"] == "8"
    assert policy["trailing"]["replaces_stop"] is True
    assert policy["trailing"]["high_source"] == "regular_final_1m_high"
    # The exit time is the runner's setting; the script records the ADR default only.
    assert policy["holding"]["exit_time_from"] == "runner_setting"
    assert policy["holding"]["adr_default_exit_time_et"] == "19:50"
    assert policy["holding"]["exit_time_verified_in_paper"] is False
    assert policy["holding"]["verification_ref"] == "stock-intelligence-316"
    assert pull["entry_id"] == "2026-11-24:ABCD:pullback"
    assert brk["entry_id"] == "2026-11-24:ABCD:breakout"
    assert pull["first_target"]["recompute_from"] == "average_fill_price"
    assert policy["holding"]["multi_day_max_trading_days"] == 5
    assert made["fingerprint"].startswith("sha256:")


def test_conservative_halves_size_and_takes_profit_earlier() -> None:
    made = _run(strategy="conservative")
    pull = made["entries"]["pullback"]
    assert pull["quantity"]["shares"] == 102  # $500 / 4.87
    assert pull["first_target"]["gain_pct"] == "12.5"
    assert pull["first_target"]["sell_pct"] == "90"
    assert pull["first_target"]["planned_sell_shares"] == 91  # 102 x 0.9 = 91.8, down
    assert pull["frame_ids"]["intraday"] == "conservative.pullback.intraday"
    assert made["entries"]["breakout"]["state"] == "ready"


def test_no_peak_below_means_no_pullback_and_breakout_on_the_day_high() -> None:
    made = _run(dilution=None, off_exchange=_off())
    pull = made["entries"]["pullback"]
    assert pull["state"] == "none" and pull["reason_code"] == "no_price"
    assert pull["limit_price"] is None and pull["quantity"] is None
    brk = made["entries"]["breakout"]
    # No pressure above: the session high 5.40 + 2 ticks.
    assert brk["trigger"]["price"] == "5.42"
    assert brk["limit_price"] == "5.691"
    assert brk["basis"]["source"] == "day_high"
    assert brk["basis"]["rule"] == "day_high_plus_2_ticks"
    assert brk["stop"]["price"] == "4.96"  # 5.40 x 0.92 = 4.968, down


def test_below_one_dollar_boundary_ticks() -> None:
    made = _run(
        bars=_bars(["0.9900"] * 30, ["0.9900"] * 29 + ["0.9999"]),
        dilution=None,
        off_exchange=_off(("0.9000", "0.9100")),
    )
    pull, brk = made["entries"]["pullback"], made["entries"]["breakout"]
    assert pull["limit_price"] == "0.9052"  # 0.905 + 2 small ticks
    assert brk["trigger"]["price"] == "1.01"  # 0.9999 + 0.0001 = 1.00, + 0.01
    assert brk["limit_price"] == "1.0605"


def test_a_buy_price_above_the_budget_gives_zero_shares() -> None:
    made = _run(
        strategy="conservative",
        bars=_bars(["600"] * 30, ["600"] * 29 + ["610"]),
        dilution=None,
        off_exchange=_off(("550", "551")),
    )
    pull = made["entries"]["pullback"]
    assert pull["state"] == "none" and pull["reason_code"] == "zero_shares"
    assert pull["reason"]
    assert made["entries"]["breakout"]["reason_code"] == "zero_shares"


def test_stage3_exclusion_keeps_entries_but_blocks_new_buys() -> None:
    made = _run(stage3=_stage3("excluded"))
    assert made["new_buys"]["allowed"] is False
    assert "excluded" in made["new_buys"]["reason"]
    assert made["entries"]["pullback"]["state"] == "ready"
    assert made["policy"]["on_stage3_exclusion"] == "keep_resting_no_new_buys"
    assert _run(stage3=None)["new_buys"]["allowed"] is False


def test_changed_levels_make_a_new_revision_pointing_at_the_previous() -> None:
    first = _run()
    later = AS_OF + timedelta(minutes=10)
    same = _run(
        as_of=later,
        created_at=later,
        previous=first,
        stage3=_stage3(at=later - timedelta(seconds=20)),
    )
    # Bars ending after the first cut changed nothing the runner acts on: no new revision.
    assert same is not first and same == first
    moved = _run(
        as_of=later,
        created_at=later,
        previous=first,
        off_exchange=_off(("4.60", "4.70"), ("5.50", "5.60")),
        stage3=_stage3(at=later - timedelta(seconds=20)),
    )
    assert moved["revision"] == 2
    assert moved["script_id"] == "2026-11-24:ABCD:r2"
    assert moved["previous_script_id"] == "2026-11-24:ABCD:r1"
    assert moved["revision_reason"] == "levels_changed"
    assert moved["fingerprint"] != first["fingerprint"]
    assert moved["entries"]["pullback"]["limit_price"] == "4.67"
    assert first["entries"]["pullback"]["limit_price"] == "4.87"  # not overwritten
    # The entry keeps its id across revisions, so the runner corrects the same order.
    assert moved["entries"]["pullback"]["entry_id"] == first["entries"]["pullback"]["entry_id"]
    hand = _run(as_of=later, created_at=later, previous=moved, user_buy={"pullback": "4.50"})
    assert hand["revision"] == 3 and hand["revision_reason"] == "user_set"
    assert hand["entries"]["pullback"]["stop"]["rule"] == "buy_minus_7pct"


def test_previous_of_another_symbol_or_a_later_time_is_refused() -> None:
    first = _run()
    with pytest.raises(ValueError):
        _run(symbol="WXYZ", previous=first)
    with pytest.raises(ValueError):
        _run(as_of=AS_OF - timedelta(minutes=1), previous=first)


def test_no_future_data() -> None:
    # A bar ending after as_of with a higher high must not move the breakout fallback.
    bars = _bars(["5.00"] * 31, ["5.00"] * 29 + ["5.40", "9.00"])
    made = _run(bars=bars, dilution=None, off_exchange=None)
    assert made["entries"]["breakout"]["trigger"]["price"] == "5.42"
    # A stage 3 verdict judged after as_of is not used.
    late = _run(stage3=_stage3(at=AS_OF + timedelta(minutes=1)))
    assert late["new_buys"]["allowed"] is False
    assert late["sources"]["stage3"]["used"] is False
    # Stage 5 levels made after as_of are refused.
    levels = price_levels(
        strategy="normal",
        session_date=SESSION,
        as_of=AS_OF + timedelta(minutes=5),
        bars=bars,
        dilution=None,
        off_exchange=None,
    )
    with pytest.raises(ValueError):
        script_from_levels(
            symbol="ABCD", levels=levels, stage3=None, as_of=AS_OF, created_at=CREATED
        )


def test_a_single_share_sells_all_at_the_first_target() -> None:
    made = _run(
        bars=_bars(["800"] * 30, ["800"] * 29 + ["805"]),
        dilution=None,
        off_exchange=_off(("700", "701")),
    )
    pull = made["entries"]["pullback"]
    assert pull["quantity"]["shares"] == 1
    assert pull["first_target"]["planned_sell_shares"] == 1
    assert pull["first_target"]["planned_trailing_shares"] == 0
    assert any("트레일링할 수량이 없다" in note for note in pull["notes"])
