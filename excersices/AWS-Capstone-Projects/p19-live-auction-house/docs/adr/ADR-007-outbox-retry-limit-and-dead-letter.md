# ADR-007: Outbox retry limit and dead-letter table

**Status:** accepted (27 Nov 2026, open-items pass). Code: `app/services/relay.py`, `app/db/models.py` (`OutboxEvent.attempts`, `last_error`, `dead_lettered_at`; `DeadLetter`). Test: `tests/test_relay.py`.

## Context

The relay (ADR-001) retries every unpublished row on each run. Rows go out in id order and the first failed publish raises, so a row that always fails (a message the broker rejects, or a payload that cannot be sent) blocks every later row behind it. Without a limit it is retried forever, and the operator sees a stuck queue with no cause. The site's Part 6 defers both a dead-letter queue and retry backoff. Section 12, item 14 of `DESIGN.md` asked for a decision before the live phase.

## Decision

- Each failed publish adds one attempt to the row that failed, and stores the exception type and message in `last_error` (500 characters).
- When `attempts` reaches `max_attempts` (default 5, set on `OutboxRelay`), the row gets `dead_lettered_at` and a copy goes to `outbox_dead_letters`.
- The relay skips dead-lettered rows. They stay unpublished on purpose, so `unpublished_count` still shows them to an operator.
- The failure still raises to the caller, so the worker tick logs it as before.
- No backoff timer. A retry happens on the next worker tick, which already runs about once a second.

## Options considered

| Option | Why not (or why yes) |
|---|---|
| Retry forever (the old behaviour) | Hides a poison row. The operator sees a growing backlog and no cause |
| Dead-letter on the first failure | A single broker blip parks a good event. Too eager |
| **Per-row attempt count with a limit (chosen)** | A poison row is parked; a blip is retried |
| A separate broker dead-letter exchange | Right for live RabbitMQ (live phase). Offline there is no broker to configure |
| Exponential backoff with `next_attempt_at` | More code for the same outcome at one-second ticks. Deferred |

## Consequences

- Good: a message that always fails is visible in one table, with its attempt count and last error. The other rows keep flowing (tested).
- Cost: a broker outage counts against every row in the batch, so after five failed ticks a whole outage can park the batch. This is a known trade-off. The live fix is to count only the failures that come from a row (a 4xx from the broker), not from a connection error. Not built here.
- Cost: nothing re-drives a dead-lettered row yet. An operator would reset `dead_lettered_at` and `attempts` by hand. A re-drive command is not built.
- The DLQ is in the same database, so it is covered by the same transaction as the outbox row.
