# ADR-002: Optimistic compare-and-set now, SELECT FOR UPDATE for production

**Status:** accepted (design only, not run). Amended 27 Nov 2026: the bid path now takes `SELECT ... FOR UPDATE` before the compare-and-set, and reads the clock after the lock. See ADR-004. The compare-and-set predicate is unchanged.

## Context

Two bids can arrive at the same moment for one auction. Both read the same current price and version. Without a guard, both are accepted, and the auction records two "winning" prices. The system must accept exactly one of them.

The learner's offline tests run on SQLite. The production target is PostgreSQL 18 with READ COMMITTED isolation (the default).

## Decision

Use one conditional update as the guard. The predicate carries every rule the bid depends on:

```sql
UPDATE auctions
   SET current_price_minor = :amount, highest_bidder_id = :bidder, version = version + 1
 WHERE id = :auction_id
   AND version = :expected_version      -- the view the bidder saw
   AND status = 'open'
   AND ends_at > :now
   AND seller_id <> :bidder
   AND :amount >= (CASE WHEN highest_bidder_id IS NULL
                        THEN current_price_minor
                        ELSE current_price_minor + min_increment_minor END)
```

- Rowcount 1: the bid won. Insert the bid row and the outbox row, then commit.
- Rowcount 0: the bid lost. Roll back. Read the auction once more to name the reason (`stale_version`, `below_minimum`, `auction_closed`, `auction_ended`, `own_auction`, `not_found`).

On PostgreSQL under READ COMMITTED, a concurrent `UPDATE` waits for the row lock. After the other transaction commits, PostgreSQL re-checks the predicate on the new row version. A stale `version` then matches no row. On SQLite, every transaction starts with `BEGIN IMMEDIATE` (see `app/db/session.py`), so writers are serialized by the file lock. The same predicate then runs against the committed row. Without `BEGIN IMMEDIATE`, a read followed by a write can deadlock between two threads and fail with "database is locked" instead of a clean rowcount of 0.

The database also has a unique `(auction_id, version)` on `bids`. If a future bug inserted a second bid at the same version, the database would reject it.

## Alternatives

| Option | Why not chosen now | When to switch |
|---|---|---|
| `SELECT ... FOR UPDATE`, then check, then update | Correct on PostgreSQL. Holds a row lock for the whole transaction, including any app work in between. The lock queue grows with bidders on a hot auction | **Production option.** Use it when conflicts are frequent and you want the app to wait rather than retry. Keep the transaction short |
| Redis lock (`SET NX`) | Adds a second system to keep in sync. Lock expiry can let two holders run. The database would still need a guard | Not recommended for money |
| `SERIALIZABLE` isolation | Correct, but the database aborts one transaction with a serialization error. The app must retry, and the retry logic is more code than the CAS | When many rules depend on each other, not one row |
| Read, check in Python, then update without a predicate | This is the bug the test catches. Two readers pass the Python check | Never |

## Consequences

- Good: no lock is held while the app does other work. The loser fails in one round trip.
- Good: the rules live in one statement, so the test that races two bids also tests the rules.
- Cost: the loser must be told to refresh. The API returns 409 `stale_version` and the client re-reads. There is no automatic retry. A bid is user intent, so the server does not place a bid the user did not see.
- Cost: the minimum-bid formula appears twice, once in SQL and once in Python (`core/money.py`) for the reason classification. A test checks that they agree.
- Risk: on SQLite, the test uses a file in `tmp_path`. SQLite serializes writers, so the test is easier to pass than the same race on PostgreSQL. Phase 8 runs 50 threads against PostgreSQL.
- Upgrade path: if a hot auction produces many 409s, switch that path to `SELECT ... FOR UPDATE` and keep the same predicate as a re-check.

## Links

- `DESIGN.md` section 4 and section 9 (race and double-click rows).
- Test: `tests/test_bidding_race.py`.
