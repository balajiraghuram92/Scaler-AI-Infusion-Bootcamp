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

## Amendment (28 Nov 2026, owner decision: reference default; learner may change)

- Backoff is now built. A failed row gets `next_attempt_at` = now + `min(2^(attempts-1), 60)` seconds (`app/services/backoff.py`: 1, 2, 4, 8, 16, 32, 60 ...). The relay loads only rows with `next_attempt_at` empty or due. Rows behind a waiting row still publish (`tests/test_backoff.py`).
- The column `outbox_events.next_attempt_at` is new. A database created before this pass needs `ALTER TABLE outbox_events ADD COLUMN next_attempt_at TIMESTAMP;` (no migration tool in this project).
- The 'no backoff timer' choice above is superseded. The table of options is kept as written on 27 Nov.

## Consequences

- Good: a message that always fails is visible in one table, with its attempt count and last error. The other rows keep flowing (tested).
- Cost: a broker outage counts against every row in the batch, so after five failed ticks a whole outage can park the batch. This is a known trade-off. The live fix is to count only the failures that come from a row (a 4xx from the broker), not from a connection error. Not built here.
- Cost: nothing re-drives a dead-lettered row yet. An operator would reset `dead_lettered_at` and `attempts` by hand. A re-drive command is not built.
- The DLQ is in the same database, so it is covered by the same transaction as the outbox row.

## Amendment (29 Nov 2026, DESIGN section 12 item 18)

- A broker outage is no longer charged to rows. `BrokerOutage` (a `ConnectionError`) opens a broker-wide circuit in `app/services/relay_circuit.py`, with waits of 1, 2, 4 ... 60 s. The batch stops, and no row's `attempts` moves. The first successful publish closes the circuit.
- Only `MessageRejected` (the broker refuses one message) counts against that row. The relay goes on with the rest of the batch.
- Re-drive is built: `redrive_dead_letters` in `app/services/redrive.py` resets a parked row (attempts 0, `next_attempt_at` cleared) and removes its `outbox_dead_letters` row. It is a function only, with no CLI or HTTP route.
- The consequences above about outages and re-drive are superseded by this amendment. Tests: `tests/test_relay_circuit.py`, `tests/test_redrive.py`.

