# ADR-005: Webhook proof of payment, inbox consumers, publisher confirms and trace context

**Status:** accepted (design only, not run). Added 27 Nov 2026 in the fix pass. These four items were missing from the Trip Buddy design; each is an (extra) row in PHASES.md.

## Context

The site asks for four things the first design left out:

1. **Proof of payment.** A paid order must come from a signed message from the provider, not from a browser redirect or from the response of our own call.
2. **Consumers that dedupe.** An event can arrive twice. A consumer must notify once.
3. **Publisher confirms.** An outbox row must not be marked published until the broker has taken the message.
4. **Trace context across a time gap.** A bid happens in one request; the close and the notification happen later, in another process. The trace must still join.

## Decision

**Proof of payment (`app/services/webhooks.py`).** For hosted checkout, the only path to `paid` is `apply_paid_webhook`. It runs in one transaction:

- verify `HMAC-SHA256(secret, raw body)` with `hmac.compare_digest`, before any database work. The body is the exact bytes received, never re-serialised JSON;
- lock the order row (`FOR UPDATE`), and require the event's order id, idempotency key, amount and currency to match the order;
- check `sent_at` is within 5 minutes of now (28 Nov; replay protection, `services/webhooks.py::_check_timestamp`), before any database work.
- insert the provider event id into `payment_webhook_events` (primary key). A replay raises `IntegrityError` and returns `duplicate`;
- move `pending` to `paid` with `WHERE status = 'pending'`, and write `order.paid` to the outbox in the same transaction.

The synchronous charge in `services/checkout.py` stays for server-to-provider charges. It is the stub's path, not hosted checkout. Creating the hosted session is out of scope (a paid third-party service).

**Inbox consumers (`app/services/notifications.py`).** `NotificationConsumer.handle` inserts the event id into `consumed_events` and runs the notification inside the same transaction. If the notification raises, the insert rolls back and the caller nacks, so the broker redelivers. A second delivery of a handled event is `duplicate`.

**Publisher confirms (`app/adapters/broker.py`, `app/services/relay.py`).** The relay publishes a batch, calls `wait_for_confirms()`, and only then marks each row published. A lost confirm leaves the rows pending; the next run sends them again with the same `message_id`. Consumers dedupe on it.

**Trace context (`app/observability/traceparent.py`, `tracing.py`).** The bid's span context is stored on the outbox row as a W3C `traceparent`. The relay copies it into the broker headers. `parse_traceparent` ignores malformed or all-zero values. `ListTracer` keeps the open-span stack per thread, so nested spans share a trace id.

## Alternatives

| Option | Why not |
|---|---|
| Mark paid on the browser redirect (`?checkout=success`) | Anyone can type that URL |
| Mark paid on our own synchronous charge only, with hosted checkout | Does not fit hosted checkout, where the provider's page takes the card |
| Publish to the broker after commit, without the outbox | Loses events on a crash (ADR-001) |
| Keep a span open from bid to close | A span open for hours is not a span; it is a leak |
| Put the trace context in the payload | Works, but the payload is business data. Headers keep the transport concern out of it |

## Consequences

- Good: each of the four claims has a test: `tests/test_webhooks.py`, `tests/test_notifications.py`, `tests/test_relay.py::test_missing_confirm_sends_again_and_consumers_see_the_same_id`, `tests/test_traceparent.py`.
- Cost: two code paths can mark an order paid (sync and webhook). The webhook path is the one for hosted checkout. A later phase should choose one for each provider.
- Cost: the inbox table grows with every event. Prune by age in the live phase.
- Limit: an `IntegrityError` raised by the notification itself reads as `duplicate`. The live consumer should keep the notification write as its own table, with its own constraint.
- Limit: no dead-letter queue and no retry backoff (the site defers them too). A message that always fails is nacked and redelivered forever.
- Limit: the trace context is stored on the outbox row only. The site also stores it on the auction, the close and the provider session. Those are open items in DESIGN.md section 12.

## Links

- `code/tests/test_webhooks.py`, `code/tests/test_notifications.py`, `code/tests/test_traceparent.py`.
- ADR-001 (outbox), ADR-003 (idempotency key).
