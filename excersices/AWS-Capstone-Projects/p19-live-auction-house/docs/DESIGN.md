# p19 Live Auction House: system design

**Status:** written, not run. **Scope of this pass: the Python backend core only** (FastAPI and SQLAlchemy 2.0). **There is no React UI in this pass.** The course stack (React, PostgreSQL, Redis, RabbitMQ, Jaeger, Socket.IO, Stripe-style checkout) is mapped to small interfaces (adapters). Each interface has an in-memory or fake version for offline tests and a stub for the real service. The UI, live Socket.IO transport and real brokers come later.

**Fix pass, 27 Nov 2026.** Two correctness bugs fixed (no-bid close, bid deadline read after the lock). The scope table below was added from the site page, and the gaps it names were closed in code where they are backend work. Nothing has been run.

## Scope from the site page

Source: the three site pages for Live Auction House (Parts 1 to 8): `balajiraghuram92.github.io/AWS-Capstone/live-auction-setup/`, `live-auction-build/` and `live-auction-ship/`. Each row is one deliverable, check or stretch item from those pages. **Covered** means code and an offline test here. **Added** means this pass wrote it. **Out of scope** gives the reason: UI, a paid third-party service, live infrastructure, a process step, or a decision recorded in an ADR. ADR-006 explains the stack swaps.

