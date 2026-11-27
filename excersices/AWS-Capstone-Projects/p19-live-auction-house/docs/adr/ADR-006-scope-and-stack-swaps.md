# ADR-006: Scope and stack swaps against the site page

**Status:** accepted (27 Nov 2026, fix pass). Scope rows are in DESIGN.md section 0.

## Context

The site page for this project (Live Auction House, Parts 1 to 8) describes a Node and TypeScript stack: Fastify, React and Vite, PostgreSQL in Docker, Redis and Socket.IO for live updates, RabbitMQ for messages, Mock Stripe for payment, and Jaeger for traces. The page also asks for Playwright tests in a headed Edge browser. This learner's assignment is the Python backend core, with offline tests. Each difference below is a deliberate choice, not a gap.

## Decision

| Site | Here | Why |
|---|---|---|
| Node, TypeScript, Fastify, Zod | Python 3.11+, FastAPI, Pydantic v2 | The learner's stack (AGENTS.md: Python services; Trip Buddy uses FastAPI). Same ideas: typed request contracts, one router |
| React and Vite web app | No UI | The brief for this pass is the backend. The UI is a scope row, not a gap |
| PostgreSQL in Docker, `npm start` | SQLite file offline; PostgreSQL in the live phase | Offline tests need no Docker. Known weakness: SQLite serializes writers (DESIGN.md section 10) |
| Plain `pg` with ordered SQL migrations | SQLAlchemy 2.0 models and `create_all` | Fewer moving parts for the offline phase. Migrations are a live-phase item |
| Currency USD, $1 minimum | INR, minor units (paise), minimum from `MIN_BID_INCREMENT_MINOR` (default 100) | Same rule; the learner's currency. The unit maths is the same |
| Reason codes `BID_TOO_LOW`, `AUCTION_CLOSED`, `SELLER_CANNOT_BID` | `below_minimum`, `auction_ended`, `own_auction` (DESIGN.md section 6) | Naming only. The page reacts by code, and so does this API |
| Socket.IO and Redis for live updates | `PubSub` port, in-memory. The relay sends a doorbell (ids and type, `relay.py::_doorbell`). The broker keeps the full envelope | The transport is out of scope. Site rule kept: pages re-fetch after an event and the event carries no price (27 Nov, DESIGN.md section 12 item 13) |
| `SELECT ... FOR UPDATE SKIP LOCKED` for the close claim | Due-auction sweep plus conditional `UPDATE ... WHERE status = 'open'` (ADR-002 style) | Works with one or many workers, offline. SKIP LOCKED is PostgreSQL-only and belongs to the live phase |
| RabbitMQ with a durable exchange | `Broker` port with confirms; `RabbitMQBroker` stub | Confirms are offline. The durable exchange, persistent flag and manual acks need the broker |
| Mock Stripe as a separate service with hosted checkout | Signed webhook verification, the paid transition and the HTTP route `POST /api/webhooks/payments` (27 Nov), role-based payment view `GET /api/auctions/{id}/payment` (27 Nov) | The hosted page is a separate service and a paid third party's surface. Its signature and idempotency rules are what the code covers (ADR-005). Session creation with the provider is not built |
| Jaeger and OpenTelemetry with a business-only sampler | `Tracer` port, `ListTracer`, W3C context on the outbox | OpenTelemetry SDK and a collector need the live phase. The context rules are offline (ADR-005) |
| Playwright bidding war in four headed Edge windows | Offline threaded race (`tests/test_bidding_race.py`); live run in Phase 8 | Needs a browser and a UI. The offline race proves the same invariant with threads |

## Update, 27 Nov 2026 (open-items pass)

- Import order: `bidding.py` loads no outbox or tracing module. The outbox write is passed in as `on_accepted` (`services/bid_events.py` supplies it). The API is split into `routes.py` (Phase 1), `bid_routes.py` and `checkout_routes.py`, so the Phase 1 test runs with `routes.py` alone.
- Pub/sub doorbell, retry limit and dead letters: see the Decision table above and ADR-007.
- Stack swaps: no new swap was needed. The new rows are the webhook route and the payment view.

## Consequences

- Good: each swap has a stated reason and a test or a stub that fails fast when the live service is missing.
- Cost: the learner cannot compare this code with the course's code line by line. The mapping above is the bridge.
- Cost: the site's own checkpoints (headed browser runs, Jaeger screenshots) cannot be ticked from this pass. They are listed as out of scope in DESIGN.md section 0.
