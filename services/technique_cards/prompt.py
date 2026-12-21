"""The card extraction prompt (ADR 0056 §3), shared by the eval set and, later, the product.

v2 (2026-11-13): v1 let every model put stated-but-unmeasured remarks ("양봉이 힘 있게",
"시장 분위기가 좋을 때") into entry/exit (synthetic eval, misplaced 2-9 per model).
"""

from __future__ import annotations

PROMPT_VERSION = 2

SYSTEM = """You read a trading lesson (a video transcript or a document) and write a technique \
card: the buy and sell conditions the source states, each with its citation. You never invent a \
condition. The card feeds a backtest; a wrong condition costs money, a missing one costs nothing."""

INSTRUCTIONS = """Write the technique card for the source below as JSON matching the schema.

Rules:
- Only conditions the source states. If you infer something the source does not say, mark it \
basis "claude_inference" and keep it out of entry, exit and stop_loss.
- Every sourced statement has at least one citation: locator is the transcript time of the line \
where the words start (mm:ss as shown, or h:mm:ss), quote is the source's words copied exactly, \
one sentence or less. Do not paraphrase inside quote.
- Fields: timeframe (chart period), universe (which stocks), entry (buy conditions), exit \
(sell / take-profit conditions), stop_loss (stop-loss and trailing stops), position (size), \
inexpressible (advice no rule can test, such as market mood or gut feel).
- entry, exit and stop_loss hold only conditions a backtest can test as stated (a number, a \
level, an indicator crossing). A stated condition with no measure ("volume should surge", \
"a strong candle", "when it gets near the line", "exit if it looks unclear") goes to \
ambiguities if a number could settle it, otherwise to inexpressible. Never put it in both.
- ambiguities: anything vague the user must settle before a backtest (for example "a bit", \
"strong", "near" with no number). Give the question to ask the user.
- One condition per statement. Write text in the source's language. Empty lists when absent.
- The transcript may be automatic captions: no punctuation, sentences split across lines.

source_id: {source_id}
title: {title}

Source:
{source}"""


def user_prompt(source_id: str, title: str, source: str) -> str:
    return INSTRUCTIONS.format(source_id=source_id, title=title, source=source)


# --- v3: structured cards (card schema v2, user decision 2026-11-14) -----------------------

STRUCTURED_PROMPT_VERSION = 3

STRUCTURED_SYSTEM = SYSTEM

STRUCTURED_INSTRUCTIONS = """Write the technique card for the source below as JSON matching the \
schema. Each entry / exit / stop-loss rule is one item of `conditions`, written in slots.

Rules:
- Only rules the source states as part of this technique. Comparisons with other versions, \
backtest variations, parameter sweeps and anecdotes are not rules. If you infer something the \
source does not say, mark it basis "claude_inference".
- Rules stated as "no / never / only" are rules too: long only, no profit target, no stop, \
skip a signal, do not trade when ... — write them as conditions (comparator "none" or "other" \
when they have no comparison).
- Slots: field (entry, exit incl. take profit, stop_loss incl. trailing), side (long, short or \
both), left · comparator · right (for example close cross_above ema period 20; rsi below value \
30; stop_price below entry_price by atr_multiple 2; holding_bars at_or_above bars 3), timeframe \
of the condition or "". Use name "other" and comparator "other" when no slot fits, and say it \
in text. period and value are null unless the source says the number.
- Every number in a condition (period or value) has a value_citation: the number, and the \
locator and exact quote of the line where the source says it. Do not cite one line for a \
number said on another. Numbers said in words count ("fifty", "두 배").
- Every condition and statement has citations: {locator_rule}
- A stated rule with no measure ("volume should surge", "a strong candle", "near the line") is \
not a condition: put it in ambiguities if a number could settle it (give the question to ask \
the user), otherwise in inexpressible. Never in both.
- timeframe, universe, position (size) and inexpressible are short statements with citations. \
Write text in the source's language. Empty lists when absent.
{source_note}
{part_note}
source_id: {source_id}
title: {title}

Source:
{source}"""


# --- v4: the strategy framework's slots (card schema v3, ADR 0068, 2026-12-20) ------------
# v4 evaluated 2026-12-20 (ADR 0068 §8-9). v5 (2026-12-21) added a several-methods line after
# luna kept only the final method of ZZ63; it hurt other sources (ADR 0068 §11). v6
# (2026-12-21) narrows it to separate complete setups; not evaluated yet.

FRAMEWORK_PROMPT_VERSION = 6