| # | Site page and item | Where we cover it | Status |
|---|---|---|---|
| 1 | Part 1: install tools, pick an agent, throwaway first build | Process, not code. STAGES.md stage 0 | Covered (docs) |
| 2 | Part 1: AGENTS.md rules and grilling, decisions written down | Section 1 and section 4 here; ADR-006 | Covered (docs) |
| 3 | Part 1: npm workspaces monorepo, one `npm start` | Python project; no Node workspace | Out of scope: Node stack (ADR-006) |
| 4 | Part 1: PostgreSQL in Docker, only infrastructure in Docker | SQLite offline; PostgreSQL in Phase 8 | Out of scope: live infrastructure (ADR-006) |
| 5 | Part 1: `GET /api/health` runs `SELECT 1`; 503 when the database is down | `app/api/routes.py` `health`; `tests/test_api.py` 503 test | Added |
| 6 | Part 1: OpenTelemetry console baseline, request IDs in logs | `Tracer` port (`app/observability/tracing.py`). No OTel SDK, no request-ID middleware | Out of scope: SDK needs a live exporter (ADR-005, ADR-006) |
| 7 | Part 1: checkpoint, `npm test` passes | `pytest` suite (not run) | Covered |
| 8 | Part 2: catalogue read from the database, six seeded lots | `tests/fixtures/auctions.json` seeds the offline tests. No catalogue page | Out of scope: catalogue page is UI |
| 9 | Part 2: ten demo users, footer switcher, per-tab user | `X-User-Id` header is the stand-in (section 8). No switcher | Out of scope: switcher is UI |
| 10 | Part 2: money as integer cents | `app/core/money.py`, minor units; `tests/test_money.py` | Covered |
| 11 | Part 2: listing fields: title, category, description, condition, location, starting price, closing time | Title, starting price, increment and closing time in `CreateAuctionIn`. Other fields are form fields | Out of scope: category, description, condition and location are UI and search fields |
| 12 | Part 2: listings publish at once; seller is the active user | `create_auction` with seller from the header | Covered |
| 13 | Part 2: closing times in UTC | Naive UTC in the database; `CreateAuctionIn` converts aware input | Covered |
| 14 | Part 2: pictures chosen by category | None | Out of scope: UI assets |
| 15 | Part 2: anyone except the seller may bid; API enforces | `seller_id != bidder` in the CAS predicate; `tests/test_bidding_race.py::test_seller_cannot_bid` | Covered |
| 16 | Part 2: bid at least $1 above the current amount; API enforces | `minimum_next_bid`; 409 `below_minimum` with `minimum_minor`; `test_api` and `test_minimum_boundary_is_exact` | Covered (INR paise, ADR-006) |
| 17 | Part 2: ended auctions stay visible and reject bids | `auction_ended` reason; `GET /api/auctions/{id}` still answers | Covered |
| 18 | Part 2: each accepted bid stored with bidder, amount and time | `bids` table, `created_at` = decision time (ADR-004) | Covered |
| 19 | Part 2: bid history, newest first | `GET /api/auctions/{id}/bids`; `list_bids`; `test_api::test_rejected_below_minimum...` | Added |
| 20 | Part 2: 201 for accepted; 409 with a readable error and the minimum | 201 `BidOut`; 409 `{"reason", "minimum_minor"}`. Readable text is left to the page | Covered (reason codes, ADR-006) |
| 21 | Part 2: the five tries (own bid, low bid, exact minimum, stale minimum, after close) | `tests/test_bidding_race.py` and `tests/test_api.py` cover each rule | Covered (offline, not clicked) |
| 22 | Part 2: simultaneous bids deferred to Part 3 | Built together here: the lock is in the first version of the bid path | Covered (scope moved earlier) |
| 23 | Part 2: the four-window headed bidding war (Edge, Playwright) | Threaded race, `tests/test_bidding_race.py` | Out of scope: browser UI. The offline race covers the invariant |
| 24 | Part 2: one commit per slice | Repository process | Out of scope: repository workflow |
| 25 | Part 3: `SELECT ... FOR UPDATE` on the auction row, then read the price | `app/services/bidding.py` step 1 and 2 | Covered (ADR-004) |
| 26 | Part 3: serialized bids per auction; other auctions do not block | Row lock is per auction id; bids on other auctions use other rows | Covered (SQLite-serialized offline, PostgreSQL row lock live) |
| 27 | Part 3: three equal bids give one 201 and two refusals | `test_three_equal_bids_at_once_give_exactly_one_winner`. Refusals are `stale_version` because all three saw version 0 | Added |
| 28 | Part 3: accepted history strictly increasing by at least $1 | CAS minimum predicate; `test_minimum_boundary_is_exact` | Covered |
| 29 | Part 3: clock injected into the app, tests control it | `clock` callable on `place_bid`; `clock` in `build_container` | Covered |
| 30 | Part 3: clock boundary: 1 ms before accepted, at the deadline rejected, after rejected | `tests/test_bid_deadline.py::test_clock_boundary...` (parametrized) | Added |
| 31 | Part 3: a bid that waited for the lock past 6:00 pm is rejected | `tests/test_bid_deadline.py::test_bid_that_waits_past_the_end_time_is_rejected` | Added (bug fix) |
| 32 | Part 3: 409 codes with current price, minimum and end time | Minimum returned. Current price and end time are read again by the page | Out of scope: the page re-reads `GET` after a 409 (site rule kept in UI) |
| 33 | Part 3: page refreshes on conflict, keeps the typed amount, never resubmits | Backend never retries a bid | Out of scope: UI |
| 34 | Part 3: open page switches to Ended at the deadline | API rejects after the deadline; the timer is UI | Out of scope: UI timer |
| 35 | Part 3: no idempotency key for bids | Decided on the site and recorded there. Checkout uses a server key (ADR-003) | Out of scope (site decision) |
| 36 | Part 3: concurrency API test and flipped bidding war | Offline race and three-bid test; the flipped browser test is UI | Covered (backend) / Out of scope (browser) |
| 37 | Part 4: Socket.IO live updates in the browser | `PubSub` port; relay publishes after commit | Out of scope: transport and UI (ADR-006) |
| 38 | Part 4: Redis as a backplane for several API copies | `PubSub` port is the seam; `RedisPubSub` stub | Out of scope: live infrastructure |
| 39 | Part 4: events sent only after COMMIT; rejected bids publish nothing | Relay reads committed outbox rows; `test_rejected_bid_writes_no_outbox_row` | Covered |
| 40 | Part 4: a publish failure never fails the bid | Relay runs after the bid commits; `test_broker_failure_leaves_rows_unpublished` | Covered |
| 41 | Part 4: the event carries only `{slug, bidId}` (doorbell) | `relay.py::_doorbell` sends ids and type only; the broker message keeps the full envelope. `tests/test_relay.py::test_pubsub_receives_live_update_through_subscription` | Added (27 Nov, section 12 item 13) |
| 42 | Part 4: re-fetch after reconnect; Redis starts before the API | Socket and UI behaviour | Out of scope: UI and live infrastructure |
| 43 | Part 4: live Playwright test in two windows | None | Out of scope: browser UI |
| 44 | Part 5: hidden-defect hunt with a fresh agent | Process exercise. The tests that would catch the planted bug (lock order, no-bid close) exist | Out of scope: process exercise for a second agent |
| 45 | Part 6: close worker polls and records winner or "no bids" | `app/services/closing.py`, `app/worker.py`; `test_auction_without_bids_closes_with_no_winner` | Covered (bug fix: no-bid winning amount) |
| 46 | Part 6: the deadline is the bidding cutoff | Bids judged at decision time; close only after `ends_at` | Covered |
| 47 | Part 6: winner is the highest committed bid; ties go to the earlier bid | Each accepted bid beats the last by at least the increment, so ties cannot happen | Covered (by construction) |
| 48 | Part 6: close and outbox row in one transaction | `close_auction` and `add_outbox_event` in one `session.begin()` | Covered |
| 49 | Part 6: two close workers claim disjoint sets with `FOR UPDATE SKIP LOCKED` | Conditional `UPDATE ... WHERE status = 'open'`; concurrent closes publish once | Covered with a substitute (ADR-006). SKIP LOCKED is live-only |
| 50 | Part 6: publisher with durable exchange, persistent messages and confirms | Confirms and mark-after-confirm in `OutboxRelay`; `test_missing_confirm...` | Added (confirms). Durable exchange and persistence: out of scope (RabbitMQ stub) |
| 51 | Part 6: notification consumer, one delivery per event, idempotent | `NotificationConsumer` with `consumed_events` inbox; `tests/test_notifications.py` | Added |
| 52 | Part 6: redelivery, duplicate events and ordering | `tests/test_notifications.py` (redelivery, lost confirm) | Added |
| 53 | Part 6: pop-ups to the seller and the winner by user room | Socket room and pop-up are UI | Out of scope: UI and live transport |
| 54 | Part 6: pop-up wording | UI copy | Out of scope: UI |
| 55 | Part 6: offline users get nothing later | The inbox keeps the record; delivery is a UI decision | Out of scope: UI delivery rule |
| 56 | Part 6: auction page shows the final outcome after close | `AuctionOut` carries `winner_id` and `winning_amount_minor` | Covered (page is UI) |
| 57 | Part 6: dead-letter queue and retry backoff (stretch) | Retry limit (`max_attempts`, default 5) and the `outbox_dead_letters` table. `tests/test_relay.py::test_poison_row_is_dead_lettered_and_the_rest_still_publish`. Backoff timer not built | Added (27 Nov, ADR-007). Backoff out of scope: broker retries are the live phase |
| 58 | Part 6 working-like-a-team: GitHub issues, worktrees, goals, PRs | Repository workflow | Out of scope: repository process |
| 59 | Part 7: winner-only checkout, only after the close exists | `_reserve_in` checks `closed` and winner; `test_checkout::test_non_winner_cannot_checkout` | Covered |
| 60 | Part 7: the server sets the amount; the browser sends no amount | Amount from `winning_amount_minor`; request body has no amount | Covered |
| 61 | Part 7: proof of payment is a signed webhook only | `app/services/webhooks.py`; HTTP route `POST /api/webhooks/payments` in `app/api/checkout_routes.py`; `tests/test_webhooks.py`, `tests/test_webhook_route.py` | Added (route added 27 Nov) |
| 62 | Part 7: duplicate and replayed webhooks change nothing | `payment_webhook_events` primary key; `test_replayed_event_changes_nothing` | Added |
| 63 | Part 7: repeated clicks give one purchase | `orders` unique `auction_id`; `test_repeated_checkout_does_not_double_charge` | Covered |
| 64 | Part 7: no provider call inside an open transaction | `checkout.py` (reserve, charge, mark) | Covered (ADR-003) |
| 65 | Part 7: declines and cancels as business states | Hosted page is the provider's. Orders stay `pending` | Out of scope: hosted page and paid third-party surface |
| 66 | Part 7: Mock Stripe service, test cards, its eight fixes | Separate Node service | Out of scope: paid third-party surface (mock is not in this repo) |
| 67 | Part 7: mock restarts and forgets a session; checkout recovers | Session creation is outside this pass | Out of scope: hosted session (paid third-party) |
| 68 | Part 7: seller sees "Awaiting payment" or "Paid"; others see nothing | `app/services/payment_view.py`; `GET /api/auctions/{id}/payment` in `checkout_routes.py`; `tests/test_payment_view.py` (seller gets status only, others `{"role": "none"}`) | Added (27 Nov, section 12 item 15) |
| 69 | Part 7: timestamped webhook signatures (stretch) | Signature covers the raw body only | Out of scope: stretch, open item (section 12, item 16) |
| 70 | Part 8: Jaeger UI, four services, one trace | `Tracer` port; no exporter | Out of scope: live infrastructure (ADR-005, ADR-006) |
| 71 | Part 8: span names `auction.*`, `winner.*`, `mock-stripe.*` | Our names: `bid.place`, `auction.close`, `checkout.winner`, `outbox.relay` | Covered with our names (ADR-006) |
| 72 | Part 8: trace context across the time gaps (auction, close, message, session) | `outbox_events.traceparent`, relay headers, `tests/test_traceparent.py`. Auction, close and session rows: open item (section 12, item 12) | Added (outbox and broker only) |
| 73 | Part 8: business-only sampling; no health, polling, transaction or SQL spans | `Tracer` only opens business spans; no SQL spans exist | Covered by design (the sampler is live) |
| 74 | Part 8: no SQL text, bodies, card data, names or handles in traces | Span attributes carry IDs and amounts only | Covered |
| 75 | Part 8: a decline or a rejected bid is an outcome, not an error | `BidRejected` is raised after the span closes | Added (fix in this pass) |
| 76 | Part 8: read-only telemetry for agents | Operations policy | Out of scope: operations |
| 77 | Part 8: redactor matches the database name (stretch) | None | Out of scope: stretch |
| 78 | Site: quiz, checkpoints, watch lists, "what to remember" | Teaching material on the site | Out of scope: site presentation |
| 79 | Ship: "Why one word matters": `FOR SHARE` planted bug, fix is `FOR UPDATE` plus the three-equal-bids test | `app/services/bidding.py:64` (`with_for_update()`); `tests/test_bidding_race.py::test_three_equal_bids_at_once_give_exactly_one_winner` | Covered (added in the second audit) |
| 80 | Build: "Simulator: lock off, lock on" (browser) | The invariant is the row lock and CAS in row 25 and the three-bid test | Out of scope: browser simulator |
| 81 | Ship: "Simulator: crash anywhere" (browser, press Crash at each close step) | The invariants it shows (no lost event, no duplicate pop-up) are covered by rows 39 to 41, `tests/test_outbox_atomic.py`, `tests/test_relay.py` and `tests/test_notifications.py`. The simulator itself is UI | Out of scope: browser simulator |

