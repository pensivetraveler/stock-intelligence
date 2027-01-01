# ADR 0071 — Premarket movers from Alpaca SIP, next to Kiwoom's condition

- **Status:** accepted (2027-01-02, user: "Alpaca 장전 후보 + 키움 문의")
- **Date:** 2027-01-02
- **Related:** [ADR 0012](0012-alpaca-prototype-provider.md) (sources are not mixed), [ADR 0035](0035-alpaca-default-us-provider.md) (Alpaca SIP), [ADR 0051](0051-kiwoom-realtime-condition-watch.md) (condition record), [ADR 0055](0055-intraday-momentum-candidates.md) (the condition, and why it is empty in the premarket)

## Context

Since 2026-12-07 SIW_당일급등주 has listed almost nothing before the regular open: one symbol on 12-07, one on 12-08, none from 12-09 to 12-30. Kiwoom's daily row keeps today's open, high and low at the previous close until 09:30 New York, so its +30% conditions stay at 0% (ADR 0055). Nobody knows when that ends. The user chose to find premarket movers from Alpaca as well, and to ask Kiwoom ([inquiry text](../runbooks/kiwoom-premarket-inquiry.md)).

ADR 0055 warned that Alpaca bars do not reproduce Kiwoom's premarket list. That was judged with the wrong volume threshold (1,000,000; it is 100,000), so it was measured again here.

## Decision

- **Scan:** `services/screening/premarket_scan.py` reads the 1m SIP bars of every listed stock from 04:00 New York and applies the condition as the user wrote it: volume ≥ 100,000, (R or S), (T or U). High, low, open and volume count from 04:00. Only bars that ended by the cutoff are judged.
- **Separate list:** results are in `SIW_DATA_DIR/screeners/alpaca_premarket_scan.sqlite3` and `GET /v1/screening/premarket`. They are never merged into the condition record or `GET /v1/screening/candidates`, so no news, dilution or flow check starts by itself on them. A symbol the user wants checked is added by hand, as today.
- **When:** the resident API runs a pass every minute from 04:01 to the regular open, only where `SIW_MARKET_DATA_PROVIDER=alpaca`. `SIW_PREMARKET_SCAN=0` stops it. `POST /v1/screening/premarket/scan` runs one pass on request, also for a past session.
- **Two times:** `first_pass_utc` is rebuilt from bars. `first_found_at_utc` is when SIW stored the hit. A backtest or a replay must use the second; for a scan made later it is after the session and `found_after_the_fact` is true.
- **Failure:** if any batch fails, the pass is stored as failed and changes no hit. A partial list is never shown as the whole market.
- **Stocks only (A):** Alpaca's asset list has no security type. Nasdaq, NYSE and NYSE American symbols are kept unless the name says ETF, ETN, warrant, right, unit, preferred or fund.
- **Market cap (B):** Toss's share count times the price at the first pass. A hit over $1B is marked (`within_limit: false`), not dropped. An unknown count is `null` with a reason. Past sessions have no count of that day, so theirs is always unknown.
- **Previous close:** the previous session's official close with splits up to the session applied. A first price at least 4 times (or at most a quarter of) the previous close is marked `possible_split`, since the source may not have applied a split yet.

## Measured (2027-01-02, past sessions, read-only)

Kiwoom's premarket list (09:00–14:30Z, entered or listed) against the scan, on the five sessions before the outage:

| Session | Kiwoom | Scan | Both | Kiwoom only |
| ------- | ------ | ---- | ---- | ----------- |
| 11-30   | 31     | 27   | 26   | 5           |
| 12-01   | 22     | 21   | 19   | 3           |
| 12-02   | 33     | 36   | 32   | 1           |
| 12-03   | 28     | 31   | 25   | 3           |
| 12-04   | 27     | 28   | 23   | 4           |
| Sum     | 141    | 143  | 125  | 16          |

- **Missed:** 11 of the 16 are no longer in Alpaca's asset list (renamed, delisted or moved). A scan made on the day uses that day's list. Of the 130 still listed, 125 were found.
- **Extra:** 18. At least SMMT, GTLB and PCVX look like companies over $1B, which a past scan cannot tell.
- **Time:** the median difference is 5 seconds, and 99 of 125 are within two minutes. Most of the others pass earlier here, by up to 135 minutes: SIP counts more volume than Kiwoom (ADR 0055).
- **During the outage:** 40 hits on 12-07, 35 on 12-08, 19 on 12-30 and 19 on 12-31, where Kiwoom had 1, 1, 0 and 0.
- **Cost:** a whole premarket takes about 15 s and 3 s of CPU, with about 40 requests. A later pass reads the last ten minutes only, about 12 requests of the account's 200 a minute.

## Alternatives considered

- **Snapshots of every symbol each minute:** smaller, but a past minute cannot be rebuilt or checked, and a missed pass loses a spike.
- **The SIP bar stream:** the account has one stream connection, which `watch-halts` holds on the mini PC.
- **Adding the hits to the day's candidates:** the list would change its source in the middle, and the automatic news and dilution checks would run on all of them.

## Not verified

- A live pass. The market was closed when this was written: how soon a closed premarket bar appears, and the load next to the other readers of the same account.
- Whether Alpaca applies a split before 04:00 on its effective day.
- How many funds and other non-stocks the name rule lets through or wrongly drops.

## Revisit when

- Kiwoom lists premarket movers again, or answers the inquiry.
- The user wants the automatic checks to run on these symbols.
- Alpaca's request limit changes.
