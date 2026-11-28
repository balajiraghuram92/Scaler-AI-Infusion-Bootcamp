# ADR-001: Transactional outbox for bid and close events

**Status:** accepted (design only, not run). Amended 27 Nov 2026: the relay now confirms a batch before it marks rows (see ADR-005).

## Context

Every accepted bid must produce an event (`bid.placed`) that other parts use for live updates and notifications. Two things can go wrong if the app publishes directly:

- If the app commits the bid, then publishes, a crash in between loses the event. Other parts never learn the bid happened.
- If the app publishes, then commits, a rollback leaves an event for a bid that does not exist.

Closing an auction (`auction.closed`) and paying an order (`order.paid`) have the same problem.

## Decision

Write the event as a row in `outbox_events` in the same database transaction as the state change. A relay reads unpublished rows in id order, publishes each to the broker and to the pub/sub channel, then marks the row published.

- Bid path: `place_bid` runs the CAS update, the `bids` insert and the outbox insert in one `with session.begin()` block. A failure in any step rolls back all of them.
- Relay: `OutboxRelay.run_once` publishes, then marks the row. Marking uses `UPDATE ... WHERE published_at IS NULL`.
- Delivery is **at-least-once**. A crash after publish and before marking causes a second publish of the same `event_id`. Consumers must dedupe by `event_id`.

## Alternatives

| Option | Why not |
|---|---|
| Publish after commit | A crash after commit loses the event |
| Publish inside the transaction | The broker call is outside the database transaction, so commit and publish can still diverge |
| Change data capture (Debezium) | Correct, but adds a Kafka Connect style service. Too much for this scope. Revisit when the outbox table grows |
| Exactly-once broker semantics | Needs broker transactions and idempotent producers. Costlier, and the consumer still needs dedupe |

## Consequences

- Good: a bid and its event are atomic. Tests can prove it by injecting a failure into the outbox insert.
- Good: a broker outage does not block bidding. Events queue in the table.
- Cost: the relay adds lag (target p95 under 5 s, N4). It needs its own loop or scheduler.
- Cost: consumers must keep a dedupe table keyed by `event_id`.
- Risk: with more than one relay replica, two relays can read the same rows. The fix is `SELECT ... FOR UPDATE SKIP LOCKED` on PostgreSQL (open question 5 in DESIGN).
- Test limit: the offline test cannot kill the process between publish and mark. That case is covered by reasoning and by the at-least-once rule, not by an automated test.

## Links

- `DESIGN.md` section 4 (decisions) and section 9 (failure modes).
- Tests: `tests/test_outbox_atomic.py`, `tests/test_relay.py`.