**Totals (counted 27 Nov, after the open-items pass):** 81 rows (recounted in the second audit; rows 79 to 81 added). Covered: 34. Added: 15 (12 in the first fix pass, 3 in the open-items pass: rows 41, 57 and 68; row 61 gained the HTTP route). Out of scope: 32, each with a reason. Open items that the out-of-scope rows point to are in section 12 (items 12, 16 and 17).

**Not in the site, but in this pass:** import order (`tests/test_import_order.py`: Phase 1 and Phase 2 modules load no later phase) and the split of the API into `routes.py`, `bid_routes.py` and `checkout_routes.py`. These are for the phase-by-phase build, and they are in `docs/PHASES.md`.

## Questions to answer before building (grill step)

Answer these first. Section 4 records the choice made for each one.

1. **Who can bid?** Any signed-in user except the seller. The seller check sits inside the bid's SQL predicate.
2. **What is a valid bid?** A whole number of minor units (paise) at or above the minimum. The minimum is the starting price for the first bid, then the current price plus a fixed increment.
3. **Can two bids be valid against the same view of the auction?** Yes. The design must make exactly one of them win. The loser must not win later on a fresh read.
4. **What does the client send?** The version it saw (`expected_version`). A bid made on a stale view is rejected. The server does not quietly re-check it against newer data.
5. **Does a bid after the end time count?** No. The end time is fixed. A soft close (extend on late bids) is an open question.
6. **Who closes an auction, and can that run twice?** A scheduler calls an idempotent close. Running it twice must change nothing and publish nothing new.
7. **Do other parts learn about a bid?** Yes, through events. An event must not be lost when the broker is down or the app crashes after commit. Design: an outbox row written in the same transaction (at-least-once delivery, consumers dedupe by `event_id`).
8. **How long does the winner have to pay?** Open. v1 has no payment window.
9. **Does the app ever see card details?** No. A hosted payment provider holds them. We store only a charge id and a status.
10. **How many charges per auction?** Exactly one, even with a double click or a lost response.
11. **What is the peak load?** Assumed: 1,000 open auctions, and up to 50 bidders on one auction at the same moment. This drives the race test and the latency target.
12. **Is `X-User-Id` real auth?** No. It stands in for auth, as in Trip Buddy v1. Anyone who can set the header can act as any user. This must be replaced before any real use.
13. **Which database do the offline tests use?** A SQLite file in `tmp_path`. SQLite serializes writers, so it is a weaker test of concurrency than PostgreSQL. A live PostgreSQL race run is required in Phase 8.

## 1. Problem framing

