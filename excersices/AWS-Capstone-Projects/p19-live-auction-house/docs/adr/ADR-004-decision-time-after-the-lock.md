# ADR-004: Take the row lock first, then read the clock

**Status:** accepted (design only, not run). Added 27 Nov 2026 in the fix pass.

## Context

The first version of `place_bid` read the clock in the route, before the call, and passed it in. The conditional `UPDATE` then checked `ends_at > now` with that early value. A bid that arrived at 5:59:59.9 and waited one second for the row lock was judged at 5:59:59.9, so it was accepted at 6:00:00.9. The same reading was stored as `created_at`. A test could not catch this, because every test used a fixed clock.

Also, the `UPDATE` was the only thing that touched the auction row. The compare-and-set (ADR-002) still decides the winner, but the rule "read the state after you hold the lock" was not written down anywhere in code.

## Decision

Inside one transaction, in this order:

1. `SELECT ... FOR UPDATE` on the auction row. On SQLite, `BEGIN IMMEDIATE` plays this role (`app/db/session.py`).
2. `clock()` is called. The clock is a callable (`place_bid(..., clock=...)`), not a timestamp, so the read happens where the code says it does.
3. The conditional `UPDATE` (compare-and-set) with that decision time, then the bid row and the outbox row, using the same decision time as `created_at`.

The rejection reason is classified after the rollback, on a fresh read, with the same decision time (`_explain_rejection`).

## Alternatives

| Option | Why not |
|---|---|
| Keep the clock in the route | A waiting bid is judged on arrival time. This is the bug |
| Read the clock inside the `UPDATE` with `now()` in SQL | Ties correctness to the database clock and to the timezone of the server. Tests cannot move it |
| Serializable isolation | One of two transactions aborts with a serialization error and the API must retry. The explicit lock queues requests with no retry |

## Consequences

- Good: a bid that waited past the end is rejected with `auction_ended`. Test: `tests/test_bid_deadline.py`. The test holds the lock, moves the fake clock, then releases it, and asserts that the clock was not read while the bid was blocked.
- Good: the stored `created_at` and the closing check cannot disagree, because they are one value.
- Cost: every bid takes the row lock before it reads anything, so bids on one auction are serialized. That is the intended behaviour; bids on different auctions do not block each other.
- Test limit: SQLite serializes writers at `BEGIN`, so the waiting-bid test shows the ordering of the clock read and the lock, not PostgreSQL's row-lock wait. The live PostgreSQL run is still Phase 8.

## Links

- `code/app/services/bidding.py` (lines 1-6 describe the order; `place_bid` holds the steps).
- `code/tests/test_bid_deadline.py`, `code/tests/test_bidding_race.py::test_three_equal_bids_at_once_give_exactly_one_winner`.
- ADR-002 (compare-and-set) for the predicate itself.
