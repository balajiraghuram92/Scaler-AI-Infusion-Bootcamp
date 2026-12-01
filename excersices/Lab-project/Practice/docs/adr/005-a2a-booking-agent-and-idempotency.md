# ADR-005: Separate A2A Booking Agent + DB-Enforced Idempotency (`payload_hash`)

**Status:** Accepted

## Context
Double-clicks on Approve, A2A HTTP retries after timeouts, or multiple `booking-agent` replicas can create duplicate bookings, while prompt injections could try to tamper with approved prices.

## Decision
Run `api/booking_agent/main.py` as an isolated A2A FastAPI service (`/.well-known/agent.json`, `/tasks/send`) protected by `X-Agent-Secret` (to be upgraded to Managed Identity in Phase 6c). Bind every approval card to a canonical SHA-256 `payload_hash` verified via `hmac.compare_digest`, independently re-verify `Stay`/`Cost` totals in Postgres, and enforce idempotency atomically in `save_booking_idempotent` (`store.py`) via `UNIQUE(user_id, payload_hash)` (`ux_bookings_user_payload`) + `INSERT ... ON CONFLICT DO NOTHING`.

## Consequences
- Concurrent retries and double-clicks collapse to a single DB row with `idempotent_replay=True` instead of race conditions from select-then-insert.
- Both services currently share the `trip_buddy` PostgreSQL database (acceptable at this scale; logically isolated by table/role ownership later).

## Alternatives Considered
- **Select-then-insert in application code:** Rejected due to check-then-act race conditions under concurrent retries.