A live auction site must never let two bids both win the same price. The winner must pay exactly once. A bid and its notifications must not diverge after a crash. The ask comes from the learner's own assignment, to rehearse senior backend interview topics (concurrency control, transactional outbox, idempotent payments, scheduled jobs) on a small system. A good result: offline tests prove the race, the outbox atomicity, the relay, the idempotent close and the no-double-charge checkout. The trade-offs are written down in ADRs.

## 2. Requirements

**Functional**

- F1. Create an auction. The seller is the authenticated user. Fields: title, starting price (minor units), minimum increment (minor units), end time.
- F2. Read an auction: status, current price, version, highest bidder, winner.
- F3. Place a bid with `amount_minor` and `expected_version`. The response is accepted (with the new version) or rejected (with a reason code).
- F4. Every accepted bid writes a `bids` row and a `bid.placed` outbox row in one transaction.
- F5. An outbox relay publishes each unpublished row to the broker and to the live pub/sub channel, then marks the row published.
- F6. Close an auction at or after its end time. The close is an idempotent function run through a scheduler interface. The winner is the highest bidder. With no bids there is no winner. The close writes an `auction.closed` outbox row.
- F7. The winner checks out. One order per auction. The provider is charged once, with a stable idempotency key. The order gets `order.paid` in the outbox.
- F8. Only the winner can check out. The seller cannot bid on their own auction.
- F9. Each main step opens a span through a tracer interface. The default tracer is a no-op.
- F10. A health endpoint.

**Non-functional (with numbers)**

- N1. Correctness: 0 double winners in 200 repeated offline races. 0 in a 50-thread live PostgreSQL run (Phase 8).
- N2. Money: integer minor units only, no floats. 0 drift across 1-paise increment tests.
- N3. Latency target: p95 `POST /bids` under 150 ms on local PostgreSQL at 50 concurrent bidders. This is measured in Phase 8, not offline.
- N4. Outbox lag target: p95 under 5 s from commit to publish, with the relay running every second.
- N5. Charges: exactly 1 provider charge per auction. Checked offline and live.
- N6. Cost: LLM spend is zero (this project has no LLM call). Infrastructure is a fixed monthly cost, not per request. The marginal cost of a bid is one transaction and two rows.
- N7. Retention: bids and orders are financial records. Assumed 7 years. Confirm the legal requirement for the country of operation (open question).

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Here | Status |
|---|---|---|
| `X-User-Id` header and `get_current_user` dependency | `app/api/deps.py` | *reused* (still a stand-in for real auth) |
| `user_id` taken only from the request, never from the body | Seller and bidder ids are read from the header only | *reused* |
| FastAPI router with a Pydantic v2 contract | `app/api/routes.py`, `app/api/schemas.py` | *reused*, one router, no SSE |
| SQLAlchemy 2.0 typed models and sessions | `app/db/models.py`, `app/db/session.py` | *reused* |
| `hmac.compare_digest` on a payload hash for approved bookings | Not needed. No LLM approval step exists here | *new here* (idempotency key instead) |
| Integer maths for costs (`// people`) | `app/core/money.py`, integer minor units | *changed*, minor units everywhere |
| Offline eval harness (Recall@3, MRR@3) | Offline concurrency and idempotency tests | *changed* |
| LangGraph `StateGraph`, `interrupt()`, Postgres checkpointer | Not used. The flow is a plain transaction and a retry-safe function | *new here* (no LLM) |
| `core/llminfo.py` LLM and embedding helpers | Not used | *new here* (no LLM) |
| Provider-agnostic helper names, fail fast on missing config | `app/core/config.py` raises `ValueError` when a required setting is missing | *reused* pattern |

## 4. Decisions and trade-offs

| Decision | Alternatives | Chosen | Why |
|---|---|---|---|
| How to stop two bids both winning | `SELECT ... FOR UPDATE`; Redis lock; SERIALIZABLE isolation; optimistic compare-and-set (CAS) | **Lock, then CAS.** `SELECT ... FOR UPDATE` on the auction row first, then the clock, then one conditional `UPDATE`. Amended 27 Nov 2026 | The lock queues bids with no retry; the CAS predicate still decides. See ADR-002 and ADR-004 |
| When the bid deadline is read | In the route, before the call; after the lock | **After the lock**, inside the transaction, through an injected clock | A bid that waited past the end is rejected. Stored `created_at` is the same reading. See ADR-004 |
| Proof of payment for hosted checkout | Browser redirect; the sync charge response; signed webhook | **Signed webhook only**, verified over the raw body, deduplicated by event id | A redirect proves nothing; a replayed webhook changes nothing. See ADR-005 |
| Consumer duplicates | Dedupe in memory; a "seen" query; an inbox table | **Inbox table** keyed by outbox event id, written in the same transaction as the notification | Survives restarts; a failed notification rolls back so the redelivery is handled. See ADR-005 |
| Publish-to-broker safety | Mark published after publish; after a confirm | **After the broker confirms the batch** | A lost confirm means a resend, never a loss. See ADR-005 |
| Trace across the wait between bid and close | One span open for hours; no context | **W3C traceparent on the outbox row**, forwarded as a broker header | No span stays open while waiting. See ADR-005 |
| Bid row and event consistency | Publish after commit; publish inside the transaction; outbox table | **Outbox table** in the same transaction, relayed | A crash cannot leave a bid without its event, or an event without its bid. See ADR-001 |
| Delivery guarantee | Exactly-once; at-least-once | **At-least-once**, consumers dedupe by `event_id` | Exactly-once across a broker needs more machinery than this scope. See ADR-001 |
| Broker | RabbitMQ; Azure Service Bus (Azure equivalent) | **RabbitMQ interface**, in-memory broker in tests, stub adapter | Matches the course. Azure Service Bus would fit the Azure path |
| Live updates | Socket.IO; Redis pub/sub; Azure Web PubSub or SignalR | **Pub/sub interface**, in-memory in tests, Redis stub | Keeps transport out of the core. Socket.IO is added later as a subscriber |
| Close trigger | In-process timer; cron; Azure Functions timer | **Scheduler interface** that calls the idempotent close, plus a **database sweep** on every worker tick | The close can be run by any scheduler, any number of times. The sweep reads the database, so a restart loses no close. The in-memory scheduler forgets its jobs on restart |
| Payment idempotency | Random key per request; key from client; key derived from auction | **Key derived on the server from the auction id** | Repeated requests and retries reuse one key, so the provider returns the same charge |
| Money type | `float`; `Decimal`; integer minor units | **Integer minor units** (paise) | No rounding drift. `Decimal` is needed only at display time |
| Tracing | Jaeger SDK directly; OpenTelemetry; no-op | **Tracer interface with a no-op default** | The core stays free of the SDK. OpenTelemetry to Jaeger is an (extra) phase |
| Test database | In-memory SQLite (not shared across threads); SQLite file in `tmp_path`; Postgres container | **SQLite file in `tmp_path`** offline, Postgres live | Threads can share a file. Every SQLite transaction starts with `BEGIN IMMEDIATE`, which avoids a read-then-write deadlock. **Weaker than Postgres:** writers never overlap, so the row-lock path is not tested offline (section 10). Phase 8 runs the race live |

