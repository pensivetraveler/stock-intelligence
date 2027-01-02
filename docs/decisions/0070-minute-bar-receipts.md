# ADR 0070 — Record when each 1m bar arrived, and which version

- **Status:** implemented (2027-01-01, requests LA-BAR-0101-SIW-REG and LA-REG-0101-BUILD); deployed to the Mac resident API from a local release since 2027-01-01; not yet checked against real receipts
- **Date:** 2027-01-01
- **Related:** [ADR 0012](0012-alpaca-prototype-provider.md), [ADR 0059](0059-market-hours-collectors-on-mini-pc.md) (pull receipts: copies, not bars), [ADR 0069](0069-candidate-minute-bars-after-close.md) (fill-candidates)
- **How to read it:** [runbook](../runbooks/bar-receipts.md)

## Context

The market store keeps the bars but not when each one reached this machine. `available_at_utc` is an estimate (bar end plus the publication delay), and `checked_at_utc` is overwritten by a refetch. Liquidity Analysis needs to know which version of a bar was in hand at a given moment, without a later refetch or a copy time passing for a live arrival.

## Decision

- **Where:** `CachedMarketDataProvider.get_bars`, at the point where the store cannot answer and the source is asked. The regular API path, `backfill` and `fill-candidates` all pass through it.
- **What:** `alpaca-sip` 1m bars only. Daily, overnight, quote and streamed bars are not recorded.
- **Ledger:** `bar_receipts.sqlite3` beside the market store. It is a new file: the store, its schema, `candidate_bars.sqlite3` and `pull.json` are unchanged.
- **Times:** UTC ns and monotonic ns when the request starts, each whole body has arrived, the contract check has passed, and the store has committed.
- **Arrival is an upper bound:** a bar's arrival is when the last successful page of its request had fully arrived. Its own page may have come earlier; each page's time is in `responses`.
- **Versions:** a row per new version of a minute (first, changed OHLCV, provisional to final, withdrawn), with OHLCV and a fingerprint. A minute sent again unchanged is only named in `unchanged_runs`; charts ask for the same range again and again, and a row for each would fill the disk.
- **Mode:** `live`, `backfill`, `refetch` or `unknown`. `live` needs a first receipt within 120 s of the bar's estimated publication, with nothing that casts doubt on it, asked by the API (`origin` `api`). The fill jobs (`backfill`, `fill-candidates`) are never `live`, however soon they ask, and a prompt first receipt from any other origin is `unknown`. An earlier version always makes it `refetch`. The 120 s is this project's choice, and the raw times are there for a reader who wants another limit.
- **Append-only:** triggers refuse UPDATE and DELETE. Nothing is filled in for earlier bars.
- **Failure:** a recording error never changes or stops the collection. The bars stored without a receipt are later recognised by comparing the store's ranges with the ledger, and read `unknown`.

## Alternatives considered

- **Columns in the market store:** it would change a schema every reader shares, and its coverage rows are overwritten on a refetch.
- **Recording in `fill-candidates` and the API separately:** two implementations of one rule, and `backfill` or paper trading would be missed.
- **Keeping the response bodies:** the hash proves identity; the bodies would take far more space and raise a retention question.

## Consequences

- Each request to the source adds a few small transactions. In a test, 200 bars took about 135 KB including the empty schema, and ten repeated requests added 8 KB. Real growth is not measured.
- The times are this Mac's clock. Its error against true UTC is not recorded here.
- A bar seen through a path that is not recorded (stream, quote command) may have been known earlier than the ledger says.
- After a power loss the newest ledger rows may be missing. Their bars read `unknown` on the next request.

## Revisit when

- The ledger grows enough to matter for free disk space.
- Another source's 1m bars need the same record.
