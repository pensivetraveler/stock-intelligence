# ADR 0067 — A read-only 오늘의 후보 command for other local tools (Codex)

- **Status:** accepted (2026-12-09)
- **Date:** 2026-12-09
- **Related:** [ADR 0050](0050-quote-command-for-local-tools.md) (siw-quote), [ADR 0051](0051-kiwoom-realtime-condition-watch.md) (condition record), [ADR 0055](0055-intraday-momentum-candidates.md) (candidates), [ADR 0057](0057-selection-flow-seven-stages.md) (stages)

## Context

The user wants Codex to read 오늘의 후보 by date (2026-12-09: "오늘의 후보를 codex가 날짜별로 가져올 수 있도록 … cli handoff를 만들어줄래"). The same lists are on the 날짜별 후보 screen. They come from `GET /v1/screening/sessions` (days with a record and their counts) and `GET /v1/screening/candidates?session_date=` (one day's candidates, cut at that session's post-close).

A candidates document is put together in the API: condition record (Mac file or mini PC copy), added symbols, stored checks, stage 2 verdicts and stage 4 facts. Doing the same again outside the API would be a second copy of that logic.

## Decision

- **Command:** `scripts/siw-candidates` runs `python3 -m services.screening.candidates_cli` and prints one JSON document (`schema: siw_candidates/0.1`).
  - `days [--limit N]`: days with a record, newest first, with `candidate_count`·`stage2_pass_count`·`gap_count` (null when the API could not read that day, never 0).
  - `day [--date YYYY-MM-DD] [--as-of ISO]`: one session's candidates, compact. Each row keeps symbol, sources, first-seen time and how, list state, instrument id, the stage 2 outcome, the stage 4 state and each check's status. Check results are left out.
  - `day … --full`: the API's whole candidates document (`kind: day_full`, `document`), check results included.
- **Source:** the resident SIW API (`SIW_API_URL`, default `http://127.0.0.1:8765`), GET only. The command stores nothing, runs no check, adds no symbol and has no order or account path. Standard library only, so it runs without the project environment.
- **Time:** the API cuts a past day at its post-close and today at now (`min(now, post_close)`); `--as-of` cuts earlier (needs a zone). Today's list grows while the session runs; a reader that wants a fixed list uses a past date or `--as-of`.
- **Exit codes:** 0 answered; 2 usage, including a date with no US session (the API's 4xx); 5 the API could not be read. The reason goes to stderr.
- **Handoff:** how Codex uses it is in [`docs/runbooks/codex-candidates.md`](../runbooks/codex-candidates.md).

## Alternatives considered

- **Reading the SQLite files directly:** the candidate list is built from several stores plus rules in the API. A second reader would drift from what the screen shows.
- **Building the document in-process (like siw-quote):** needs the project environment and the same data paths; the resident API already runs under launchd and is what the screen reads.
- **Codex calling the HTTP API itself:** works, but a command fixes the shape (`siw_candidates/0.1`), the exit codes and the compact form, so the API can change without breaking Codex.

## Consequences

- The command needs the resident API. If it is down, the command exits 5 and says so.
- The compact rows leave out news articles, dilution securities and off-exchange numbers. Use `--full` for those.
- Candidates are stocks found by a screen, not orders or advice. A reader must not treat them as buy signals by themselves.

## Revisit when

- Codex needs check results in a fixed shape (today only `--full` gives them, in the API's own shape).
- The API is moved off this machine or needs authentication.