## 5. Architecture

```mermaid
flowchart LR
  Client["Client (no UI in this pass)"] -->|"X-User-Id, JSON"| API["FastAPI routes"]
  API --> Auctions["services.auctions"]
  API --> Bid["services.bidding.place_bid"]
  API --> Checkout["services.checkout.checkout_winner"]
  Bid -->|"one txn: CAS UPDATE + bid row + outbox row"| DB[("PostgreSQL / SQLite in tests")]
  Auctions --> DB
  Checkout -->|"reserve, charge outside txn, mark paid"| DB
  Checkout --> Pay["PaymentProvider (idempotency key)"]
  Sched["Scheduler interface"] -->|"run_due(now)"| Close["services.closing.close_auction"]
  Worker["app/worker.py: one tick every interval"] -->|"close_due_auctions(now)"| Close
  Worker -->|"run_due(now)"| Sched
  Worker -->|"run_once(now)"| Relay
  Close --> DB
  Relay["services.relay.OutboxRelay"] -->|"unpublished rows"| DB
  Relay --> Broker["Broker: RabbitMQ stub / in-memory"]
  Relay --> PubSub["PubSub: Redis stub / in-memory"]
  PubSub --> Live["Live bid updates (Socket.IO later)"]
  Tracer["Tracer spans (no-op default)"] -.-> Bid
  Tracer -.-> Close
  Tracer -.-> Checkout
  Tracer -.-> Relay
```

**Components (one responsibility each)**

- `app/core/`: settings (`config.py`), clock (`clock.py`), money maths (`money.py`).
- `app/db/`: models (`models.py`), engine and session factory (`session.py`).
- `app/services/`: auctions, bidding (CAS), outbox helper, closing (with the due-auction sweep), checkout (three-step flow), orders (reserve and mark paid), relay, error types.
- `app/worker.py`: the tick loop. Each tick runs the sweep, the scheduler, then the relay. Run with `python -m app.worker`.
- `app/adapters/`: broker, pub/sub, payment provider, scheduler. Each has a protocol, an in-memory or fake version, and a stub.
- `app/observability/tracing.py`: tracer protocol, no-op and list tracers.
- `app/container.py`: wires adapters and services into one object for the API.
- `app/api/`: schemas, dependencies, routes, app factory.

## 6. State and contracts

**Auction state machine:** `open` → `closed`. There is no other transition. The `version` column counts accepted bids.

**Bid reason codes** (returned as `{"reason": "..."}` with the HTTP status in brackets):

| Reason | Meaning | HTTP |
|---|---|---|
| `not_found` | No such auction | 404 |
| `own_auction` | Bidder is the seller | 403 |
| `auction_closed` | Status is not `open` | 409 |
| `auction_ended` | `ends_at <= now` | 409 |
| `stale_version` | `expected_version` is not the current version | 409 |
| `below_minimum` | Amount under the minimum next bid | 409 |
| `conflict` | Rejected for another reason after a fresh read | 409 |

**Endpoints**

| Method and path | Request | Response |
|---|---|---|
| `POST /api/auctions` | `CreateAuctionIn` (title, starting_price_minor, increment_minor, ends_at) | 201 `AuctionOut` |
| `GET /api/auctions/{id}` | none | 200 `AuctionOut` |
| `POST /api/auctions/{id}/bids` | `BidIn` (amount_minor, expected_version) | 201 `BidOut` (auction_id, version, amount_minor) or 4xx with reason |
| `POST /api/auctions/{id}/checkout` | none | 200 `OrderOut`; 403 not the winner; 404; 502 provider failed |
| `GET /api/auctions/{id}/bids` | none | 200 list of `BidHistoryOut` (bidder_id, amount_minor, created_at), newest first; 404 unknown auction |
| `GET /api/health` | none | 200 `{"status": "ok", "db": "ok"}`; 503 `{"status": "down", "db": "down"}` when `SELECT 1` fails |

A 409 bid body is `{"reason": ...}`, plus `"minimum_minor"` when the reason is `below_minimum`. The minimum is the smallest amount accepted on the fresh view.

Webhook route (hosted checkout): `POST /api/webhooks/payments` reads the raw body and the `x-payment-signature` header, then calls `apply_paid_webhook(session_factory, raw_body, signature, secret, now)`. It returns 200 with the JSON body `{"outcome": "paid"}`, `"noop"` or `"duplicate"`. It returns 400 for `bad_signature`, `does_not_match_order`, `malformed`, `unexpected_type`, `stale_timestamp` or `future_timestamp` (`WebhookRejected`), and 503 when `PAYMENT_WEBHOOK_SECRET` is missing. Code: `app/api/checkout_routes.py:56-70`.

**Outbox envelope** (what the relay sends to the broker and to pub/sub):

```json
{"event_id": 17, "event_type": "bid.placed", "aggregate_type": "auction",
 "aggregate_id": "3", "data": {"auction_id": 3, "bidder_id": "bidder-a", "amount_minor": 110000, "version": 2}}
```

