# p19 Live Auction House: system design

**Status:** written, not run. **Scope of this pass: the Python backend core only** (FastAPI and SQLAlchemy 2.0). **There is no React UI in this pass.** The course stack (React, PostgreSQL, Redis, RabbitMQ, Jaeger, Socket.IO, Stripe-style checkout) is mapped to small interfaces (adapters). Each interface has an in-memory or fake version for offline tests and a stub for the real service. The UI, live Socket.IO transport and real brokers come later.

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
| How to stop two bids both winning | `SELECT ... FOR UPDATE`; Redis lock; SERIALIZABLE isolation; optimistic compare-and-set (CAS) | **Optimistic CAS** in offline and first live version. `FOR UPDATE` is the production option | One conditional `UPDATE` decides the race. No lock held across the app. See ADR-002 |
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
| `GET /api/health` | none | 200 `{"status": "ok"}` |

**Outbox envelope** (what the relay sends to the broker and to pub/sub):

```json
{"event_id": 17, "event_type": "bid.placed", "aggregate_type": "auction",
 "aggregate_id": "3", "data": {"auction_id": 3, "bidder_id": "bidder-a", "amount_minor": 110000, "version": 2}}
```

- `event_id` is the outbox primary key. It is the dedupe key for consumers.
- `bid.placed`: auction_id, bidder_id, amount_minor, version.
- `auction.closed`: auction_id, winner_id (may be null), winning_amount_minor (may be null).
- `order.paid`: auction_id, order_id, amount_minor, provider_charge_id.

## 7. Data and memory

| Table | Key columns | Constraints and notes |
|---|---|---|
| `auctions` | id, title, seller_id, status, starting_price_minor, current_price_minor, min_increment_minor, highest_bidder_id, version, ends_at, winner_id, winning_amount_minor, closed_at | `status` in (open, closed). `version` starts at 0 |
| `bids` | id, auction_id, bidder_id, amount_minor, version, created_at | **Unique (auction_id, version).** A second bid at the same version fails at the database, even if the app has a bug |
| `outbox_events` | id, aggregate_type, aggregate_id, event_type, payload (JSON text), created_at, published_at | Index on `published_at`. Relay reads `published_at IS NULL` in id order |
| `orders` | id, auction_id, buyer_id, amount_minor, currency, status, idempotency_key, provider_charge_id, created_at | **Unique auction_id** (one order per auction). **Unique idempotency_key.** `status` in (pending, paid) |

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
| Broker down during relay | Exception stops the run. Rows stay unpublished and go out on the next run | `tests/test_relay.py::test_broker_failure_leaves_rows_unpublished` |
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
11. ADR-002 (compare-and-set) is cited here and in `bidding.py`. The review pass could not confirm its file name under `docs/adr/`, so the file needs checking.

## 13. Four senior interview questions

1. **Why optimistic CAS instead of `SELECT ... FOR UPDATE`? When would you switch?**
   *Hint:* CAS holds no lock across the app and fails fast. `FOR UPDATE` is simpler to reason about under high contention on one row, and the row lock is held only for the transaction. Switch when conflicts are frequent and retries are costly. Show the SQL for both.
2. **How does the outbox keep a bid and its event consistent? What does it not guarantee?**
   *Hint:* Same transaction, so both commit or neither does. It does not give exactly-once: a crash after publish and before marking causes a duplicate. Consumers dedupe by `event_id`.
3. **How is the winner charged exactly once? What is the provider's role?**
   *Hint:* The key is derived from the auction id and is stable. The provider returns the same charge for a repeated key. The unique `auction_id` stops a second order. The app must not hold a transaction open during the provider call.
4. **What breaks if two scheduler instances run close at the same time?**
   *Hint:* Nothing, if the close is a conditional update `WHERE status = 'open'` and only the rowcount-1 caller writes the event. Name the one thing that would break it: writing the event before checking the rowcount.