FRAMEWORK_INSTRUCTIONS = """Write the technique card for the source below as JSON matching the \
schema. Each selection / entry / exit / stop-loss rule is one item of `conditions`, written in \
slots.

Rules:
- Only rules the source states as part of this technique. Comparisons with other versions, \
backtest variations, parameter sweeps and anecdotes are not rules. If you infer something the \
source does not say, mark it basis "claude_inference".
- When the source teaches two or more separate setups, each complete with its own entry and \
exit (method A, then method B, then the author's own), write the rules of each, naming the \
setup at the start of text ("A: ...", "W-bottom: ..."), even when the source later tests, \
criticises or replaces it, and put the source's verdict on it (it broke even, the author \
prefers another) in inexpressible. Steps that build one method (rules or filters added one by \
one, other numbers tried) are not separate setups: write that method once, with its final \
rules and no name.
- Rules stated as "no / never / only" are rules too: long only, no profit target, no stop, \
skip a signal, do not trade when ... — write them as conditions (comparator "none" or "other" \
when they have no comparison).
- field: selection = which stocks become today's candidates (filters such as minimum trading \
value, exclude after a surge, and multi-day setups that must exist before a buy, such as a \
base candle then a pullback); entry = the moment to buy once a stock is a candidate; exit = \
sell incl. take profit; stop_loss = loss-limiting exits incl. trailing stops. When one rule is \
both the exit and the stop (sell when the close breaks the 10-day low), write it once as exit.
- Slots: side (long, short or both), left · comparator · right (for example close cross_above \
ema period 20; rsi below value 30; stop_price below entry_price by atr_multiple 2; \
holding_bars at_or_above bars 3), timeframe of the condition or "". Use name "other" and \
comparator "other" when no slot fits, and say it in text. period and value are null unless \
the source says the number.
- Every number in a condition (period or value) has a value_citation: the number, and the \
locator and exact quote of the line where the source says it. Do not cite one line for a \
number said on another. Numbers said in words count ("fifty", "두 배").
- Every condition and statement has citations: {locator_rule}
- Statements (short sentences with citations), one idea each: regime (market or index state: \
trade only when the index is above its 20-day line, or other rules in a falling market), \
sizing (money per trade, size from a loss limit, positions at once), scaling (split buys or \
sells and their shares; also "one buy, no split"), holding (hold while ..., no target, how \
long trades last), execution (when and how orders are placed: closing auction, next open, \
limit price, skip when the price is not reached), reentry (buying again after an exit, adding \
to a winner or not), ranking (which candidates first when there are too many), timeframe \
(chart periods, higher-timeframe trend), market (which market or stocks the source trades), \
data_needs (data beyond price bars the rules need), inexpressible (advice no rule can test).
- A rule that a backtest can test as stated belongs in conditions, not in a statement. A \
statement repeats no condition.
- A stated rule with no measure ("volume should surge", "a strong candle", "near the line") is \
not a condition: put it in ambiguities if a number could settle it (give the question to ask \
the user and the slot it belongs to in field, or "card"), otherwise in inexpressible. Never \
in both.
- Write text in the source's language. Empty lists when absent.
{source_note}
{part_note}
source_id: {source_id}
title: {title}

Source:
{source}"""


# Where a citation points, by the source's unit (citations.source_unit). The "time" wording is
# the evaluated prompt v3, unchanged; "page" and "para" are new (2026-11-15, not evaluated).
LOCATOR_RULES = {
    "time": "locator is the transcript time of the line where the words start (mm:ss as "
    "shown, or h:mm:ss), quote is the source's words copied exactly, one sentence or less.",
    "page": "locator is the page the words are on, as shown before the page (p. 12), quote "
    "is the source's words copied exactly, one sentence or less.",
    "para": "locator is the paragraph number shown before the paragraph (¶3), quote is the "
    "source's words copied exactly, one sentence or less.",
}
SOURCE_NOTES = {
    "time": "- The transcript may be automatic captions: no punctuation, sentences split across "
    "lines, mis-heard words.",
    "page": "- The source is a PDF's text: lines may be cut mid-sentence and tables may lose "
    "their columns; page headers and footers are not rules.",
    "para": "- The source is a text the investor wrote or kept: its paragraphs are numbered.",
}


def structured_prompt(
    source_id: str,
    title: str,
    source: str,
    part: tuple[int, int] | None = None,
    span: tuple[str, str, str] | None = None,
    unit: str = "time",
    schema: int = 2,
) -> str:
    """`part` (k, n) and `span` (from, to, whole length) mark a slice of a long source; `unit`
    is how the source is cited (time, page or para); `schema` 3 asks for the framework's slots
    (prompt v4) instead of v2's (prompt v3)."""
    note = ""
    if part is not None:
        where = f" covering {span[0]}-{span[1]} of a {span[2]} source" if span else ""
        note = (
            f"- This is part {part[0]} of {part[1]}{where}, a "
            f"{'time slice' if unit == 'time' else 'slice'}; write the rules said "
            "in this part only. The parts are merged afterwards. The speaker may revise a rule "
            "said in another part: write what this part says.\n"
        )
    template = FRAMEWORK_INSTRUCTIONS if schema == 3 else STRUCTURED_INSTRUCTIONS
    return template.format(
        source_id=source_id,
        title=title,
        source=source,
        part_note=note,
        locator_rule=LOCATOR_RULES[unit],
        source_note=SOURCE_NOTES[unit],
    )
