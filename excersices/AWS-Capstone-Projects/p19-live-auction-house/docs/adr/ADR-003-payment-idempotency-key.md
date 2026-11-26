# ADR-003: Server-derived idempotency key for the winner's charge

**Status:** accepted (design only, not run)

## Context

The winner must be charged exactly once. Three things can repeat a charge:

- The winner double-clicks "pay".
- The client retries after a timeout, though the first request reached the provider.
- The app crashes after the provider charged but before the order is marked paid.

A provider with idempotency keys (Stripe style) returns the original result when the same key is sent again. The key must therefore be stable across all those retries, and it must not depend on the client.

## Decision

1. The key is built on the server: `checkout-auction-{auction_id}`. The client never sends it. One auction has one order, so one key covers the whole payment.
2. The `orders` row is created first, with status `pending`, in its own short transaction. A unique constraint on `auction_id` stops a second order. A unique constraint on `idempotency_key` is a second guard.
3. The provider call happens **after** that transaction commits, with no database transaction open. This keeps the database connection free during the network call.
4. After the provider returns, a second short transaction marks the order `paid` with `WHERE status = 'pending'`, and writes `order.paid` to the outbox in the same transaction (ADR-001).
5. Retries reuse the stored order and its key, so the provider returns the same charge id.

## Alternatives

| Option | Why not |
|---|---|
| Random key per request | A retry is a new charge. Double charge |
| Key from the client | A client can change the key and pay twice |
| Hold a transaction open during the provider call | Locks rows and connections while waiting on the network. A timeout in the provider leaves the transaction in doubt |
| Trust the provider's response alone, without a local `pending` row | After a crash, the app would not know a charge was attempted |

## Consequences

- Good: a double click, a retry or a crash after charge all give one provider charge. The test `test_checkout.py` covers the lost-response case with a fake provider that counts charges per key.
- Good: a provider outage leaves the order `pending`. A later retry continues. Nothing is lost.
- Cost: a `pending` order can exist with no charge (the provider never saw it). The retry resolves it. A reconciliation job should flag orders pending too long (Phase 8 note).
- Cost: the provider's key window is limited (commonly 24 hours). A retry after that window can create a second charge. Record the window in the provider's docs and keep retries within it.
- Money maths stays in Python. The amount is copied from `auctions.winning_amount_minor`, an integer in minor units. No LLM is involved.

## Links

- `DESIGN.md` section 8 (security) and section 9 (checkout failure rows).
- Tests: `tests/test_checkout.py`.
