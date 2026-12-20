"""Structured technique card (card schema v2, user decision 2026-11-14 "(b) 구조화 출력").

Free-text cards (`card_schema`, v1) could not be scored: matching words could not tell a
condition said in one shorter sentence from one left out (#SIW-lib-14). Here every entry / exit /
stop-loss condition has slots — what is compared, how, with what, on which timeframe — so the
script compares slot by slot, and every number carries the quote of the line that says it
(`value_citations`). The slots are close to the rule builder's JSON (ADR 0042), the next step.

Strict structured output: every property required, `additionalProperties: false`, nullable
numbers as ["number", "null"], repeated objects defined once in `$defs` (Anthropic refuses a
grammar written out many times — #SIW-lib-5). Check any change with one strict haiku call.
"""

from __future__ import annotations

from typing import Any

import jsonschema

STRUCTURED_SCHEMA_NAME = "technique_card_structured"
STRUCTURED_SCHEMA_VERSION = 2

SIDES = ("long", "short", "both")
COMPARATORS = (
    "cross_above",
    "cross_below",
    "above",
    "below",
    "at_or_above",
    "at_or_below",
    "equal",
    "touch",
    "rises",
    "falls",
    "none",
    "other",
)
OPERAND_KINDS = (
    "price",  # a price series of the bar: close, high, previous_high ...
    "indicator",  # an indicator line: ema, atr, bollinger_upper ...
    "value",  # a plain number: RSI 30, 500,000 shares
    "percent",  # a percentage of price or of the account: 2 (%)
    "atr_multiple",  # so many ATR (or N) from a price
    "range_multiple",  # so many times a bar's range
    "bars",  # a count of bars or days: hold 3 days, within 15 bars
    "none",
    "other",
)
NAMES = (
    "close", "open", "high", "low", "volume", "entry_price", "stop_price", "target_price",
    "previous_close", "previous_high", "previous_low", "previous_range",
    "highest_high", "lowest_low", "highest_close", "lowest_close",
    "ma", "ema", "sma", "wma", "rsi", "atr", "macd", "macd_signal", "macd_histogram",
    "bollinger_upper", "bollinger_middle", "bollinger_lower", "bollinger_width",
    "adx", "plus_di", "minus_di", "stochastic_k", "stochastic_d", "vwap", "obv",
    "volume_average", "trading_value", "market_cap", "units", "holding_bars",
    "candle", "none", "other",
)  # fmt: skip