- `event_id` is the outbox primary key. It is the dedupe key for consumers.
- The relay sends the envelope as the message body, with `message_id` = `event_id` and, when the row has one, the header `traceparent` (W3C, `00-<32 hex>-<16 hex>-01`). A consumer reads it with `parse_traceparent`, which ignores malformed values.
- Broker publish is confirmed per batch: `wait_for_confirms()` runs after the last publish and before any row is marked.
- `bid.placed`: auction_id, bidder_id, amount_minor, version.
- `auction.closed`: auction_id, winner_id (may be null), winning_amount_minor (may be null).
- `order.paid`: auction_id, order_id, amount_minor, provider_charge_id.

## 7. Data and memory

| Table | Key columns | Constraints and notes |
|---|---|---|
| `auctions` | id, title, seller_id, status, starting_price_minor, current_price_minor, min_increment_minor, highest_bidder_id, version, ends_at, winner_id, winning_amount_minor, closed_at | `status` in (open, closed). `version` starts at 0 |
| `bids` | id, auction_id, bidder_id, amount_minor, version, created_at | **Unique (auction_id, version).** A second bid at the same version fails at the database, even if the app has a bug |
| `outbox_events` | id, aggregate_type, aggregate_id, event_type, payload (JSON text), created_at, published_at, traceparent, attempts, last_error, next_attempt_at, dead_lettered_at | Index on `published_at`. Relay reads unpublished rows in id order, skipping rows with `dead_lettered_at` set and rows whose `next_attempt_at` is still in the future. `traceparent` is nullable (no tracing, no value). `attempts` counts failed publishes (ADR-007) |
| `outbox_dead_letters` | outbox_event_id, event_type, attempts, last_error, dead_lettered_at | Written once when a row reaches `max_attempts` (default 5). The row is never retried automatically (ADR-007) |
| `orders` | id, auction_id, buyer_id, amount_minor, currency, status, idempotency_key, provider_charge_id, created_at | **Unique auction_id** (one order per auction). **Unique idempotency_key.** `status` in (pending, paid) |
| `payment_webhook_events` | id (provider event id), order_id, received_at | **Primary key on id**: a replayed event is refused by the database. Only recorded after the signature and the order match |
| `consumed_events` | event_id (outbox id), consumed_at | **Primary key on event_id**: the inbox. A second delivery of a handled event is a duplicate |

**Where the per-user filter sits.** There is no per-user memory store. Each user-scoped read filters by the id from the request:

- Checkout reads the auction and checks `winner_id == user_id`.
- Order reads (if added) filter by `buyer_id`.
- Bids are visible per auction, so no per-user filter is needed for reads.

No table is shared across users in a way that leaks data. Money is never computed in SQL with floats.

## 8. Security and isolation

