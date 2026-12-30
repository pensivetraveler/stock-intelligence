# ADR 0069 — Fill every candidate's 1m bars after the close

- **Status:** accepted (2026-12-31, user: "소급 포함 진행")
- **Date:** 2026-12-31
- **Related:** [ADR 0012](0012-alpaca-prototype-provider.md) (sources are not mixed), [ADR 0035](0035-alpaca-default-us-provider.md) (Alpaca SIP), [ADR 0051](0051-kiwoom-realtime-condition-watch.md) (condition record), [ADR 0052](0052-daily-candidate-screening.md) (candidates), [ADR 0059](0059-market-hours-collectors-on-mini-pc.md) (pulled records)

## Context

The market store keeps 1m bars only for the ranges a check or a chart asked for. For 776 of 902 candidate symbol-days between 2026-11-23 and 2026-12-30, the stored bars ended within 10 minutes of the first check (measured by the continuum session, request SIW-main-4). A study of what happened after a candidate appeared cannot use such sessions, and a missing minute could mean either no trades or nobody asked.

`CandidatePrefetch` reads the closed sessions' trades for the screening checks. It does not store bars.

## Decision

- **Command:** `python -m services.collector fill-candidates` takes the latest `--sessions N` closed sessions (default 5), one `--date`, or `--from-date`/`--to-date`.
- **Candidates:** the condition record of the session (`read_condition`), including symbols that left the list, and the symbols added by hand.
- **Range:** the calendar's pre-open to post-close (04:00-20:00 New York; to 17:00 on an early close). A session is read from 20 minutes after its post-close, when Alpaca has published it and its bars are final.
- **Bars:** `alpaca-sip` 1m only, through `run_backfill` and the same cache as every reader, into the existing market store. The command refuses any other source. No ticks, no realtime connection, no orders.
- **Ledger:** `SIW_DATA_DIR/candidate_bars.sqlite3`.
  - `candidate_bars`, one row per session and symbol: `status`, `reason`, `bar_count`, `no_trade_minutes`, `expected_minutes`, first and last bar, `attempts`, `filled_at_utc`.
  - `candidate_sessions`: how many candidates, which record they came from, whether that record reached the end of the session, and the stretches it did not cover.
- **Statuses:**
  - `filled`: every minute has a bar or was reported as having none.
  - `no_trades`: a listed symbol with no bar in the whole session.
  - `failed`: asked without a usable answer; asked again on the next run.
  - `not_attempted`: not asked yet, or cannot be asked (`unsupported_symbol`, `unknown_venue`).
- **Instrument ID:** the ID a stored check of that session used, then the app's symbol list, then a check of another session, then the exchange Kiwoom reported. The first two keep the bars under the ID the app already uses. A symbol outside the symbol list with no bars is `failed` (`no_bars_unlisted_symbol`), because the source may not know the ticker.
- **Schedule:** a LaunchAgent on the Mac, `com.siw.collector.fill-candidates`, daily at 10:30 local time and at login. The US aftermarket ends at 10:00 KST in winter and 09:00 KST in summer. Finished sessions are skipped, so a day the Mac was off is caught up within the last five sessions.

## Alternatives considered

- **Run it on the mini PC:** the market store and the hand-added symbols are on the Mac, and the store is not shared over the network (ADR 0045).
- **Fill inside the resident API:** a restart or a slow request there would affect the app, and the job would need the API to be running.
- **Read the coverage manifests instead of a ledger:** they say which minutes were asked for, not which candidates were never asked.

## Consequences

- One request per symbol-day, spaced 0.5 s, on the account's 200 requests a minute that the API also uses. 59 symbols took 95 s (2026-12-29).
- The candidate list is only as complete as the condition record. 2026-11-18 and 2026-11-19 have no record and 2026-11-17 is partial; `record_gaps` says so.
- Bars already stored for part of a session stay. The full session is stored next to them under the same source and revision.

## Revisit when

- Alpaca's plan or request limit changes.
- The market store or the hand-added symbols move off the Mac.