def _object(properties: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


_NUMBER_OR_NULL = {"type": ["number", "null"]}
_CITATION = _object(
    {
        "locator": {
            "type": "string",
            "description": "Transcript time mm:ss (or h:mm:ss) of the quoted line, or p.<page>.",
        },
        "quote": {"type": "string", "description": "The source's words copied exactly, short."},
    }
)
_OPERAND = _object(
    {
        "kind": {"type": "string", "enum": list(OPERAND_KINDS)},
        "name": {"type": "string", "enum": list(NAMES)},
        "period": {**_NUMBER_OR_NULL, "description": "Indicator or look-back length, if said."},
        "value": {**_NUMBER_OR_NULL, "description": "The number for value/percent/multiple/bars."},
    }
)
_VALUE_CITATION = _object(
    {
        "value": {"type": "number", "description": "A number used in this condition."},
        "locator": {"type": "string"},
        "quote": {"type": "string", "description": "The exact words where the source says it."},
    }
)
_CONDITION = _object(
    {
        "field": {"type": "string", "enum": ["entry", "exit", "stop_loss"]},
        "side": {"type": "string", "enum": list(SIDES)},
        "text": {"type": "string", "description": "The condition in one sentence."},
        "basis": {"type": "string", "enum": ["source", "claude_inference"]},
        "left": {"$ref": "#/$defs/operand"},
        "comparator": {"type": "string", "enum": list(COMPARATORS)},
        "right": {"$ref": "#/$defs/operand"},
        "timeframe": {"type": "string", "description": "Chart period of this condition, or ''."},
        "citations": {"type": "array", "items": {"$ref": "#/$defs/citation"}},
        "value_citations": {"type": "array", "items": {"$ref": "#/$defs/value_citation"}},
    }
)
_STATEMENT = _object(
    {
        "text": {"type": "string"},
        "basis": {"type": "string", "enum": ["source", "claude_inference"]},
        "citations": {"type": "array", "items": {"$ref": "#/$defs/citation"}},
    }
)
_AMBIGUITY = _object(
    {
        "text": {"type": "string", "description": "What the source leaves vague."},
        "question": {"type": "string", "description": "The question to ask the user."},
        "citations": {"type": "array", "items": {"$ref": "#/$defs/citation"}},
    }
)

STRUCTURED_SCHEMA: dict[str, Any] = {
    **_object(
        {
            "source_id": {"type": "string"},
            "title": {"type": "string"},
            "conditions": {"type": "array", "items": {"$ref": "#/$defs/condition"}},
            **{
                name: {"type": "array", "items": {"$ref": "#/$defs/statement"}}
                for name in ("timeframe", "universe", "position", "inexpressible")
            },
            "ambiguities": {"type": "array", "items": {"$ref": "#/$defs/ambiguity"}},
        }
    ),
    "$defs": {
        "citation": _CITATION,
        "operand": _OPERAND,
        "value_citation": _VALUE_CITATION,
        "condition": _CONDITION,
        "statement": _STATEMENT,
        "ambiguity": _AMBIGUITY,
    },
}


# --- v3: the strategy framework's slots (ADR 0068, user decision 2026-12-20) ---------------
#
# Conditions gain the field "selection" (filters that pick today's candidates, and multi-day
# setups); the rest of the framework's slots are statements. v2 cards are read through
# `to_framework` (universe -> market, position -> sizing; the new slots stay empty).

FRAMEWORK_SCHEMA_NAME = "technique_card_framework"
FRAMEWORK_SCHEMA_VERSION = 3
FRAMEWORK_CONDITION_FIELDS = ("selection", "entry", "exit", "stop_loss")
# Statement slots, in the order the card screen shows them: the optional slots of ADR 0068
# §1 (stop-loss is a condition field), then the premises, then what no rule can test.
FRAMEWORK_STATEMENT_FIELDS = (
    "regime",  # market regime: index state, trade or not, or rules swapped by regime
    "sizing",  # size per trade, size from a loss limit, positions held at once
    "scaling",  # split entries / exits and their sizes ("one entry, no split" too)
    "holding",  # hold-while rules, no target, expected holding period
    "execution",  # when and how orders go: auction, next open, limit, skip if not reached
    "reentry",  # buying again after an exit; adding to a winner allowed or not
    "ranking",  # which candidates first when there are more than the slots
    "timeframe",  # the chart periods, higher-timeframe trend checks
    "market",  # premise: which market, or a single-stock example
    "data_needs",  # premise: data beyond price bars (NAV gap, after-hours quotes ...)
    "inexpressible",  # what no rule can test (theme "끼", gut feel, philosophy)
)
AMBIGUITY_FIELDS = (*FRAMEWORK_CONDITION_FIELDS, *FRAMEWORK_STATEMENT_FIELDS[:-1], "card")

_FRAMEWORK_CONDITION = {
    **_CONDITION,
    "properties": {
        **_CONDITION["properties"],
        "field": {"type": "string", "enum": list(FRAMEWORK_CONDITION_FIELDS)},
    },
}
_FRAMEWORK_AMBIGUITY = _object(
    {
        "field": {
            "type": "string",
            "enum": list(AMBIGUITY_FIELDS),
            "description": "The slot this vague point belongs to; card when it is about all.",
        },
        **_AMBIGUITY["properties"],
    }
)

FRAMEWORK_SCHEMA: dict[str, Any] = {
    **_object(
        {
            "source_id": {"type": "string"},
            "title": {"type": "string"},
            "conditions": {"type": "array", "items": {"$ref": "#/$defs/condition"}},
            **{
                name: {"type": "array", "items": {"$ref": "#/$defs/statement"}}
                for name in FRAMEWORK_STATEMENT_FIELDS
            },
            "ambiguities": {"type": "array", "items": {"$ref": "#/$defs/ambiguity"}},
        }
    ),
    "$defs": {
        "citation": _CITATION,
        "operand": _OPERAND,
        "value_citation": _VALUE_CITATION,
        "condition": _FRAMEWORK_CONDITION,
        "statement": _STATEMENT,
        "ambiguity": _FRAMEWORK_AMBIGUITY,
    },
}

SCHEMAS = {
    STRUCTURED_SCHEMA_VERSION: (STRUCTURED_SCHEMA_NAME, STRUCTURED_SCHEMA),
    FRAMEWORK_SCHEMA_VERSION: (FRAMEWORK_SCHEMA_NAME, FRAMEWORK_SCHEMA),
}
# New extractions use v2 until the gateway has evaluated v3 (ADR 0068 §7); v3 is chosen per run.
DEFAULT_SCHEMA_VERSION = STRUCTURED_SCHEMA_VERSION


def structured_response_schema(version: int = STRUCTURED_SCHEMA_VERSION) -> dict[str, Any]:
    name, schema = SCHEMAS[version]
    return {"name": name, "strict": True, "schema": schema}


def is_framework(card: object) -> bool:
    """A v3 card (it has the framework's slots); a v2 card has `universe` and `position`."""
    return isinstance(card, dict) and "market" in card


def to_framework(card: dict[str, Any]) -> dict[str, Any]:
    """A card in v3 shape. v2: universe -> market, position -> sizing, the new slots empty, every
    ambiguity's slot `card` (v2 did not say which slot). A v3 card comes back unchanged."""
    if is_framework(card):
        return card
    out: dict[str, Any] = {
        "source_id": card.get("source_id", ""),
        "title": card.get("title", ""),
        "conditions": list(card.get("conditions") or []),
    }
    renamed = {"market": "universe", "sizing": "position"}
    for name in FRAMEWORK_STATEMENT_FIELDS:
        out[name] = list(card.get(renamed.get(name, name)) or [])
    out["ambiguities"] = [{"field": "card", **a} for a in card.get("ambiguities") or []]
    return out


def to_v2(card: dict[str, Any]) -> dict[str, Any]:
    """A v3 card in v2 shape, for scoring against v2 answer cards: selection conditions count as
    entry (the rule builder joins them to entry, ADR 0068 §5), market -> universe, sizing ->
    position, the other new slots are dropped (their citations are still checked)."""
    if not is_framework(card):
        return card
    return {
        "source_id": card.get("source_id", ""),
        "title": card.get("title", ""),
        "conditions": [
            {**c, "field": "entry"} if c.get("field") == "selection" else c
            for c in card.get("conditions") or []
        ],
        "timeframe": list(card.get("timeframe") or []),
        "universe": list(card.get("market") or []),
        "position": list(card.get("sizing") or []),
        "inexpressible": list(card.get("inexpressible") or []),
        "ambiguities": [
            {k: v for k, v in a.items() if k != "field"} for a in card.get("ambiguities") or []
        ],
    }


def validate_structured(card: object, version: int | None = None) -> list[str]:
    """Schema errors; `version` None picks v3 for a card with the framework's slots."""
    if version is None:
        version = FRAMEWORK_SCHEMA_VERSION if is_framework(card) else STRUCTURED_SCHEMA_VERSION
    validator = jsonschema.Draft202012Validator(SCHEMAS[version][1])
    errors = sorted(validator.iter_errors(card), key=lambda error: list(error.absolute_path))
    return [
        f"{'/'.join(str(p) for p in error.absolute_path) or '(card)'}: {error.message}"
        for error in errors
    ]
