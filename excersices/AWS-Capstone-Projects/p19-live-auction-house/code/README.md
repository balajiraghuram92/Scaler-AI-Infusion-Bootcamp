# Live Auction House (p19): backend core

A Python backend core for an auction site (FastAPI and SQLAlchemy 2.0). Two bids cannot both win. The winner pays once. Bids and their events cannot diverge after a crash.

**Scope of this pass: the Python backend core only. There is no React UI.** The course stack is mapped to small interfaces (adapters). Each one has an in-memory or fake version for tests and a stub for the real service.

**Status:** written, not run. Nothing in this folder has been executed yet. Run the steps below to verify it.

## What is built

| Area | Where | What it does |
|---|---|---|
| Bids | `app/services/bidding.py` | One conditional `UPDATE` (compare-and-set) decides the race. Bid row and outbox row commit together |
| Outbox | `app/services/outbox.py`, `app/services/relay.py` | Events are written in the same transaction. The relay publishes them to the broker and pub/sub, then marks them published |
| Close | `app/services/closing.py`, `app/adapters/scheduler.py` | Idempotent close, run by a scheduler interface and by a database sweep (`close_due_auctions`). Only one call publishes `auction.closed` |
| Worker | `app/worker.py` | Each tick: close sweep, scheduler, relay. Runs in a loop until Ctrl+C or SIGTERM |
| Checkout | `app/services/checkout.py` (flow), `app/services/orders.py` (reserve and mark paid), `app/adapters/payments.py` | One order per auction. Server-derived idempotency key. No open transaction during the provider call |
| Money | `app/core/money.py` | Integer minor units (paise) only |
| API | `app/api/` | Auctions, bids, checkout, health. Seller and bidder ids come from `X-User-Id` only |
| Tracing | `app/observability/tracing.py` | Tracer interface. No-op by default |

Design: `docs/DESIGN.md`. Decisions: `docs/adr/`. Phases: `docs/PHASES.md`.

