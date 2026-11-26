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
| `tests/test_api.py` | HTTP status codes and reason codes. Bidder comes from the header, not the body. Checkout is winner-only |

Fixtures: `tests/fixtures/auctions.json` (fictional sellers and bidders only).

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
- ADR-002's file name was not confirmed by this pass (DESIGN section 12, item 11).