- `user_id` (the bidder, seller and buyer) comes only from the `X-User-Id` header through `get_current_user`. It never comes from the body. v1 trusts the header, which is a known gap. Replace it with Entra ID or a gateway-verified token before any real use.
- The bidder cannot be chosen by the client in the body. The seller cannot bid on their own auction (checked in the bid's SQL predicate, not only in Python).
- The client sends the amount and the version it saw. The server decides validity. The amount is an integer number of minor units, with `gt=0` in Pydantic.
- Checkout: only `winner_id == user_id` can check out. Other users get 403.
- The idempotency key is built on the server from the auction id. Clients cannot choose it, so a client cannot create a second charge by changing the key.
- The app stores only the provider charge id and status. No card data, no secrets in logs. The API key comes from `PAYMENT_API_KEY` (name only in `.env.example`).
- No LLM is in the loop, so no prompt-injection surface exists here.
- Invariant from `AGENTS.md`: no LangGraph node here. The same idea applies: **no provider call inside an open database transaction.** Reserve the order, release the transaction, call the provider, then mark paid.

## 9. Failure modes

| Failure | Handling | Test that proves it |
|---|---|---|
| Two bids race on one auction | One CAS `UPDATE` wins. The other gets rowcount 0, a fresh read, and `stale_version` | `tests/test_bidding_race.py::test_exactly_one_winner_under_concurrent_bids` |
| Double click on the same bid | Second request has the old `expected_version`, so it gets `stale_version` | `tests/test_bidding_race.py::test_double_click_second_request_is_stale` |
| Outbox insert fails after the bid row | Transaction rolls back. No bid, no version change, no event | `tests/test_outbox_atomic.py::test_outbox_failure_rolls_back_bid` |
| Bid after the end time | Predicate `ends_at > now` fails. Reason `auction_ended` | `tests/test_bidding_race.py::test_bid_after_end_is_rejected` |
| Seller bids on own auction | Predicate `seller_id != bidder` fails. Reason `own_auction` | `tests/test_bidding_race.py::test_seller_cannot_bid` |
| Broker down during relay | A `BrokerOutage` stops the batch and opens a broker-wide circuit (waits 1, 2, 4 ... 60 s, `app/services/relay_circuit.py`). No row is charged an attempt, and nothing is sent until the circuit closes. Rows stay unpublished and go out after recovery. **Fixed 29 Nov (section 12, item 18).** | `tests/test_relay_circuit.py` (`test_an_outage_counts_against_no_row`, `test_long_outage_parks_nothing_and_the_backlog_goes_out_after_recovery`); `tests/test_relay.py::test_broker_failure_leaves_rows_unpublished` |
| Crash after publish, before marking published | Duplicate publish on the next run. Consumers dedupe by `event_id` (at-least-once) | Documented in ADR-001. Not automated offline |
| Relay run twice | Second run publishes nothing new | `tests/test_relay.py::test_relay_publishes_each_event_once_and_is_idempotent` |
| Scheduler fires close twice, or two schedulers run | `UPDATE ... WHERE status = 'open'`. Second call changes nothing | `tests/test_closing.py::test_close_is_idempotent` |
| Worker tick fails (broker down, database blip) | Loop logs the error and runs the next tick. Unpublished rows stay in the outbox | `tests/test_worker.py::test_loop_keeps_going_after_a_failed_tick` |
| Process restart loses in-memory close jobs | Each tick sweeps the database for open auctions past their end. Closes are idempotent | `tests/test_worker.py::test_one_tick_closes_and_publishes` (no job is scheduled in that test) |
| Close before end time | `CloseTooEarly`. Nothing changes | `tests/test_closing.py::test_close_before_end_is_refused` |
| Double click on checkout | Unique `auction_id` on orders. Second request reads the existing order. Provider key is stable | `tests/test_checkout.py::test_repeated_checkout_does_not_double_charge` |
| Response lost after provider charged | Order stays `pending`. Retry reuses the key, and the provider returns the same charge | `tests/test_checkout.py::test_retry_after_lost_response_reuses_charge` |
| Provider down | `PaymentFailed`, order stays pending, API returns 502. Retry later | `tests/test_checkout.py::test_provider_failure_keeps_order_pending` |
| Cross-user checkout | `winner_id != user_id` raises `CheckoutDenied`. API returns 403 | `tests/test_checkout.py::test_non_winner_cannot_checkout` |
| Money drift (floats, rounding) | Integer minor units only. Pydantic rejects non-positive amounts | `tests/test_money.py::test_minimum_next_bid_is_exact` |
| Missing config (`DATABASE_URL`, `PAYMENT_API_KEY`) | `ValueError` at startup. No silent default | `tests/test_money.py` covers `load_settings` |
| Bid waits for the lock past the end time | Clock read after the lock. Rejected as `auction_ended` (ADR-004) | `tests/test_bid_deadline.py::test_bid_that_waits_past_the_end_time_is_rejected` |
| Bid one millisecond before, at, and after the end | Rule is `ends_at > now`. Exactly at the end is too late | `tests/test_bid_deadline.py::test_clock_boundary_one_millisecond_before_at_and_after_the_end` |
| Three equal bids at once | One winner. Two refused as `stale_version` | `tests/test_bidding_race.py::test_three_equal_bids_at_once_give_exactly_one_winner` |
| Auction with no bids closes | No winner and no winning amount (the starting price is not a sale). Bug fixed in the fix pass | `tests/test_closing.py::test_auction_without_bids_closes_with_no_winner` |
| Broker does not confirm a batch | Rows stay pending. The next run sends them again with the same `message_id` | `tests/test_relay.py::test_missing_confirm_sends_again_and_consumers_see_the_same_id` |
| Notification fails after the inbox insert | Inbox row rolls back. Redelivery is handled once | `tests/test_notifications.py::test_failed_notification_rolls_back_so_the_redelivery_is_handled` |
| Redelivered outbox event | Second delivery is `duplicate` (inbox primary key) | `tests/test_notifications.py::test_redelivery_after_success_is_a_duplicate` |
| Malformed broker message | `MalformedMessage`. Nothing recorded | `tests/test_notifications.py::test_malformed_message_is_refused_and_not_recorded` |
| Webhook with a bad, missing or tampered signature | `bad_signature`, before any database work. Order stays pending | `tests/test_webhooks.py::test_missing_or_wrong_signature...`, `test_tampered_body...` |
| Signed webhook for another order, amount or currency | `does_not_match_order`. Not recorded as seen | `tests/test_webhooks.py::test_signed_but_mismatched_event_does_not_mark_paid` |
| Replayed webhook, or a second event for a paid order | `duplicate` or `noop`. One `order.paid` event | `tests/test_webhooks.py::test_replayed_event_changes_nothing`, `test_second_event_for_a_paid_order_is_a_noop` |
| Bid rejected | Span closes normally; the rejection is raised after it, so it is an outcome, not a span error. Code order is the guard. No automated test reads span status (open) | `tests/test_outbox_atomic.py::test_rejected_bid_writes_no_outbox_row` (no event on rejection) |
| Database down at health check | `SELECT 1` fails. 503 | `tests/test_api.py::test_health_is_503_when_the_database_is_down` |

## 10. Evaluation plan

**Offline (pytest, no network, no Docker):**

| Check | Size | Target |
|---|---|---|
| Concurrent bid race, two threads, fresh auction per round | 200 rounds | 0 rounds with two winners. 1 winner in every round |
| Outbox atomicity (bid and event in one transaction) | 1 forced failure and 1 success | Failure leaves 0 bids and 0 outbox rows |
| Relay idempotency | 2 runs over 5 events | 5 broker messages total, 0 on the second run |
| Close idempotency | 3 calls for one auction | 1 `auction.closed` event |
| Worker tick: close and relay in one pass | 1 ended auction, 1 bid | Tick 1: 1 close and 2 events published. Tick 2: nothing |
| Checkout no-double-charge | 3 calls, plus 1 lost response | 1 provider charge |
| Money exactness | 1-paise increments up to 1,000 | 0 drift |
| Waiting bid past the end (fake clock moved while the lock is held) | 1 bid, held 0.3 s | Rejected `auction_ended`, clock read once, after the lock |
| Clock boundary | Ends minus 1 ms, exactly the end, plus 1 ms | Accepted, rejected, rejected |
| Three equal bids, three threads | 1 round | 1 winner, 2 `stale_version` |
| Lost broker confirm | 1 bid, confirm fails once | Row pending after the failure; second run sends it again with the same id |
| Notification redelivery | 2 deliveries, 1 failed notification | 1 notification; the failed one leaves no inbox row |
| Webhook replay and mismatch | 1 valid, 1 replay, 4 mismatched fields, 1 bad signature | 1 `paid`, 1 `duplicate`, 0 changes for the rest |

The offline tests are the real acceptance for this pass. They use a SQLite file, which serializes writers. They are weaker than PostgreSQL for concurrency.

**Limit of the SQLite race test.** `BEGIN IMMEDIATE` makes the second writer wait until the first commits. The offline race therefore shows that the WHERE clause and the rowcount logic pick exactly one winner. It does not exercise PostgreSQL's row-lock path, where a blocked UPDATE re-checks its WHERE after the first transaction commits. Only the live run in Phase 8 covers that: 50 threads, 200 rounds, 0 double winners (PHASES.md P8). Until then the PostgreSQL half of N1 is not verified.

**Live (Phase 8, not in this pass):** PostgreSQL race with 50 threads and 200 rounds, with the same 0-double-winner target. Measure p95 bid latency (N3) and outbox lag (N4) with a load script.

## 11. Cost and latency budget

- LLM calls per run: 0.
- Database transactions per accepted bid: 1 (CAS update, bid insert, outbox insert, one commit).
- Database transactions per checkout: 2 (reserve, mark paid) plus 1 provider call.
- Provider fee per charge: the provider's published rate, not modelled here. Record the rate and its as-of date in Phase 8.
- Azure cost: a fixed monthly cost (small PostgreSQL, one container app). Record the price and the as-of date in Phase 8. Do not quote a price from memory.
- p95 target: bid under 150 ms (N3). Offline tests do not measure latency.

## 12. Open questions

1. Soft close (extend the end time on late bids) or fixed end? Decide before the UI.
2. Payment window for the winner, and what happens when the window expires (relist, next-highest bidder)?
3. Real auth: which provider, and how does the app verify the token?
4. Legal retention period for orders and bids (N7).
5. Relay with more than one replica: `SELECT ... FOR UPDATE SKIP LOCKED` on PostgreSQL, so two relays do not read the same rows.
6. Which Socket.IO server and which Redis mode for live fan-out?
7. Consumers of `bid.placed` and `order.paid` (notifications, email) are out of scope. Who owns their dedupe table?
8. The worker uses the in-memory broker, pub/sub and payment provider, so a separate worker process relays events that no consumer sees. It also needs `PAYMENT_API_KEY`, because it shares the API's container. Phase 5 should build adapters per process, so the worker does not need the payment key.
9. The in-memory scheduler forgets its jobs on restart. The database sweep covers closes. Decide in Phase 5 whether to keep the scheduler port.
10. The SQLite race test is weaker than PostgreSQL (section 10). The live 50-thread PostgreSQL race is Phase 8 and has not been run.
11. ADR-002 (compare-and-set) is cited here and in `bidding.py`. Resolved in the fix pass: the file is `docs/adr/ADR-002-optimistic-cas-vs-select-for-update.md`.
12. Trace context is stored only on the outbox row. The site also stores it on the auction, the close row and the provider session, so the trace can join across the close and the checkout. Decide the columns in the live phase.
13. **Closed (27 Nov).** Pub/sub now carries a doorbell (`relay.py::_doorbell`: ids and type). The page re-reads over HTTP. The broker message keeps the full envelope, because the notification consumer needs `data`.
14. **Closed (27 Nov), retry limit; backoff decided 28 Nov.** A row that fails to publish `max_attempts` times is dead-lettered (`outbox_dead_letters`, ADR-007). **Decided 28 Nov 2026: reference default; learner may change.** A failed row waits `min(2^(attempts-1), 60)` seconds before its next try (`app/services/backoff.py`: 1, 2, 4, 8, 16, 32, 60, 60 ...). The row's `next_attempt_at` holds the time; rows behind a waiting row still publish. Tests: `tests/test_backoff.py` (fake clock).
15. **Closed (27 Nov).** `GET /api/auctions/{id}/payment` returns a role view: winner (status and amount), seller (status only), others (`role: none`). See `app/services/payment_view.py`.
16. **Closed (28 Nov 2026), decided: reference default; learner may change.** The webhook body carries `sent_at` (unix seconds, UTC), so the signature covers it. An event more than 5 minutes old, or more than 5 minutes ahead of the receiver's clock, is refused before any database work (`stale_timestamp`, `future_timestamp`). Tests: `tests/test_webhook_replay.py`. The provider's own timestamp header scheme is not modelled; a real provider may sign differently.
17. **Live only.** `FOR UPDATE SKIP LOCKED` for the close claim and the PostgreSQL race. Offline tests use SQLite and a conditional update (section 10, ADR-002).
18. **Closed (29 Nov), decided.** The relay now separates two failures. A `BrokerOutage` (connection) is broker-wide: the batch stops, a circuit opens for 1, 2, 4 ... 60 s (`app/services/relay_circuit.py`), and no row is charged an attempt. A `MessageRejected` (one message refused) is a poison row: it counts one attempt, and it is parked at `max_attempts` (ADR-007). The relay keeps sending the rest of the batch past a poison row (`app/services/relay.py:66-79`). Parked rows return to the outbox with `redrive_dead_letters` (`app/services/redrive.py`): attempts reset, `next_attempt_at` cleared, `outbox_dead_letters` row removed; `last_error` stays until the next failure. Tests (fake clock, fake broker): `tests/test_relay_circuit.py`, `tests/test_redrive.py`, and the rewritten poison-row tests in `tests/test_relay.py`. Open: re-drive is a function only, with no CLI or HTTP route; the circuit lives in each worker process, so each process probes the broker again after its own wait.

## 13. Four senior interview questions

1. **Why optimistic CAS instead of `SELECT ... FOR UPDATE`? When would you switch?**
   *Hint:* CAS holds no lock across the app and fails fast. `FOR UPDATE` is simpler to reason about under high contention on one row, and the row lock is held only for the transaction. Switch when conflicts are frequent and retries are costly. Show the SQL for both.
2. **How does the outbox keep a bid and its event consistent? What does it not guarantee?**
   *Hint:* Same transaction, so both commit or neither does. It does not give exactly-once: a crash after publish and before marking causes a duplicate. Consumers dedupe by `event_id`.
3. **How is the winner charged exactly once? What is the provider's role?**
   *Hint:* The key is derived from the auction id and is stable. The provider returns the same charge for a repeated key. The unique `auction_id` stops a second order. The app must not hold a transaction open during the provider call.
4. **What breaks if two scheduler instances run close at the same time?**
   *Hint:* Nothing, if the close is a conditional update `WHERE status = 'open'` and only the rowcount-1 caller writes the event. Name the one thing that would break it: writing the event before checking the rowcount.