## Setup (run from this `code/` folder)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest
```

`pytest.ini` puts this folder on the import path, so no install of the package is needed.

## Offline tests (no network, no Docker)

Every test uses a SQLite file in `tmp_path`, a fake payment provider (`tests/fakes.py`), and in-memory broker and pub/sub.

| File | What it proves |
|---|---|
| `tests/test_bidding_race.py` | Exactly one winner in 200 rounds of two concurrent bids (SQLite, weaker than PostgreSQL; see "Not built or not tested"). Double click is stale. Seller, after-end and unknown-auction rules. Minimum-bid boundary |
| `tests/test_outbox_atomic.py` | Bid and `bid.placed` commit together. A failed outbox insert rolls back the bid |
| `tests/test_relay.py` | Each event is published once. A second run publishes nothing. A broker outage leaves rows for the next run. Pub/sub subscribers get the update |
| `tests/test_closing.py` | Close is idempotent. Close before the end is refused. Concurrent closes publish once. Scheduler runs each job once, and a duplicate job is harmless |
| `tests/test_checkout.py` | Repeated checkout charges once. A lost response is retried with the same key. Provider outage keeps the order pending. Non-winner is refused. Two concurrent checkouts charge once |
| `tests/test_worker.py` | One worker tick closes an ended auction and publishes its events. A failed tick does not stop the loop. A set stop event runs no tick |
| `tests/test_money.py` | Minimum-bid arithmetic. Paise do not drift. Settings fail fast. Payment stub needs a key |
| `tests/test_api.py` | HTTP status codes and reason codes. Bidder comes from the header, not the body. Checkout is winner-only. Health is 200, and 503 when the database is down. Bid history is newest first. A 409 carries the minimum |
| `tests/test_bid_deadline.py` | A bid that waits for the lock past the end is rejected. The clock is not read while the lock is held. Boundary: 1 ms before accepted; at and after the end rejected |
| `tests/test_webhooks.py` | Signed webhook marks paid once. Replay is a duplicate. A second event is a no-op. Bad, missing or tampered signatures change nothing. Mismatched order fields are refused. Malformed or unexpected events are refused |
| `tests/test_notifications.py` | Redelivery is a duplicate. A failed notification rolls back so the redelivery is handled once. A resend after a lost confirm is notified once. Malformed messages are refused |
| `tests/test_traceparent.py` | W3C format and parse. Nested spans share a trace id. The bid's traceparent reaches the broker header. No tracing, no header |

Fixtures: `tests/fixtures/auctions.json` (fictional sellers and bidders only).

## Fix pass (27 Nov 2026, static: read and edited, nothing run)

One line per change. Scope table: `docs/DESIGN.md` "Scope from the site page". Decisions: ADR-004, ADR-005, ADR-006.

- Bug 1, fixed: `app/services/closing.py` writes `winning_amount_minor` as NULL when there is no highest bidder. A no-bid auction closes with no winner and no amount. Test: `tests/test_closing.py::test_auction_without_bids_closes_with_no_winner`.
- Bug 2, fixed: `app/services/bidding.py` takes `SELECT ... FOR UPDATE`, then calls `clock()`, inside the transaction. `place_bid` takes `clock=` instead of `now=`. `app/api/routes.py` passes `container.clock`. Test: `tests/test_bid_deadline.py`.
- Bid rejection is raised after the `bid.place` span closes, so it is an outcome, not a span error.
- 409 bodies carry `minimum_minor` for `below_minimum` (`app/services/errors.py`, `bidding.py`, `routes.py`).
- `GET /api/auctions/{id}/bids`: history, newest first (`bidding.py::list_bids`, `schemas.py::BidHistoryOut`). Test: `tests/test_api.py`.
- `GET /api/health` runs `SELECT 1`; 503 when it fails. Test: `tests/test_api.py::test_health_is_503_when_the_database_is_down`.
- Publisher confirms: `Broker.wait_for_confirms()` (`app/adapters/broker.py`); the relay publishes a batch, confirms, then marks (`app/services/relay.py`). Test: `tests/test_relay.py::test_missing_confirm_sends_again_and_consumers_see_the_same_id`.
- Trace context: `app/observability/traceparent.py` (new); `Tracer.current_traceparent()` in `tracing.py`; `outbox_events.traceparent` column; the relay sends it as the `traceparent` header. Test: `tests/test_traceparent.py`.
- Proof of payment: `app/services/webhooks.py` (new), `payment_webhook_events` table. Test: `tests/test_webhooks.py`.
- Notification consumer with an inbox: `app/services/notifications.py` (new), `consumed_events` table. Test: `tests/test_notifications.py`.
- Import order: `tests/conftest.py`, `tests/test_money.py`, `tests/test_api.py` and `tests/test_bidding_race.py` no longer import later-phase modules at the top. `tests/helpers.py` gets `fixed_clock`.
- Added the three equal-bid test (`tests/test_bidding_race.py`) and the boundary test (`tests/test_bid_deadline.py`).

**Verify on first install** (run from this `code/` folder, in this order):

1. `pip install -r requirements.txt`, then `pytest tests/test_money.py tests/test_api.py::test_health_is_ok` (Phase 0 and 1 checks).
2. `pytest tests/test_closing.py::test_auction_without_bids_closes_with_no_winner` (bug 1: expect pass; it failed before this pass).
3. `pytest tests/test_bid_deadline.py` (bug 2: the waiting-bid test must pass; if it hangs, check the SQLite busy timeout in `app/db/session.py`).
4. `pytest tests/test_bidding_race.py` (200 rounds, plus the three-bid test).
5. `pytest` (everything). Then `pytest -q --co` to confirm the collection count changed.
6. Read `docs/DESIGN.md` scope table once and check that every "Added" row points at a file that exists (`ls app/services app/observability tests`).

**Remaining open items (not built here)**

- The Phase 1 API test needs the container, and `app/api/routes.py` and `app/container.py` import later phases. A Phase 1 learner needs a thin container first.
- `app/services/bidding.py` imports the Phase 3 outbox helper and the Phase 7 tracer at the top (see `docs/PHASES.md` build-order note).
- Trace context is on the outbox row only (DESIGN section 12, item 12).
- The `PubSub` envelope carries the full payload, not a doorbell (DESIGN section 12, item 13).
- No dead-letter queue, no retry limit (item 14). No role-based payment view (item 15). No timestamped webhook signatures (item 16).
- Hosted checkout session creation and the provider's webhook endpoint are not wired to HTTP. `apply_paid_webhook` is tested as a function.
- `RabbitMQBroker` publishing, durable exchange and persistent messages are stubs (live phase).
- `FOR UPDATE SKIP LOCKED` for the close claim is live-only. Offline the close uses a conditional update.
- Nothing has been run. The first run may show errors in the new code.

## Environment variable names

Copy `.env.example` to `.env` for a local run. Never commit `.env`. The tests do not read it.

| Name | Required | Used by |
|---|---|---|
| `DATABASE_URL` | yes | SQLAlchemy URL. Missing value raises `ValueError` at start-up |
| `CURRENCY` | no (default `INR`) | Order currency |
| `MIN_BID_INCREMENT_MINOR` | no (default `100`) | Default increment for new auctions |
| `PAYMENT_API_KEY` | yes for `build_app` | The payment stub refuses to start without it. Use the provider's test key |
| `RABBITMQ_URL` | Phase 5 | RabbitMQ stub |
| `REDIS_URL` | Phase 5 | Redis pub/sub stub |

## Run the API locally (optional)

```bash
uvicorn app.api.main:build_app --factory --reload
```

Set `DATABASE_URL` and `PAYMENT_API_KEY` in your shell first. Checkout returns 502 until the real provider adapter exists (Phase 5).

## Run the worker locally (optional)

```bash
python -m app.worker --interval 1
```

It runs the close sweep, the scheduler and the outbox relay once per tick. Stop it with Ctrl+C or SIGTERM. It needs the same variables as the API, including `PAYMENT_API_KEY`, because it builds the same container. It never charges. Its broker and pub/sub are in-memory until Phase 5, so run it to exercise the loop, not to deliver events.

## What is not built or not tested

- **No React UI.** Not built, not tested.
- **Live PostgreSQL race.** The offline race uses SQLite. Phase 8 runs 50 threads on PostgreSQL.
- **SQLite race test is weaker than PostgreSQL.** SQLite's `BEGIN IMMEDIATE` means the two writers never overlap, so the row-lock path that PostgreSQL uses is not tested offline. The offline race proves the WHERE clause and rowcount logic. It does not prove PostgreSQL behaviour. The live check is in Phase 8 (`docs/PHASES.md` P8; `docs/DESIGN.md` section 10). It has not been run.
- **Real adapters.** `RabbitMQBroker`, `RedisPubSub` and `StripeStylePayments` are stubs. They fail fast on a missing setting and raise `NotImplementedError` on use. The container uses in-memory adapters until Phase 5.
- **Socket.IO and Jaeger.** Not wired. Live updates go through the pub/sub interface. Spans go through a no-op tracer.
- **Worker process.** The loop is tested for one tick, a failed tick and a stop event. It is not run as a process. Its broker and pub/sub are in-memory until Phase 5, so a separate worker process relays events that no consumer sees.
- **Real auth.** `X-User-Id` is a stand-in. Anyone who can set the header can act as any user.
- **Crash after publish.** The relay is at-least-once. A crash between publish and mark publishes again. This is documented in `docs/adr/ADR-001` and not automated offline.

## Review pass (26 Nov 2026, static: read and edited, nothing run)

- Worker added: `app/worker.py` runs the close sweep, the scheduler and the relay on each tick. `tests/test_worker.py` covers one tick, a failed tick and a stop event.
- Close sweep added: `close_due_auctions` in `app/services/closing.py`. Closes were scheduled in memory only, so a separate worker process would never see them.
- Split `app/services/checkout.py` (flow) from `app/services/orders.py` (reserve and mark paid). Behaviour is unchanged, and both files are under 150 lines.
- CAS WHERE clause checked against DESIGN section 8: id, version, status, end time, seller and minimum are all present. No change needed.
- SQLite race limit stated in DESIGN section 10, DESIGN section 12 item 10, and the "Not built or not tested" list above. The live check is in Phase 8.
- Checked by reading: imports, names across modules, test call signatures and fixtures. No mismatch found.

**Open issues**

- The worker needs `PAYMENT_API_KEY` because it shares the API container (DESIGN section 12, item 8).
- Broker, pub/sub and payment provider are in-memory or stubs until Phase 5 (DESIGN section 12, item 8).
- The in-memory scheduler forgets its jobs on restart. The sweep covers closes (DESIGN section 12, item 9).
- The live PostgreSQL race has not been run (Phase 8, DESIGN section 12, item 10).
- ADR-002's file name is confirmed in the fix pass (DESIGN section 12, item 11).
