# p19 Live Auction House: tutoring stages

**How to use:** one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist". Keep answer keys hidden until the learner has answered. When you show code, follow AGENTS.md: the pseudocode is followed in the same message by `<details>` blocks for (a) the learner's current code excerpt with line numbers, (b) the "Reference fix" (only the lines in the Reference range, marked `# <-- changed`), and (c) the "Full reference code" (collapsed, for comparison after the learner has tried).

**Learner folder:** `excersices/Capstone-Practice/p19-live-auction-house/`. Learner paths below are relative to that folder and mirror the reference layout, so `app/core/config.py` there maps to `code/app/core/config.py`.
**Reference:** paths are relative to `excersices/AWS-Capstone-Projects/p19-live-auction-house/`. The reference is an answer key. Quote the lines you need. Never paste it as the answer. It was never run.

## Harness setup (do this first, before Phase 0)

- Copy the acceptance harness into the learner folder: `code/pytest.ini`, `code/requirements.txt`, and all of `code/tests/` (including `fixtures/auctions.json`). These are tests, not the answer. Do not copy `code/app/`.
- `tests/conftest.py` and `tests/fakes.py` import modules at collection time: `app/core/config.py`, `app/db/session.py`, `app/db/models.py`, `app/services/auctions.py`, `app/services/errors.py`, `app/observability/tracing.py`, `app/adapters/broker.py`, `app/adapters/pubsub.py`, `app/adapters/payments.py` (`ChargeResult`). So pytest collects nothing until these exist. The first pytest run that can work is after Stage 2.1. Before that, use the `python -c` checks in each stage.
- `pytest.ini` sets `-q`, so a pass looks like `N passed in Xs`. A failure names the test and the assertion.
- Create empty `__init__.py` files where the reference has them (`app/`, `app/core/`, `app/db/`, `app/services/`, `app/api/`, `app/adapters/`, `app/observability/`).

## Known reference issues at a glance

Each one is repeated in the stage where it applies.

- **Closing bug (Stage 5.1):** `code/app/services/closing.py:48-49` gives an auction with no bids a winning amount. `code/tests/test_closing.py:46-51` expects `None`, so that test fails on the reference.
- **Scheduler is dead across processes (Stage 5.2):** `code/app/api/routes.py:48` schedules a close in the API process. Nothing calls `run_due` on that scheduler. The sweep is the only close path that runs.
- **Harness import chain (above; Stages 0.1, 2.1):** pytest cannot collect until several modules exist.
- **Span gap (Stage 7.1):** only `bid.place` is asserted (`code/tests/test_api.py:76`). The other three span names are never checked.
- **Restart row is not a restart test (Stage 7.2):** DESIGN section 9 maps "process restart" to a test that never restarts.
- **No live or load script (Phase 8):** the reference has no PostgreSQL race script and no latency script. The offline race uses 2 threads, not 50.
- **No "Verify on first install" section (Stage 8.3):** `code/README.md` has "Review pass" and "Open issues" only.
- **ADR-002 open item is stale (Stage 2.1):** `docs/adr/ADR-002-optimistic-cas-vs-select-for-update.md` exists. DESIGN section 12 item 11 and the index open list still say it is unconfirmed.

---

## Module warm-up (once, before Phase 0)

Ask these four. Wait for answers, then teach.

1. Why does the bid path use one `UPDATE ... WHERE` and check `rowcount`, instead of a `SELECT` then an `UPDATE` in Python?
   <details><summary>Answer key (tutor only)</summary>A SELECT then UPDATE leaves a gap where two bidders both read version 0. One conditional UPDATE decides the race inside the database: rowcount 1 is the winner, rowcount 0 is a loser. ADR-002.</details>
2. Why must the bid row and its outbox row commit in one transaction, and what does that still not guarantee?
   <details><summary>Answer key (tutor only)</summary>Both commit or neither does. It does not give exactly-once: a crash after publish and before the mark publishes again, so consumers dedupe by `event_id`. ADR-001.</details>
3. Why is no provider call made inside an open database transaction?
   <details><summary>Answer key (tutor only)</summary>A transaction holds locks and a connection while it waits on the network, and a timeout leaves the transaction in doubt. The order is reserved, the provider is called outside any transaction, then the order is marked paid. ADR-003.</details>
4. Why store money as integers in minor units, not floats?
   <details><summary>Answer key (tutor only)</summary>Binary floats cannot hold most decimal amounts exactly (0.1 + 0.2 is not 0.3), so increments drift. Integer paise are exact. Decimal is only needed when displaying.</details>

---

## Phase 0: Scaffold

Delivers settings, money helpers, the payments port, models, session, app factory and health. **Done when (PHASES.md P0):** `pytest` collects, `test_money.py` passes, the health test returns 200, and `load_settings({})` raises `ValueError`. The pytest gate is reached after Stage 2.1 (see harness setup).

### Stage 0.1: Settings, clock, money and the payments port

1. **Goal:** `load_settings`, `utc_now`, `require_positive_minor`, `minimum_next_bid`, and the payment `ChargeResult` and `PaymentProvider` exist. `load_settings({})` raises `ValueError`.
2. **Files:** `app/core/config.py`, `app/core/clock.py`, `app/core/money.py`, `app/adapters/payments.py` (the `ChargeResult` dataclass, the `PaymentProvider` Protocol, and the `StripeStylePayments` `__init__` only).
3. **Reference:** `code/app/core/config.py:13-40` (Settings, load_settings); `code/app/core/clock.py:8-9`; `code/app/core/money.py:6-20`; `code/app/adapters/payments.py:12-29` (ChargeResult, Protocol, stub `__init__`). The stub's `charge` (32-35) waits for Stage 6.2.
4. **Concepts to look up:** `pydantic.BaseModel`, `pydantic.Field(gt=0)`, `collections.abc.Mapping`, `str.strip`, `raise ... from exc`, `datetime.now(timezone.utc).replace(tzinfo=None)`, `typing.Protocol`, `isinstance(True, int)`.
5. **Concept questions before coding:**
   1. Why does `load_settings` take a `Mapping` argument instead of reading `os.environ` itself?
   2. Why must `require_positive_minor` check `bool` before `int`?
   3. What does `raise ValueError(...) from exc` keep that a bare `raise` loses?
   <details><summary>Answer key (tutor only)</summary>1. Tests pass `{}` and never touch the real environment. 2. `isinstance(True, int)` is True, so `True` would pass as amount 1. 3. The original exception is kept as `__cause__`, so the traceback shows both.</details>
6. **Pseudocode:**
   - `Settings`: database_url (required str); currency (default "INR"); min_bid_increment_minor (int, gt 0, default 100); rabbitmq_url, redis_url, payment_api_key (optional, default None).
   - `load_settings(env)`: read `DATABASE_URL`, strip it, and raise ValueError naming the variable (never its value) if empty.
   - Parse `MIN_BID_INCREMENT_MINOR`: empty means default. Otherwise `int()`, and on ValueError raise a ValueError saying "must be an integer", chained with `from exc`.
   - Blank optional values become None (`or None`).
   - `require_positive_minor`: reject bool, non-int, and values <= 0 with ValueError.
   - `minimum_next_bid(current, increment, has_bids)`: no bids returns current; with bids returns current + increment. Integers only.
   - `utc_now()`: aware UTC now with tzinfo dropped.
   - `StripeStylePayments.__init__(api_key)`: raise ValueError naming `PAYMENT_API_KEY` if missing.
7. **Learner writes:**
   - [ ] `Settings` class with the six fields.
   - [ ] `load_settings(env: Mapping[str, str]) -> Settings`.
   - [ ] `utc_now() -> datetime`.
   - [ ] `require_positive_minor(amount: int) -> int`.
   - [ ] `minimum_next_bid(current_minor, increment_minor, has_bids) -> int`.
   - [ ] `ChargeResult`, `PaymentProvider` Protocol, `StripeStylePayments.__init__`.
8. **Review checklist (tutor):**
   - The `load_settings` error names `DATABASE_URL` and never prints the value.
   - The int parse error is re-raised with `from exc` and says "must be an integer".
   - Blank optional values become `None`, not `""`.
   - `require_positive_minor` checks `bool` first, so `True` is rejected.
   - `minimum_next_bid` has no float and no division.
   - `utc_now` returns a naive datetime. An aware value raises TypeError later when compared with naive `ends_at`.
9. **Common mistakes:**
   - Reading `os.environ` inside `load_settings`, so a test passing `{}` sees the real environment. Spot: any `os.` in the function body.
   - No `.strip()`, so `"  "` passes the DATABASE_URL check. Spot: a whitespace-only input.
   - Forgetting `replace(tzinfo=None)` in `utc_now`. Spot: the return line.
10. **Verify:** from the learner folder:
    - `python -c "from app.core.config import load_settings; load_settings({})"`. Pass: the traceback ends in `ValueError: DATABASE_URL is not set`.
    - `python -c "from app.core.money import minimum_next_bid as m; assert m(100000, 10000, True) == 110000; print('money ok')"`. Pass: prints `money ok`.
    - Full `pytest tests/test_money.py -q` waits for Stage 2.1.
11. **Known reference issues:** `tests/test_money.py` imports `StripeStylePayments`, so `payments.py` must exist before any money test runs. None else.
12. **Recall questions after the stage:**
    1. What does `load_settings({})` raise, and why fail fast here?
    2. Why does `minimum_next_bid` return the starting price when there are no bids?
    3. Why are amounts integers in minor units?
    <details><summary>Answer points (tutor only)</summary>1. ValueError naming DATABASE_URL; no silent default, so a missing setting cannot start the service against the wrong database. 2. The first bid must reach the starting price; later bids need current plus one increment, the same rule as the SQL CASE in bidding. 3. Binary floats drift; integer paise are exact; Decimal is for display only.</details>
13. **Done when:** both `python -c` checks pass. The full `test_money.py` gate is checked after Stage 2.1.

### Stage 0.2: Models, session, app factory and health

1. **Goal:** the SQLAlchemy models create their tables in a SQLite file, and `create_app` returns a FastAPI app whose `GET /api/health` returns 200 `{"status": "ok"}`.
2. **Files:** `app/db/models.py`, `app/db/session.py`, `app/api/main.py` (`create_app` only), `app/api/routes.py` (health route only, for now).
3. **Reference:** `code/app/db/models.py:15-70` (Auction, Bid with the unique constraint at 35-36, OutboxEvent, Order); `code/app/db/session.py:18-52` (make_engine, the SQLite listeners at 31-44, make_session_factory, create_schema); `code/app/api/main.py:16-20`; `code/app/api/routes.py:24-26` (health).
4. **Concepts to look up:** `sqlalchemy.orm.DeclarativeBase`, `Mapped[...]`, `mapped_column`, `UniqueConstraint`, `Index`, `create_engine(connect_args=...)`, `sqlalchemy.event.listens_for`, `sessionmaker(expire_on_commit=False, autoflush=False)`, `FastAPI(title=...)`, `app.state`, `APIRouter(prefix=...)`, `fastapi.testclient.TestClient`.
5. **Concept questions before coding:**
   1. Why does `make_session_factory` set `expire_on_commit=False`?
   2. Why does SQLite need `BEGIN IMMEDIATE`, and what deadlock does it prevent?
   3. Which model holds the uniqueness guards for the race and for the charge?
   <details><summary>Answer key (tutor only)</summary>1. Services return ORM objects after the session closes. Expired attributes would need a lazy load on a closed session. 2. A read followed by a write can deadlock between two threads and fail with "database is locked" instead of a clean rowcount 0 (ADR-002). 3. `Bid` has unique (auction_id, version); `Order` has unique auction_id and unique idempotency_key.</details>
6. **Pseudocode:**
   - `Base(DeclarativeBase)`. Auction, Bid, OutboxEvent and Order use the column names exactly as the reference, because later stages query them by name.
   - Money columns are `Integer` (minor units). Nullable fields use `| None` in the annotation.
   - Bid: `__table_args__` holds `UniqueConstraint("auction_id", "version")`.
   - OutboxEvent: `id` is the event_id; `published_at` nullable; index on `published_at`.
   - Order: `auction_id` unique; `idempotency_key` unique.
   - `make_engine(url)`: if the URL starts with `sqlite`, pass `check_same_thread=False` and a busy timeout. Call `create_engine` with `pool_pre_ping=True`. For SQLite, install a "connect" listener that sets `isolation_level = None` and a "begin" listener that runs `BEGIN IMMEDIATE`.
   - `make_session_factory(engine)`: sessionmaker with `expire_on_commit=False` and `autoflush=False`.
   - `create_schema(engine)`: `Base.metadata.create_all(engine)`.
   - `create_app(container)`: FastAPI app; store the container on `app.state.container` (None is allowed until Stage 1.2); include the router.
   - Health: `GET /api/health` returns `{"status": "ok"}` with no auth dependency.
7. **Learner writes:**
   - [ ] `Base`, `Auction`, `Bid`, `OutboxEvent`, `Order` in `app/db/models.py`.
   - [ ] `make_engine`, `make_session_factory`, `create_schema` in `app/db/session.py`.
   - [ ] `create_app(container)` in `app/api/main.py`.
   - [ ] `router = APIRouter(prefix="/api")` and the health route in `app/api/routes.py`.
8. **Review checklist (tutor):**
   - Column names match what the services use: `highest_bidder_id`, `current_price_minor`, `published_at`, `idempotency_key`. Grep for each.
   - Money columns are `Integer`, never `Float` or `Numeric`.
   - `Bid` has the (auction_id, version) UniqueConstraint. `Order` has unique `auction_id` and unique `idempotency_key`.
   - The SQLite connect args and listeners run only when the URL starts with `sqlite`.
   - The `isolation_level = None` line is in the "connect" listener, not the "begin" listener.
   - The health route has no `Depends` for identity.
9. **Common mistakes:**
   - Declaring `winner_id: Mapped[str]` without `| None`, so the column is NOT NULL and closing a no-bid auction fails. Spot: the annotation on `winner_id`.
   - Using `DateTime(timezone=True)`. The app stores naive UTC. Spot: any `timezone=` argument.
   - Creating the engine without calling `create_schema`, so the first query reports "no such table". Spot: `create_schema` missing from the setup path.
10. **Verify:** from the learner folder:
    - `python -c "from app.db.session import make_engine, create_schema; create_schema(make_engine('sqlite:///check.db')); print('tables ok')"`. Pass: prints `tables ok`. Then delete `check.db`.
    - `python -c "from fastapi.testclient import TestClient; from app.api.main import create_app; print(TestClient(create_app(None)).get('/api/health').json())"`. Pass: prints `{'status': 'ok'}`.
11. **Known reference issues:** `code/tests/test_api.py::test_health_is_ok` cannot be collected by the reference, because `code/app/api/routes.py` imports the services, schemas and container at module load. The learner's health-only router avoids this until Stage 1.2 adds the rest. The PHASES "health returns 200" gate is therefore reached after Stage 5.3.
12. **Recall questions after the stage:**
    1. Which columns hold the minor-unit money values, and why not Decimal?
    2. What does the `Bid` unique constraint protect if the service code has a bug?
    3. Why is the health route public while the auction routes are not?
    <details><summary>Answer points (tutor only)</summary>1. `Integer` columns hold paise; Decimal is for display. 2. A second bid at the same version fails in the database even if the app wrongly sends it (defence in depth). 3. Health is an operations probe and carries no user data; the others need an identity.</details>
13. **Done when:** both verify commands pass.

### Phase 0 end

- **Evidence Ledger prompt:** ask the learner to list *Ran & Passed* (the two `python -c` checks), *Read statically* (the models against the services' column names), and *Untested* (the full `test_money.py` gate, which waits for Stage 2.1).
- **Four senior interview questions:**
  1. Why integer minor units and not Decimal in the money path? <details><summary>Hint</summary>Exact arithmetic; Decimal only at display; the same rule in the SQL CASE.</details>
  2. Why does `load_settings` fail fast instead of defaulting to SQLite? <details><summary>Hint</summary>A silent default starts the service against the wrong database; the failure should be loud and at startup.</details>
  3. Why is `expire_on_commit=False` the right choice for this service layer? <details><summary>Hint</summary>Services return ORM objects after the session closes; expired attributes would lazy-load on a closed session.</details>
  4. `create_all` runs at startup. How would you evolve this schema in production? <details><summary>Hint</summary>`create_all` never alters existing tables. Use a migration tool (Alembic) and a versioned schema on PostgreSQL.</details>

---

## Phase 1: Thin slice (create and read auctions)

Delivers create and read auctions, with the seller id taken from the header only. **Done when (PHASES.md P1):** create then get returns the same fields; a missing header returns 401; a body cannot set the seller.

### Stage 1.1: Auction service and schemas

1. **Goal:** `create_auction` and `get_auction` work at service level, and the request and response models exist.
2. **Files:** `app/services/errors.py` (DomainError and AuctionNotFound), `app/services/auctions.py`, `app/api/schemas.py` (CreateAuctionIn and AuctionOut).
3. **Reference:** `code/app/services/auctions.py:14-50`; `code/app/api/schemas.py:8-37` (CreateAuctionIn 8-20, validator 14-20, AuctionOut 23-37); `code/app/services/errors.py:6-7` and `18-19`.
4. **Concepts to look up:** `Session.flush()` (assigns the autoincrement id inside an open transaction), `session.begin()`, `pydantic.Field(min_length, max_length, gt)`, `pydantic.field_validator`, `ConfigDict(from_attributes=True)`, `model_validate(obj, from_attributes=True)`, `datetime.astimezone(timezone.utc)`.
5. **Concept questions before coding:**
   1. Why call `flush()` before returning `auction.id`?
   2. Why does `CreateAuctionIn` convert an aware `ends_at` to naive UTC?
   3. Why does `AuctionOut` need `from_attributes`?
   <details><summary>Answer key (tutor only)</summary>1. The INSERT runs and the id is assigned, while the transaction is still open. 2. The database stores naive UTC; comparing aware and naive datetimes raises TypeError. 3. The source is an ORM object, not a dict, so Pydantic must read attributes.</details>
6. **Pseudocode:**
   - `create_auction(session_factory, *, seller_id, title, starting_price_minor, increment_minor, ends_at, now) -> int`: validate both amounts with `require_positive_minor`. If `ends_at <= now`, raise ValueError before any database work.
   - Open a session and `session.begin()`. Add an `Auction` with status open, `current_price_minor = starting_price_minor`, version 0, highest bidder None. `flush()`, then return the id.
   - `get_auction(session_factory, auction_id)`: `session.get(Auction, id)`; None raises AuctionNotFound.
   - `CreateAuctionIn`: title 1 to 200 characters; starting price int gt 0; increment optional gt 0; `ends_at` datetime; validator converts aware to naive UTC and leaves naive unchanged.
   - `AuctionOut`: the twelve columns the reference returns, read from attributes.
7. **Learner writes:**
   - [ ] `DomainError(Exception)` and `AuctionNotFound(DomainError)`.
   - [ ] `create_auction(...) -> int`.
   - [ ] `get_auction(session_factory, auction_id) -> Auction`.
   - [ ] `CreateAuctionIn` with fields `title`, `starting_price_minor`, `increment_minor`, `ends_at`.
   - [ ] `AuctionOut` with twelve fields: id, title, seller_id, status, starting_price_minor, current_price_minor, min_increment_minor, highest_bidder_id, version, ends_at, winner_id, winning_amount_minor.
8. **Review checklist (tutor):**
   - `seller_id` is a function parameter. `CreateAuctionIn` has no seller field.
   - Both amounts are checked with `require_positive_minor` before any session opens.
   - `ends_at <= now` raises before a session opens.
   - The insert sets `current_price_minor` to the starting price and `version` to 0.
   - `get_auction` raises AuctionNotFound on None. It does not return None.
   - The validator converts only aware datetimes.
9. **Common mistakes:**
   - Adding `seller_id` to `CreateAuctionIn`, so the body can name the seller. Spot: any seller field in the schema.
   - Comparing an aware `ends_at` with naive `now`. Spot: the validator.
   - Forgetting `from_attributes=True`, so Pydantic rejects the ORM object. Spot: the `AuctionOut` config.
10. **Verify:** `python -c "from app.services.auctions import create_auction, get_auction; from app.api.schemas import CreateAuctionIn, AuctionOut; print('stage 1.1 imports ok')"`. Pass: prints the line. Behaviour is checked through HTTP in Stage 1.2.
11. **Known reference issues:** none for this stage.
12. **Recall questions after the stage:**
    1. Why does `create_auction` take `now` as a parameter?
    2. What prevents a body from choosing the seller?
    3. Why return an id from `create_auction` and not the ORM object?
    <details><summary>Answer points (tutor only)</summary>1. Time is injected, so tests control the clock and never sleep. 2. The seller is a function parameter from the authenticated identity; the schema has no such field. 3. The session closes after the function returns; a plain id is safe to use after the session is gone.</details>
13. **Done when:** the import check passes and the learner can explain where the seller id comes from.

### Stage 1.2: Identity, container and the auction routes

1. **Goal:** `POST /api/auctions` returns 201 and `GET /api/auctions/{id}` returns 200. A missing `X-User-Id` returns 401.
2. **Files:** `app/api/deps.py`, `app/container.py` (minimal: only `settings`, `session_factory`, `tracer`, `clock`), `app/api/routes.py` (add create, read, `_load`, `_auction_out`), `app/api/main.py` (`build_app`).
3. **Reference:** `code/app/api/deps.py:11-18`; `code/app/container.py:28-39` (Container, for the fields you keep), `51-53` and `54` (engine, session factory, tracer); `code/app/api/routes.py:29-54` (create and read) and `115-123` (`_load`, `_auction_out`); `code/app/api/main.py:23-25` (`build_app`). Skip `routes.py:48` (scheduler call) until Stage 5.2.
4. **Concepts to look up:** `fastapi.Header(default=None)`, `Depends`, `Request.app.state`, `HTTPException(status_code, detail)`, `APIRouter(prefix=...)`, `response_model`, `status_code=201`, `dataclasses.dataclass`.
5. **Concept questions before coding:**
   1. Why does the seller id come from a dependency and never from the body?
   2. What does `Depends(get_container)` give you that a module-level global would not?
   3. Why 401 for a missing header but 404 for an unknown auction?
   <details><summary>Answer key (tutor only)</summary>1. A body is client-controlled, so identity must come from the authenticated request (the Trip Buddy invariant). 2. Each app gets its own container, so tests can inject fakes via `create_app(container)`. 3. 401 means "who are you"; 404 means "no such resource".</details>
6. **Pseudocode:**
   - `get_current_user(x_user_id: str | None = Header(default=None))`: missing or blank raises 401 with a fixed message; otherwise return the stripped id.
   - `get_container(request)`: return `request.app.state.container`.
   - POST: take the `CreateAuctionIn` body and `user_id` from `Depends(get_current_user)`. Use `body.increment_minor` or the settings default. Call `create_auction` with `now=container.clock()`. Map ValueError to 422. Return `AuctionOut` with 201.
   - GET: `_load` the auction; AuctionNotFound becomes 404.
   - `build_app()`: `load_settings(os.environ)`, build the minimal container, then `create_app`.
7. **Learner writes:**
   - [ ] `get_current_user` and `get_container` in `app/api/deps.py`.
   - [ ] A `Container` dataclass with the four fields, and `build_container(settings, *, tracer=None, clock=utc_now)`.
   - [ ] `create` and `read` routes, plus `_load` and `_auction_out`.
   - [ ] `build_app()`.
8. **Review checklist (tutor):**
   - `create` takes the user from `Depends(get_current_user)`, never from `body`.
   - A ValueError from the service maps to 422, not 500.
   - Status codes: create 201, read 200.
   - The clock comes from the container, not `datetime.now()` in the route.
   - No scheduler call yet.
   - The minimal container builds without `PAYMENT_API_KEY`, because no provider is wired yet.
9. **Common mistakes:**
   - Reading the seller from the body or a default. Spot: a `seller` parameter in the route signature.
   - Naming the parameter `x-user-id`, which is not a valid identifier. Spot: the `Header` parameter name.
   - Calling `datetime.now()` in a route, which makes tests time-dependent. Spot: any `now()` in routes.
10. **Verify:** start the server from the learner folder: `DATABASE_URL=sqlite:///p1.db uvicorn app.api.main:build_app --factory`. Then:
    - `curl -s -X POST http://127.0.0.1:8000/api/auctions -H "X-User-Id: seller-fictional-ada" -H "Content-Type: application/json" -d '{"title":"Lamp (fictional)","starting_price_minor":100000,"ends_at":"2099-01-01T10:00:00"}'`. Pass: 201 with `version` 0 and `status` "open".
    - The same request with no `X-User-Id` header. Pass: 401.
    - The same body plus `"seller_id":"someone-else"`. Pass: `seller_id` is still `seller-fictional-ada`.
    - Stop the server and delete `p1.db`.
11. **Known reference issues:** `code/app/api/routes.py:48` calls the scheduler, which the minimal container does not have until Stage 5.2. `code/tests/test_api.py` cannot run until Stage 5.3 and the bid and checkout routes exist, because the reference imports the full chain.
12. **Recall questions after the stage:**
    1. Why is the 401 raised in a dependency and not inside the route body?
    2. What happens to the request if the body fails Pydantic validation and the header is missing?
    3. Why does the route call `container.clock()` instead of `datetime.now()`?
    <details><summary>Answer points (tutor only)</summary>1. The dependency runs first on every route that uses it, so the check cannot be forgotten in one handler. 2. FastAPI validates the body and dependencies together; the learner should check the actual result rather than guess. 3. The clock is injected, so tests and the worker use a controlled time.</details>
13. **Done when:** the three curl checks pass as described and the learner can say where the seller id comes from.

### Phase 1 end

- **Evidence Ledger prompt:** list *Ran & Passed* (the curl checks), *Read statically* (the route signatures against the identity rule), and *Untested* (`test_api.py`, which waits for Stage 5.3).
- **Four senior interview questions:**
  1. Why is the seller id taken from a header in this stand-in, and what would replace it? <details><summary>Hint</summary>Any caller can forge the header. Replace it with a verified token (Entra ID or a gateway) before real use (DESIGN section 8).</details>
  2. Why does `POST /api/auctions` have no idempotency key, and what does a retry do? <details><summary>Hint</summary>A retried POST creates a duplicate auction. Name the gap; a client-supplied key with a unique constraint closes it.</details>
  3. How would you test "auction ends in an hour" without sleeping? <details><summary>Hint</summary>Inject the clock. The conftest `make_auction` fixture passes `now` explicitly.</details>
  4. Why 201 for create and 200 for read? <details><summary>Hint</summary>201 means a new resource was created. Name the location header as a possible improvement.</details>

---

## Phase 2: Concurrent bids by compare-and-set

Delivers `place_bid` as one conditional UPDATE, a rowcount check, reason codes, and the bid endpoint. The harness ports are written here too, because conftest needs them. **Done when (PHASES.md P2):** `test_bidding_race.py` runs 200 rounds with 0 double winners; a double click gives `stale_version`; seller and after-end bids are rejected.

### Stage 2.1: The CAS write path and the harness ports

1. **Goal:** `place_bid` accepts a bid through one conditional UPDATE and returns version + 1. The tracer, broker and pub/sub in-memory ports exist, so pytest can collect.
2. **Files:** `app/services/bidding.py` (`BidResult`, `place_bid` without the outbox, `_compare_and_set`), `app/services/errors.py` (add `BidRejected`), `app/observability/tracing.py`, `app/adapters/broker.py` (Protocol and InMemoryBroker only), `app/adapters/pubsub.py` (Protocol and InMemoryPubSub only).
3. **Reference:** `code/app/services/bidding.py:24-28` (BidResult), `31-59` (place_bid up to the Bid insert; skip 60-72 until Stage 3.1), `81-104` (`_compare_and_set`); `code/app/services/errors.py:10-15` (BidRejected); `code/app/observability/tracing.py:13-27` (Tracer, NoopTracer, ListTracer start); `code/app/adapters/broker.py:9-29`; `code/app/adapters/pubsub.py:9-27`.
4. **Concepts to look up:** `sqlalchemy.update(Model).where(...).values(...)`, `sqlalchemy.case`, `.execution_options(synchronize_session=False)`, `Result.rowcount`, `Session.begin()`, `threading.Barrier`, `contextlib.nullcontext`, `contextlib.contextmanager`, `typing.Protocol`, `dataclasses.dataclass(frozen=True)`.
5. **Concept questions before coding:**
   1. Why is `rowcount == 1` the winner test, and not a SELECT before the UPDATE?
   2. In `SET version = version + 1`, which value does the right-hand side read?
   3. Why does the SQLite race test prove less than a PostgreSQL race?
   <details><summary>Answer key (tutor only)</summary>1. Exactly one UPDATE can match the predicate; the database decides and reports it. A SELECT would reopen the gap. 2. The old value, because SQL evaluates the SET expressions against the row before the update. 3. `BEGIN IMMEDIATE` serializes writers, so the row-lock path (blocked UPDATE re-checks its WHERE after commit) is never exercised (ADR-002).</details>
6. **Pseudocode:**
   - `place_bid(session_factory, tracer, *, auction_id, bidder_id, amount_minor, expected_version, now) -> BidResult`: call `require_positive_minor`; compute `new_version = expected_version + 1` in Python for the return value only.
   - Open a span named `bid.place` with `auction_id`.
   - Inside `session.begin()`, execute the CAS. `accepted = result.rowcount == 1`. If accepted, add one `Bid` row (auction_id, bidder_id, amount, version=new_version, created_at=now).
   - After the transaction, if not accepted, raise `BidRejected` with a placeholder reason "conflict". Stage 2.2 replaces the placeholder.
   - `_compare_and_set(...)`: `update(Auction)` where id matches, version == expected, status == "open", ends_at > now, seller_id != bidder, and `minimum <= amount`. `minimum` is a `case` on `highest_bidder_id IS NULL`: starting price for the first bid, current price plus increment otherwise. `.values(current_price_minor=amount, highest_bidder_id=bidder, version=Auction.version + 1)`.
   - `Tracer` Protocol with `span(name, **attributes)`. `NoopTracer.span` returns `nullcontext()`. `ListTracer` appends the name at entry, then yields.
   - Broker: `BrokerMessage` dataclass, `Broker` Protocol with keyword-only `publish`, `InMemoryBroker` with a `fail_next` hook that raises ConnectionError once.
   - PubSub: `PubSub` Protocol with `publish(*, channel, body)`, `InMemoryPubSub` with `published` list and `subscribe`.
7. **Learner writes:**
   - [ ] `BidResult` (frozen dataclass).
   - [ ] `_compare_and_set(...) -> Update`.
   - [ ] `place_bid(...)` without the outbox call.
   - [ ] `BidRejected(reason)` and `DomainError` in `errors.py`.
   - [ ] `Tracer`, `NoopTracer`, `ListTracer` in `tracing.py`.
   - [ ] `BrokerMessage`, `Broker`, `InMemoryBroker`.
   - [ ] `PubSub`, `InMemoryPubSub`.
8. **Review checklist (tutor):**
   - The WHERE clause has all six predicates: id, version, status, ends_at, seller, minimum.
   - The SET clause uses `Auction.version + 1` on the SQL side, not a Python value.
   - Only `rowcount == 1` counts as accepted.
   - The minimum CASE matches `minimum_next_bid` (starting price for the first bid, current plus increment after).
   - `synchronize_session=False` is set.
   - `ListTracer` records the name before yielding. `NoopTracer` returns `nullcontext()`.
9. **Common mistakes:**
   - Reading `auction.version` in Python, then updating. Two bidders both read 0. Spot: any SELECT before the UPDATE in `place_bid`.
   - `.values(version=expected_version + 1)` in Python. Two bidders can write the same version. Spot: a Python int in `values`.
   - Moving the seller check out of the WHERE into Python only. Spot: the predicate list.
10. **Verify:**
    - `python -c "from app.services.bidding import place_bid; from app.observability.tracing import ListTracer; from app.adapters.broker import InMemoryBroker; from app.adapters.pubsub import InMemoryPubSub; print('ports ok')"`. Pass: prints `ports ok`.
    - `pytest tests/test_money.py -q`. Pass: all money tests pass. This is the first pytest gate.
    - Race tests may fail with reason `conflict` until Stage 2.2. That is expected.
11. **Known reference issues:**
    - The SQLite race is weaker than PostgreSQL. `BEGIN IMMEDIATE` means the writers never overlap, so the offline race proves the WHERE clause and rowcount logic only. Teach this now, not in Phase 8 (`docs/DESIGN.md` section 10; `code/tests/test_bidding_race.py:7-10`).
    - ADR-002 open item is stale. `docs/adr/ADR-002-optimistic-cas-vs-select-for-update.md` exists. DESIGN section 12 item 11 and the index open list say it is unconfirmed.
    - `code/app/services/bidding.py:41` raises ValueError for a non-positive amount, not a domain error. The API schema (`gt=0`) prevents it from reaching the route, so only direct callers see it.
12. **Recall questions after the stage:**
    1. Why does `_compare_and_set` run inside `session.begin()` and not a separate call?
    2. What does `Auction.version + 1` evaluate to if the row's version is 4 at commit time?
    3. Why is `InMemoryBroker.fail_next` a one-shot flag?
    <details><summary>Answer points (tutor only)</summary>1. The UPDATE and the later Bid insert must commit together; the transaction is the unit. 2. 5, read from the row the UPDATE matched. 3. It simulates one outage, so the next tick or retry can succeed and the test can show recovery.</details>
13. **Done when:** `test_money.py` passes and the port import check prints `ports ok`.

### Stage 2.2: Rejection reasons and the bid endpoint

1. **Goal:** a rejected bid returns one reason code from DESIGN section 6. `POST /api/auctions/{id}/bids` returns 201 on success and the mapped 403, 404 or 409 otherwise.
2. **Files:** `app/services/bidding.py` (`_explain_rejection`, and the real raise in `place_bid`), `app/api/schemas.py` (`BidIn`, `BidOut`), `app/api/routes.py` (the bid route, `BID_REASON_STATUS`, `DEFAULT_BID_REJECTION_STATUS`).
3. **Reference:** `code/app/services/bidding.py:73-77` and `107-135`; `code/app/api/schemas.py:40-48`; `code/app/api/routes.py:20-21` and `57-81`.
4. **Concepts to look up:** `HTTPException(detail={...})`, `dict.get(key, default)`, `Field(ge=0)`, a fresh session for a read after a failed transaction.
5. **Concept questions before coding:**
   1. Why does `_explain_rejection` open a new session instead of reusing the failed one?
   2. Why is the seller check first in `_explain_rejection`?
   3. Why does the server never place a bid for the user when the version is stale?
   <details><summary>Answer key (tutor only)</summary>1. The decision was already made by the CAS; the read only names the reason, from a fresh snapshot. 2. An own-auction bid is a 403 even when the version is also stale, so the order decides which reason the user sees. 3. A bid is user intent; the client must re-read and bid again (ADR-002, "no automatic retry").</details>
6. **Pseudocode:**
   - `_explain_rejection(session_factory, auction_id, bidder_id, expected_version, amount_minor, now) -> str`: open a new session and `get` the auction. Checks in order: missing returns "not_found"; seller returns "own_auction"; status not open returns "auction_closed"; `ends_at <= now` returns "auction_ended"; version differs returns "stale_version"; amount below `minimum_next_bid` returns "below_minimum"; otherwise "conflict".
   - In `place_bid`, replace the placeholder with: `raise BidRejected(_explain_rejection(...))` after the transaction.
   - `BidIn`: `amount_minor` gt 0; `expected_version` ge 0. `BidOut`: auction_id, version, amount_minor.
   - Route: call `place_bid` with the bidder from `Depends(get_current_user)`. Catch `BidRejected`; status is `BID_REASON_STATUS.get(reason, 409)`; raise `HTTPException(status, detail={"reason": reason})`.
7. **Learner writes:**
   - [ ] `_explain_rejection` with the six checks in order.
   - [ ] `BidIn` and `BidOut`.
   - [ ] `BID_REASON_STATUS` with not_found 404 and own_auction 403; default 409.
   - [ ] The `bid` route.
8. **Review checklist (tutor):**
   - The reason order matches DESIGN section 6 and the ADR-002 list.
   - `_explain_rejection` opens its own session.
   - The route catches only `BidRejected`. Other exceptions are not swallowed.
   - The bidder comes from the dependency. `BidIn` has no bidder field.
   - Accepted bids return 201.
9. **Common mistakes:**
   - Returning "conflict" for every failure, so `stale_version` never shows. Spot: `_explain_rejection` returns early before the version check.
   - `except Exception` in the route, which hides database errors as 409. Spot: the except clause.
   - No `ge=0` on `expected_version`, so a negative version reaches SQL. Spot: `BidIn`.
10. **Verify:**
    - `pytest tests/test_bidding_race.py -q`. Pass: the 200-round race and the double-click, end, seller, not-found and minimum tests all pass. The race may take tens of seconds.
    - The API bid flow in `tests/test_api.py` waits for Stage 5.3.
11. **Known reference issues:** `test_minimum_boundary_is_exact` checks that the SQL minimum and `minimum_next_bid` agree (`code/app/core/money.py:15-16`). If you change one, change the other and rerun this test.
12. **Recall questions after the stage:**
    1. Which HTTP status does a stale bid get, and why not 412?
    2. Why does `not_found` map to 404 but `below_minimum` to 409?
    3. What does the client do after `stale_version`?
    <details><summary>Answer points (tutor only)</summary>1. 409 Conflict: the state changed under the request. The client re-reads the auction and bids again. 2. 404 is about the resource; below_minimum is a valid request against the current state. 3. Re-read the auction, take the new version, and bid again if still wanted.</details>
13. **Done when:** the race test passes all 200 rounds with 0 double winners, and the double-click test returns `stale_version`.

### Phase 2 end

- **Evidence Ledger prompt:** list *Ran & Passed* (`test_bidding_race.py`, `test_money.py`), *Read statically* (the reason order), and *Untested* (the PostgreSQL row-lock path, which Phase 8 covers).
- **Four senior interview questions** (DESIGN section 13 is reserved for Phase 8; these are specific to this phase):
  1. Why CAS instead of `SELECT ... FOR UPDATE` here? <details><summary>Hint</summary>CAS holds no lock across the app and fails fast. FOR UPDATE is the production option under hot contention (ADR-002 table).</details>
  2. What does `BEGIN IMMEDIATE` hide from your race test? <details><summary>Hint</summary>The PostgreSQL row-lock recheck. A blocked UPDATE re-evaluates its WHERE after the other transaction commits.</details>
  3. What breaks if the SQL minimum and the Python minimum drift? <details><summary>Hint</summary>The reason code lies (`below_minimum` vs `conflict`), and the boundary test is the only guard.</details>
  4. Should the server retry a stale bid automatically? <details><summary>Hint</summary>No. A bid is user intent; the user did not see the new state (ADR-002).</details>

---

## Phase 3: Outbox in the same transaction

Delivers the outbox helper, a bid row and an outbox row in one transaction, and a proof that a failure rolls both back. **Done when (PHASES.md P3):** an injected outbox failure leaves 0 bids, an unchanged version and 0 outbox rows; a success leaves 1 bid and 1 event.

### Stage 3.1: The outbox helper and the atomic bid

1. **Goal:** an accepted bid writes the `bids` row, the auction update and one `bid.placed` outbox row in one transaction.
2. **Files:** `app/services/outbox.py` (new), `app/services/bidding.py` (the outbox call inside `if accepted:`).
3. **Reference:** `code/app/services/outbox.py:14-33`; `code/app/services/bidding.py:60-72`; `docs/adr/ADR-001-transactional-outbox.md:14-20` (the decision).
4. **Concepts to look up:** `json.dumps(..., sort_keys=True)`, `Session.add` without commit, `session.begin()` commit or rollback, naive UTC datetimes.
5. **Concept questions before coding:**
   1. Why does `add_outbox_event` call `session.add` and not `commit`?
   2. Why `sort_keys=True` in the payload?
   3. What does "publish after commit" lose in a crash? (ADR-001 alternatives.)
   <details><summary>Answer key (tutor only)</summary>1. It joins the caller's transaction, so it commits or rolls back with the state change. 2. A stable, deterministic JSON text for the same content. 3. A crash after commit and before publish loses the event for good.</details>
6. **Pseudocode:**
   - `add_outbox_event(session, *, aggregate_type, aggregate_id, event_type, payload: dict, now) -> OutboxEvent`: serialize `payload` with `json.dumps(sort_keys=True)`; build `OutboxEvent` with `published_at=None`; `session.add`; return it.
   - In `place_bid`, after the Bid add and still inside `if accepted:`, call `add_outbox_event` with aggregate_type "auction", aggregate_id `str(auction_id)`, event_type "bid.placed", and payload keys auction_id, bidder_id, amount_minor, version.
7. **Learner writes:**
   - [ ] `add_outbox_event(...)` in `app/services/outbox.py`.
   - [ ] The call in `place_bid` with the four payload keys.
8. **Review checklist (tutor):**
   - The outbox call is inside `session.begin()` and inside `if accepted:`.
   - `add_outbox_event` never commits.
   - Payload keys match DESIGN section 6 exactly.
   - `aggregate_id` is `str(auction_id)`.
   - `event_type` is exactly "bid.placed" (the relay uses it as the routing key).
   - Rejected bids write no outbox row.
9. **Common mistakes:**
   - Writing the outbox row in a new session after the bid commits. That is the bug ADR-001 rejects. Spot: `session_factory()` inside the outbox helper.
   - Passing `aggregate_id=auction_id` (an int) into a String column. Spot: the call site.
   - Passing a dict into the Text column without `json.dumps`. Spot: the `payload=` line.
10. **Verify:** `pytest tests/test_outbox_atomic.py::test_bid_and_outbox_row_commit_together -q`. Pass: 1 pass.
11. **Known reference issues:** none for this stage.
12. **Recall questions after the stage:**
    1. Which transaction does the outbox row belong to, and why does that matter?
    2. What is in the envelope the relay will later send? (Hint: `event_type`, `aggregate_type`, `aggregate_id`, `data`.)
    3. Why is `published_at` nullable?
    <details><summary>Answer points (tutor only)</summary>1. The same transaction as the state change, so both commit or neither does. 2. event_id, event_type, aggregate_type, aggregate_id, decoded data. 3. NULL means unpublished; the relay selects rows with NULL, in id order.</details>
13. **Done when:** the commit test passes.

### Stage 3.2: Prove the rollback (write the test yourself)

1. **Goal:** a failing outbox insert rolls back the bid, the version and the event. A rejected bid writes no event. The learner writes both tests.
2. **Files:** `tests/test_outbox_atomic.py` in the learner folder (the learner writes the two new tests, and may compare with the reference after trying).
3. **Reference:** `code/tests/test_outbox_atomic.py:38-54` (failure injection) and `57-64` (rejected bid writes no outbox row); `code/tests/conftest.py:26-89` (fixtures `session_factory`, `make_auction`, `tracer`).
4. **Concepts to look up:** `pytest.raises`, `monkeypatch.setattr("module.name", fn)` (patch where the name is used), `tests/helpers.py` (`auction_row`, `bid_count`, `outbox_count`).
5. **Concept questions before coding:**
   1. Why patch `app.services.bidding.add_outbox_event` and not `app.services.outbox.add_outbox_event`?
   2. Why assert `version == 0` after the failure, when the CAS already ran?
   3. Why assert zero outbox rows after a rejected bid?
   <details><summary>Answer key (tutor only)</summary>1. `bidding.py` binds the name at import, so only the bidding module's reference is replaced. 2. The CAS ran inside the same transaction; the rollback must undo it. 3. The outbox must follow only accepted state changes.</details>
6. **Pseudocode:**
   - Test 1: make an auction; monkeypatch the bidding module's outbox helper to raise RuntimeError; `pytest.raises(RuntimeError)` around `place_bid`.
   - Then assert: auction version 0, current price is the starting price, no highest bidder, `bid_count` 0, `outbox_count` 0.
   - Test 2: one accepted bid, then a stale second bid inside `pytest.raises(BidRejected)`. Assert the `bid.placed` outbox count is still 1.
7. **Learner writes:**
   - [ ] `test_outbox_failure_rolls_back_bid`.
   - [ ] `test_rejected_bid_writes_no_outbox_row`.
8. **Review checklist (tutor):**
   - The monkeypatch target is the name as imported in `services/bidding.py`.
   - The test asserts all three: version, bid count, outbox count.
   - The test uses the conftest fixtures, not its own engine.
   - `pytest.raises` wraps the call, so a test that never raises fails.
   - No sleep, no randomness.
9. **Common mistakes:**
   - Patching the wrong module path. The real function runs and the test passes for the wrong reason. Spot: a test that never reaches `pytest.raises`.
   - Asserting `version == 1` instead of the rollback value. Spot: the assertion value.
   - Creating a second engine in the test file, which changes the SQLite lock state. Spot: `make_engine` in the test file.
10. **Verify:** `pytest tests/test_outbox_atomic.py -q`. Pass: all three tests pass.
11. **Known reference issues:** a crash between publish and mark cannot be tested offline (`docs/adr/ADR-001-transactional-outbox.md:38`). It is covered by the at-least-once rule and reasoning (Stage 4.1).
12. **Recall questions after the stage:**
    1. Why does the test check version, not only the bid count?
    2. What would a passing test that never raises prove, and why is `pytest.raises` required?
    3. Which module would you patch to simulate a broker outage instead? (Answer: none here; the relay is Phase 4.)
    <details><summary>Answer points (tutor only)</summary>1. The version proves the UPDATE was rolled back, not only the insert. 2. It proves nothing; `pytest.raises` makes the test fail when the expected error does not happen. 3. Phase 4 uses `InMemoryBroker.fail_next`, not a monkeypatch.</details>
13. **Done when:** all three tests in `test_outbox_atomic.py` pass.

### Phase 3 end

- **Evidence Ledger prompt:** list *Ran & Passed* (`test_outbox_atomic.py`), *Read statically* (the call sits inside the transaction), and *Untested* (crash after publish).
- **Four senior interview questions:**
  1. What exactly does the outbox guarantee, and what does it not? <details><summary>Hint</summary>Atomic write of state and event; not exactly-once delivery. Consumers dedupe by event_id (ADR-001).</details>
  2. Why not publish to the broker inside the transaction? <details><summary>Hint</summary>The broker is outside the database transaction, so commit and publish can still diverge.</details>
  3. What happens to the outbox table over a year of bids? <details><summary>Hint</summary>It grows. The index on `published_at` helps the relay query; plan a cleanup of published rows.</details>
  4. What breaks if someone adds a second write outside this transaction? <details><summary>Hint</summary>The state and the event can diverge after a crash. Name the invariant: all writes that need an event share one transaction.</details>

---

## Phase 4: Relay and adapters

Delivers the relay that publishes unpublished rows to the broker and pub/sub, then marks them, plus the real-adapter stubs. **Done when (PHASES.md P4):** 5 events publish once and a second run publishes 0; a broker failure leaves rows unpublished; each event reaches pub/sub once.

### Stage 4.1: The relay

1. **Goal:** `OutboxRelay.run_once(now)` publishes unpublished rows in id order, then marks each one.
2. **Files:** `app/services/relay.py`.
3. **Reference:** `code/app/services/relay.py:22-36` (class and constructor), `38-53` (`run_once`), `55-63` (`_load_batch`), `65-72` (`_mark_published`), `75-82` (`_envelope`).
4. **Concepts to look up:** `select(...).where(...).order_by(...).limit(...)`, `session.scalars(...).all()`, `update(...).where(published_at.is_(None))`, `json.loads`, at-least-once delivery.
5. **Concept questions before coding:**
   1. Why read the batch in one session and publish after that session closes?
   2. Why `WHERE published_at IS NULL` on the mark?
   3. In a crash between publish and mark, what happens on the next run?
   <details><summary>Answer key (tutor only)</summary>1. No database transaction is open during broker I/O, so no lock is held across the network. 2. The mark is idempotent: a second mark on a published row changes nothing. 3. The row is published again; consumers dedupe by event_id (at-least-once).</details>
6. **Pseudocode:**
   - `run_once(now)`: open a span `outbox.relay`. Load up to `batch_size` rows with `published_at` NULL, ordered by id, inside a short session that closes.
   - Build envelopes: event_id, event_type, aggregate_type, aggregate_id, and `data` decoded from the JSON payload.
   - For each envelope: `broker.publish(routing_key=event_type, message_id=str(event_id), body=envelope)`; then `pubsub.publish(channel=f"{aggregate_type}.{aggregate_id}", body=envelope)`; then mark that row published in its own short session.
   - Return the number published.
7. **Learner writes:**
   - [ ] `OutboxRelay.__init__(session_factory, broker, pubsub, tracer, *, batch_size=50)`.
   - [ ] `run_once`, `_load_batch`, `_mark_published`, `_envelope`.
8. **Review checklist (tutor):**
   - The batch session closes before any publish call.
   - Publish happens before the mark. A broker failure leaves the row unmarked.
   - The mark uses `published_at IS NULL` in its WHERE.
   - The channel is `auction.<id>` (the test checks `f"auction.{auction_id}"`).
   - `data` is decoded JSON, not the raw string.
   - The broker exception is not swallowed.
9. **Common mistakes:**
   - Marking all rows before publishing. A broker outage then loses events. Spot: a bulk UPDATE above the loop.
   - Publishing inside the open read session. Spot: a publish call inside `with self._session_factory()`.
   - No `order_by(OutboxEvent.id)`. Spot: the select statement.
10. **Verify:** `pytest tests/test_relay.py::test_relay_publishes_each_event_once_and_is_idempotent -q`. Pass: 1 pass.
11. **Known reference issues:** a crash between publish and mark publishes the row again on the next run. This is by design (at-least-once), and no offline test covers it (`docs/adr/ADR-001-transactional-outbox.md:38`). Two relay replicas can read the same rows; the fix is `SELECT ... FOR UPDATE SKIP LOCKED` on PostgreSQL (`docs/DESIGN.md` section 12 item 5).
12. **Recall questions after the stage:**
    1. Why is `batch_size` a constructor argument?
    2. What does the consumer need to dedupe on?
    3. What is the routing key for a `bid.placed` row?
    <details><summary>Answer points (tutor only)</summary>1. Tests and operators can tune throughput; the default 50 bounds each run. 2. event_id (the outbox primary key). 3. The event_type, `bid.placed`.</details>
13. **Done when:** the relay idempotency test passes.

### Stage 4.2: Real-adapter stubs with fail-fast config

1. **Goal:** `RabbitMQBroker` and `RedisPubSub` exist. Each fails fast when its URL is missing and raises NotImplementedError on use. The Phase 5 seam is in place.
2. **Files:** `app/adapters/broker.py` (add `RabbitMQBroker`), `app/adapters/pubsub.py` (add `RedisPubSub`).
3. **Reference:** `code/app/adapters/broker.py:32-41`; `code/app/adapters/pubsub.py:30-39`; `code/app/core/config.py:17-18` (`rabbitmq_url`, `redis_url`).
4. **Concepts to look up:** `typing.Protocol` (structural typing, no inheritance), keyword-only parameters (`*`), fail fast in `__init__`, `NotImplementedError`.
5. **Concept questions before coding:**
   1. Why is `Broker` a Protocol and not an abstract base class?
   2. Why check the URL in `__init__` and not at the first publish?
   3. What is the difference between a stub and a fake?
   <details><summary>Answer key (tutor only)</summary>1. `InMemoryBroker` matches the shape without inheriting, so any object with the right `publish` signature fits. 2. Startup failure is loud and early (the config rule). 3. A fake works and records calls; a stub is an honest placeholder that raises.</details>
6. **Pseudocode:**
   - `RabbitMQBroker.__init__(url)`: raise ValueError naming `RABBITMQ_URL` if missing; store the URL.
   - `publish(*, routing_key, message_id, body)`: raise NotImplementedError pointing at Phase 5.
   - `RedisPubSub` has the same shape with `REDIS_URL` and `publish(*, channel, body)`.
7. **Learner writes:**
   - [ ] `RabbitMQBroker` in `app/adapters/broker.py`.
   - [ ] `RedisPubSub` in `app/adapters/pubsub.py`.
8. **Review checklist (tutor):**
   - Constructors raise ValueError that names the variable, not the value.
   - Both `publish` methods use keyword-only parameters that match the Protocol.
   - `InMemoryBroker.fail_next` resets after one failure.
   - Nothing imports `pika` or `redis` at module top (both are commented out in requirements).
9. **Common mistakes:**
   - Dropping the `*` so `publish` takes positional arguments. Relay calls use keywords and will break. Spot: the signature.
   - A stub that returns None silently. It hides an unimplemented path. Spot: `publish` without `raise`.
   - Importing `pika` at module top, so offline tests fail on a machine without it. Spot: top-level imports.
10. **Verify:** `pytest tests/test_relay.py -q`. Pass: all three relay tests pass, including the broker outage test. Then `python -c "from app.adapters.broker import RabbitMQBroker; RabbitMQBroker(None)"`. Pass: ValueError names `RABBITMQ_URL`.
11. **Known reference issues:** broker, pub/sub and payment are in-memory or stubs until Phase 5 (`code/README.md` "Not built or not tested"). The index open list says no broker is connected. Relay tests use in-memory only.
12. **Recall questions after the stage:**
    1. Why do the relay tests still pass with the stubs in place?
    2. Where in the code is the broker outage simulated?
    3. What is the one-line change needed to make the relay tolerant of a RabbitMQ outage?
    <details><summary>Answer points (tutor only)</summary>1. They use `InMemoryBroker`; the stubs are only constructed, not used. 2. `InMemoryBroker.fail_next` raises ConnectionError on the next publish. 3. None in one line: the relay already stops and leaves rows unpublished (the exception propagates to the worker tick). Name that as the design, not a patch.</details>
13. **Done when:** `test_relay.py` passes all three tests and the ValueError check prints.

### Phase 4 end

- **Evidence Ledger prompt:** list *Ran & Passed* (`test_relay.py`), *Read statically* (the stubs), and *Untested* (real RabbitMQ and Redis, which Phase 5 covers, and crash-after-publish).
- **Four senior interview questions:**
  1. How does a consumer dedupe at-least-once events? <details><summary>Hint</summary>A processed-events table keyed by event_id, written in the consumer's own transaction.</details>
  2. What breaks with two relay replicas, and how do you fix it? <details><summary>Hint</summary>Both read the same unpublished rows. Use `SELECT ... FOR UPDATE SKIP LOCKED` on PostgreSQL.</details>
  3. Why mark after publish and not before? <details><summary>Hint</summary>Marking first loses the event if the broker fails. The duplicate on crash is the cheaper failure.</details>
  4. Why use Protocols for the adapters? <details><summary>Hint</summary>Tests inject in-memory versions; the core does not depend on the SDK.</details>

---

## Phase 5: Idempotent close via scheduler

Delivers the idempotent close, the due-auction sweep, the scheduler port, the worker tick loop, and the full container. **Done when (PHASES.md P5):** 3 close calls give 1 `auction.closed` event; a close before end is refused; `run_due` closes each due auction once; one worker tick closes and publishes; a failed tick does not stop the loop.

### Stage 5.1: Idempotent close

1. **Goal:** `close_auction` closes an ended open auction once, writes one `auction.closed` event, and returns `closed_now=True` only for the call that changed state.
2. **Files:** `app/services/closing.py` (`CloseResult`, `close_auction`, `_explain_no_change`), `app/services/errors.py` (add `CloseTooEarly`).
3. **Reference:** `code/app/services/closing.py:22-27` (CloseResult), `30-74` (close_auction), `102-116` (`_explain_no_change`); `code/app/services/errors.py:22-23`.
4. **Concepts to look up:** conditional UPDATE with `status == "open"`, `rowcount`, SQL SET reading the old column values, `session.get(..., populate_existing=True)`, `dataclass(frozen=True)`.
5. **Concept questions before coding:**
   1. Why is `WHERE status = 'open'` the idempotency guard?
   2. In `winner_id=Auction.highest_bidder_id`, which value is copied?
   3. Why should only the rowcount-1 caller write the event?
   <details><summary>Answer key (tutor only)</summary>1. Only one caller can change the status; the rowcount says which one. 2. The value before the update (SQL evaluates SET expressions against the old row). 3. Otherwise every concurrent or repeated close publishes a duplicate event.</details>
6. **Pseudocode:**
   - `close_auction(session_factory, tracer, auction_id, now)`: open span `auction.close`. In one transaction, run an UPDATE where id matches, status is "open", and `ends_at <= now`. Set status "closed", winner from the highest bidder, winning amount from the current price, and `closed_at = now`.
   - If rowcount is 1: reload with `populate_existing=True`; add an `auction.closed` outbox row (auction_id, winner_id, winning_amount_minor); return `CloseResult(closed_now=True, ...)`.
   - Otherwise return `_explain_no_change`: a missing auction raises AuctionNotFound; a closed one returns `closed_now=False` with the stored winner; an open one raises CloseTooEarly.
7. **Learner writes:**
   - [ ] `CloseResult` (frozen dataclass).
   - [ ] `close_auction(...)`.
   - [ ] `_explain_no_change(...)`.
   - [ ] `CloseTooEarly` in `errors.py`.
8. **Review checklist (tutor):**
   - The predicate has `status == "open"` and `ends_at <= now`.
   - The outbox row is written only inside `if result.rowcount == 1:`.
   - Repeat calls return the same stored winner.
   - The span name is `auction.close`.
   - **Check the no-bid case.** An auction with no bids must close with `winner_id` None and `winning_amount_minor` None. The reference does not do this (see Known issues). Make the learner's version correct.
9. **Common mistakes:**
   - Writing the event before checking rowcount. Spot: `add_outbox_event` outside the `if`.
   - Reading the auction before the UPDATE and returning that stale winner. Spot: a `get` above the UPDATE.
   - Copying `current_price_minor` into `winning_amount_minor` without checking for a bidder. Spot: the SET line for `winning_amount_minor`.
10. **Verify:** `python -c "from app.services.closing import close_auction; print('close ok')"`. Pass: prints `close ok`. `tests/test_closing.py` imports the scheduler at module top, so it collects only after Stage 5.2. Run it then.
11. **Known reference issues:** **Bug, read statically, not run.** `code/app/services/closing.py:48-49` sets `winning_amount_minor=Auction.current_price_minor` for every auction. For an auction with no bids, the current price is the starting price (`code/app/services/auctions.py:34`), so the closed row gets a winning amount with no winner. `code/tests/test_closing.py:46-51` asserts `winning_amount_minor is None` and fails on the reference. DESIGN section 6 says the amount "may be null". The reference "Review pass" says the checks found no mismatch, so it missed this. Fix it in the learner's version (for example, make the amount depend on whether `highest_bidder_id` is set). Do not copy the reference line.
12. **Recall questions after the stage:**
    1. What does `closed_now` mean, and who reads it?
    2. What is the state of an auction that closed with no bids?
    3. Why is the close call safe to retry after a crash?
    <details><summary>Answer points (tutor only)</summary>1. True only for the call that changed state; the sweep counts it. 2. status closed, winner None, winning amount None (the target after the fix). 3. A second call matches no open row and changes nothing.</details>
13. **Done when:** the import check prints, and after Stage 5.2 the three named tests and the no-bid test all pass.

### Stage 5.2: The due-auction sweep, the scheduler port and the worker tick

1. **Goal:** `close_due_auctions` closes every due auction. `InMemoryScheduler` runs and re-queues jobs. `run_tick` runs sweep, scheduler, relay in that order. `run_loop` keeps going after a failed tick.
2. **Files:** `app/services/closing.py` (`close_due_auctions`), `app/adapters/scheduler.py` (Scheduler Protocol, InMemoryScheduler), `app/worker.py` (`DEFAULT_INTERVAL_SECONDS`, `TickResult`, `run_tick`, `run_loop`).
3. **Reference:** `code/app/services/closing.py:77-99`; `code/app/adapters/scheduler.py:14-41`; `code/app/worker.py:26`, `29-33`, `36-42`, `45-65`.
4. **Concepts to look up:** `select(Auction.id).where(...).order_by(...)`, `session.scalars`, `threading.Event.wait(timeout)`, `logging` with `log.exception`, `dataclass(frozen=True)`, `typing.Protocol`.
5. **Concept questions before coding:**
   1. Why collect the due ids in one session and close each in its own transaction?
   2. Why does `run_loop` catch `Exception`, and what would catching only `ConnectionError` lose?
   3. Why does `run_loop` use `stop.wait(interval)` and not `time.sleep`?
   <details><summary>Answer key (tutor only)</summary>1. No nested write transaction; the SQLite lock is not held across the closes. 2. One database blip would kill the worker; unpublished rows stay in the outbox for the next tick. 3. `wait` returns immediately when the stop event is set, so SIGTERM is responsive.</details>
6. **Pseudocode:**
   - `close_due_auctions(session_factory, tracer, now) -> int`: in one session, select open auction ids with `ends_at <= now` ordered by id. Close each with `close_auction` and count the `closed_now` results.
   - `InMemoryScheduler.schedule_close(id, run_at)` appends a job. `run_due(now)` splits jobs into due (run_at <= now) and kept; runs `on_close(id, now)` for each due job; a failed job goes back into the list.
   - `run_tick(container)`: `now = container.clock()`; closed = sweep; scheduled = `scheduler.run_due(now)`; published = `relay.run_once(now)`; return `TickResult`.
   - `run_loop(container, stop, *, interval_seconds, max_ticks)`: while not stopped and under the cap: try `run_tick`; on Exception call `log.exception`; count the tick; `stop.wait(interval_seconds)`. Return the tick count.
7. **Learner writes:**
   - [ ] `close_due_auctions`.
   - [ ] `Scheduler` Protocol and `InMemoryScheduler`.
   - [ ] `TickResult`, `run_tick`, `run_loop`.
8. **Review checklist (tutor):**
   - The due ids are collected before any close runs, with no session open during a close.
   - `run_due` keeps jobs with run_at after now.
   - A failed `on_close` is re-queued, not dropped.
   - `run_loop` uses `stop.wait`, not `time.sleep`.
   - `run_tick` order is sweep, scheduler, relay, so the same tick relays the closes.
   - A set stop event makes `run_loop` return 0.
9. **Common mistakes:**
   - `time.sleep` in the loop, so SIGTERM waits a full interval. Spot: `sleep` anywhere in `worker.py`.
   - Dropping a failed job in `run_due`. Spot: the except branch has no re-append.
   - Catching only ConnectionError in `run_loop`. Spot: the except type.
10. **Verify:** `pytest tests/test_closing.py -q`. Pass: all closing tests pass, including the scheduler tests and the no-bid test (after your Stage 5.1 fix).
11. **Known reference issues:**
    - The in-memory scheduler forgets its jobs on restart. The sweep covers closes (`docs/DESIGN.md` section 12 item 9).
    - **Dead path in a live run (read statically):** `code/app/api/routes.py:48` schedules a close into the API process's scheduler. Nothing calls `run_due` on that scheduler. The worker has its own container with an empty scheduler (`code/app/worker.py:40`). So scheduled closes never fire. The sweep is the only close path that runs. The in-memory job list also grows in the API process. Decide with the learner: keep the port and document it as not used in production, or remove the call.
12. **Recall questions after the stage:**
    1. Which close path runs in a real deployment, and why?
    2. What does `run_due` return, and what do the tests check with it?
    3. Why is the tick order important?
    <details><summary>Answer points (tutor only)</summary>1. The sweep, because each worker process reads the database; scheduled jobs live in one process's memory. 2. The number of jobs that ran successfully; the test checks 1, then 0, then 1. 3. Closes come before the relay, so the events a tick creates are published in the same tick.</details>
13. **Done when:** `test_closing.py` passes in full.

### Stage 5.3: The worker entry point and the full container

1. **Goal:** `python -m app.worker --interval 1` starts, ticks, and stops cleanly on Ctrl+C. `build_container` wires every adapter with `is not None` injection defaults.
2. **Files:** `app/worker.py` (`main`, the `__main__` guard), `app/container.py` (full `Container` and `build_container`).
3. **Reference:** `code/app/worker.py:68-92` (main and guard); `code/app/container.py:1-25` (imports, including the relay and closing services), `28-39` (Container), `42-75` (build_container).
4. **Concepts to look up:** `argparse.ArgumentParser`, `logging.basicConfig`, `signal.signal(signal.SIGTERM, ...)`, `KeyboardInterrupt`, `os.environ`, `dataclass`, `is not None` defaults, `create_schema`.
5. **Concept questions before coding:**
   1. Why use `provider if provider is not None else ...` and not `provider or ...`?
   2. Why does the worker build the payment adapter when it never charges?
   3. Why does the SIGTERM handler set an event instead of raising?
   <details><summary>Answer key (tutor only)</summary>1. `or` would replace a valid but falsy injected object. 2. It builds the same container as the API (the reference's open issue; the fix is per-process adapters). 3. The loop stops cleanly between ticks, so no tick is cut in half.</details>
6. **Pseudocode:**
   - `main(argv)`: parse `--interval` (float, default 1.0). Reject values <= 0 with `parser.error` before building anything.
   - `logging.basicConfig(level=INFO)`; build the container from `load_settings(os.environ)`.
   - Create a `threading.Event`; register SIGTERM to set it.
   - `run_loop(container, stop, interval_seconds=...)` inside try. On KeyboardInterrupt, set the event. Log "worker stopped". Return 0.
   - `build_container(settings, *, provider, broker, pubsub, tracer, clock)`: `make_engine`, `create_schema`, session factory; resolve each optional dependency with `is not None`; define `on_close` over the session factory and resolved tracer; return the `Container` with the scheduler and relay wired.
7. **Learner writes:**
   - [ ] `main(argv: list[str] | None = None) -> int` and the `__main__` guard.
   - [ ] The full `Container` dataclass with all ten fields: settings, engine, session_factory, broker, pubsub, provider, scheduler, relay, tracer, clock.
   - [ ] `build_container(...)`.
8. **Review checklist (tutor):**
   - The Container has every field the API and worker read: `request.app.state.container`, `container.relay`, `container.scheduler`.
   - Injection uses `is not None`.
   - `on_close` uses the resolved tracer, not the raw argument.
   - Interval validation happens before the container is built.
   - `signal.signal` is installed before `run_loop` starts.
   - The guard is `raise SystemExit(main())`.
9. **Common mistakes:**
   - Building the container before parsing args, so a bad flag still needs the database. Spot: `build_container` above `parse_args`.
   - `provider or StripeStylePayments(...)`. Spot: the `or`.
   - Forgetting `create_schema`, so the first query fails. Spot: `build_container` without it.
10. **Verify:**
    - `pytest tests/test_worker.py -q`. Pass: all three worker tests pass, including one tick closing and publishing (`TickResult(closed=1, scheduled=0, published=2)`).
    - Live check: `DATABASE_URL=sqlite:///w.db PAYMENT_API_KEY=<placeholder> python -m app.worker --interval 1`. Pass: logs "worker started"; Ctrl+C logs "worker stopped". Use a placeholder key, never a real one. Delete `w.db` afterwards.
    - `pytest tests/test_closing.py -q` and `pytest tests/test_bidding_race.py -q` still pass.
11. **Known reference issues:**
    - The worker needs `PAYMENT_API_KEY` because it builds the same container (`code/README.md` open issues; `docs/DESIGN.md` section 12 item 8).
    - The worker's broker and pub/sub are in-memory until Phase 5 adapters are wired, so a separate worker process relays events that no consumer sees.
    - No test calls `main()`. `test_worker.py` calls `run_loop` directly.
12. **Recall questions after the stage:**
    1. What does `run_tick` return, and what does each field mean?
    2. Why does a bad `--interval` fail before the database is opened?
    3. What is the risk of building the payment adapter in the worker?
    <details><summary>Answer points (tutor only)</summary>1. TickResult: closed (sweep count), scheduled (jobs run), published (rows relayed). 2. Fail fast on input before any side effect. 3. The worker needs a payment key it never uses, which widens the blast radius of a leaked secret.</details>
13. **Done when:** `test_worker.py` passes and the live worker starts and stops cleanly.

### Phase 5 end

- **Evidence Ledger prompt:** list *Ran & Passed* (`test_closing.py`, `test_worker.py`), *Read statically* (the scheduler path in `routes.py:48`), and *Untested* (`main()` run as a process beyond the one live check, and real adapters).
- **Four senior interview questions:**
  1. Why is a conditional UPDATE a better close guard than a scheduler lock? <details><summary>Hint</summary>The guard is in the data, so it holds across any number of schedulers, restarts and retries.</details>
  2. What breaks if two schedulers run close at the same time? <details><summary>Hint</summary>Nothing, if only the rowcount-1 caller writes the event. Name the one thing that breaks it: writing before checking rowcount.</details>
  3. Why is the in-memory scheduler dead across processes, and what replaces it in production? <details><summary>Hint</summary>Its job list lives in one process. Use a durable scheduler (for example a cron-triggered sweep) or the database sweep alone.</details>
  4. Why does the worker loop catch broad exceptions, and what is the risk? <details><summary>Hint</summary>It keeps the worker alive through blips. The risk is hiding a permanent bug; log with the traceback and alert on repeated failures.</details>

---

## Phase 6: Checkout with an idempotency key

Delivers winner checkout with one order and one charge, and the provider port. **Done when (PHASES.md P6):** 3 checkouts give 1 charge; a lost-response retry still gives 1 charge; a non-winner gets 403; a provider failure keeps the order `pending`.

### Stage 6.1: Orders: reserve and mark paid

1. **Goal:** `reserve_order` creates or returns one pending order for the closed auction's winner. `mark_order_paid` moves it to paid and writes `order.paid` once.
2. **Files:** `app/services/orders.py`, `app/services/errors.py` (add `CheckoutDenied`).
3. **Reference:** `code/app/services/orders.py:22-29` (ReservedOrder), `32-48` (reserve_order), `51-72` (`_reserve_in`), `75-99` (mark_order_paid), `102-110` (`_as_reserved`); `code/app/services/errors.py:26-27`.
4. **Concepts to look up:** `sqlalchemy.exc.IntegrityError`, unique constraints as guards, `session.scalar(select(...))`, `session.flush()`, `update(...).where(status == "pending")`.
5. **Concept questions before coding:**
   1. Why does the IntegrityError path read back the row instead of retrying the insert?
   2. Why is the idempotency key derived from the auction id on the server?
   3. Why does `mark_order_paid` use `WHERE status = 'pending'`?
   <details><summary>Answer key (tutor only)</summary>1. Another request won the unique auction_id race; the winner's row is the answer. 2. The client cannot choose or change it, so it cannot create a second charge (ADR-003). 3. Only one caller marks paid, so the outbox event is written once.</details>
6. **Pseudocode:**
   - `reserve_order(session_factory, auction_id, user_id, currency, now) -> ReservedOrder`: try one transaction calling `_reserve_in`. On IntegrityError, open a new session, read the order for this auction, and return it; if none exists, re-raise.
   - `_reserve_in(...)`: load the auction; missing raises AuctionNotFound; not closed or winner not the user raises CheckoutDenied. Select an existing order; if none, add an `Order` (status pending, `idempotency_key = f"checkout-auction-{auction_id}"`, amount from `winning_amount_minor`, buyer from user_id); `flush()`; return `ReservedOrder`.
   - `mark_order_paid(session_factory, order_id, charge_id, now)`: one transaction; UPDATE where id matches and status is "pending", setting status "paid" and `provider_charge_id`. If rowcount is 1, add an `order.paid` outbox row (auction_id, order_id, amount_minor, provider_charge_id).
7. **Learner writes:**
   - [ ] `ReservedOrder` (frozen dataclass).
   - [ ] `reserve_order`, `_reserve_in`, `mark_order_paid`, `_as_reserved`.
   - [ ] `CheckoutDenied` in `errors.py`.
8. **Review checklist (tutor):**
   - The idempotency key comes only from the auction id, never from request data.
   - `_reserve_in` checks closed and winner before creating an order.
   - The IntegrityError branch re-raises if no row is found.
   - The outbox is written only when rowcount is 1.
   - No provider call in this file.
   - The amount comes from `winning_amount_minor`, not from the request.
9. **Common mistakes:**
   - Calling the provider inside the reserve transaction. Spot: a provider import in `orders.py`.
   - A random key (uuid4). Spot: the key construction.
   - Returning `order.id` before `flush()`, so it is None. Spot: `ReservedOrder(order_id=order.id)` before the flush.
10. **Verify:** `python -c "from app.services.orders import reserve_order, mark_order_paid; print('orders ok')"`. Pass: prints `orders ok`. Behaviour is checked in Stage 6.2.
11. **Known reference issues:** none in this file. The reference README says the orders split was a review-pass change with no behaviour change.
12. **Recall questions after the stage:**
    1. Which three things make the charge exactly-once?
    2. What does a `pending` order mean after a crash?
    3. Why is `ReservedOrder` a separate object from the ORM `Order`?
    <details><summary>Answer points (tutor only)</summary>1. The server-derived stable key, the unique auction_id on orders, and the stored pending row that retries reuse. 2. The charge may or may not have happened; a retry with the same key returns the original charge. 3. The service returns a plain value after the session closes, so no ORM object leaks out.</details>
13. **Done when:** the import check prints and the learner can name the three guards.

### Stage 6.2: The checkout flow and the provider charge

1. **Goal:** `checkout_winner` runs reserve, then charge with no open transaction, then mark paid. A repeat returns the stored result without calling the provider.
2. **Files:** `app/services/checkout.py`, `app/adapters/payments.py` (add `charge` to `StripeStylePayments`, keeping the NotImplementedError stub), `app/services/errors.py` (add `PaymentFailed`).
3. **Reference:** `code/app/services/checkout.py:23-29` (CheckoutResult), `32-62` (checkout_winner), `65-72` (`_result`); `code/app/adapters/payments.py:32-35` (stub charge); `code/app/services/errors.py:30-31`; `code/tests/fakes.py:15-49` (the fake provider's idempotency behaviour).
4. **Concepts to look up:** `typing.Protocol` with keyword-only parameters, `raise PaymentFailed(str(exc)) from exc`, `except Exception` at a provider boundary, `CheckoutResult` (frozen dataclass).
5. **Concept questions before coding:**
   1. Why must no database transaction be open during `provider.charge`?
   2. If the provider charges and then raises, what state is the order in, and what happens on retry?
   3. What does the `provider_called` flag prove in the tests?
   <details><summary>Answer key (tutor only)</summary>1. A transaction holds a connection and locks during a network call, and a timeout leaves it in doubt. 2. `pending`; the retry uses the same key, so the provider returns the same charge (`fakes.py:36-40`). 3. A repeat never reaches the provider (`calls` does not increase).</details>
6. **Pseudocode:**
   - `checkout_winner(session_factory, provider, tracer, *, auction_id, user_id, currency, now) -> CheckoutResult`: open span `checkout.winner`.
   - `reserved = reserve_order(...)`.
   - If `reserved.status == "paid"`, return the result with `provider_called=False`.
   - Otherwise call `provider.charge(amount_minor, currency, idempotency_key=reserved.idempotency_key, reference=f"auction-{auction_id}")`. On any exception, raise PaymentFailed from the original. The order stays pending.
   - Call `mark_order_paid(...)`; return the result with status "paid" and `provider_called=True`.
7. **Learner writes:**
   - [ ] `CheckoutResult`.
   - [ ] `checkout_winner(...)`.
   - [ ] `PaymentFailed` in `errors.py`.
   - [ ] `charge(self, *, amount_minor, currency, idempotency_key, reference) -> ChargeResult` on `StripeStylePayments`, still raising NotImplementedError.
8. **Review checklist (tutor):**
   - The provider call is outside any `session.begin()` block.
   - The key passed to the provider is `reserved.idempotency_key` (from the stored row).
   - Provider exceptions become PaymentFailed with `from exc`.
   - The paid early-return sets `provider_called=False`.
   - The `charge` signature matches `code/tests/fakes.py:28-30`.
9. **Common mistakes:**
   - A freshly generated key for the provider. Spot: the key argument.
   - Marking paid before charging. Spot: the order of calls.
   - Letting a provider exception escape unwrapped, so the route returns 500 instead of 502. Spot: no try around `charge`.
10. **Verify:** `pytest tests/test_checkout.py -q`. Pass: all checkout tests pass: repeated, key, lost response, provider failure, non-winner, before close, and concurrent.
11. **Known reference issues:** `StripeStylePayments.charge` raises NotImplementedError. The checkout route returns 502 for it, and that is expected until a real adapter exists. `code/README.md` says "until Phase 5", but PHASES.md puts the payment adapter in Phase 6. Note the mismatch and pick one with the learner.
12. **Recall questions after the stage:**
    1. Which test proves the charge is not repeated after the order is paid?
    2. What does the fake provider do when the same key arrives with a different amount?
    3. Why is the provider's key window (commonly 24 hours) a risk?
    <details><summary>Answer points (tutor only)</summary>1. `test_repeated_checkout_does_not_double_charge` (`provider.calls == 1`). 2. It raises ValueError (`fakes.py:37-38`), which a real provider also refuses. 3. A retry after the window can create a second charge; keep retries inside it (ADR-003).</details>
13. **Done when:** all tests in `test_checkout.py` pass.

### Stage 6.3: The checkout route and the winner-only API

1. **Goal:** `POST /api/auctions/{id}/checkout` returns 200 with an `OrderOut`. Unknown auction 404; non-winner 403; provider failure 502.
2. **Files:** `app/api/schemas.py` (`OrderOut`), `app/api/routes.py` (the checkout route).
3. **Reference:** `code/app/api/schemas.py:51-56`; `code/app/api/routes.py:84-112` (route) and the 502 mapping at line 105.
4. **Concepts to look up:** several `except` clauses mapped to HTTP status, `raise HTTPException(...) from exc`, `response_model=`.
5. **Concept questions before coding:**
   1. Why 403 for CheckoutDenied and 404 for AuctionNotFound?
   2. Why should the 502 body not include the provider's exception text?
   3. What does the route return when the order is already paid?
   <details><summary>Answer key (tutor only)</summary>1. 403 is an authorization failure on an existing resource; 404 says it does not exist. 2. Provider internals can leak; the client only needs "retry later". 3. 200 with `provider_called` false and the stored charge id.</details>
6. **Pseudocode:**
   - Route takes `auction_id` from the path, `user_id` from `Depends(get_current_user)`, and the container.
   - Call `checkout_winner` with the container's session factory, provider, tracer, `settings.currency`, and `container.clock()`.
   - Map AuctionNotFound to 404 "auction not found"; CheckoutDenied to 403 with `str(exc)`; PaymentFailed to 502 with a fixed "retry later" message.
   - Return `OrderOut` from the result.
7. **Learner writes:**
   - [ ] `OrderOut` with order_id, status, amount_minor, provider_charge_id, provider_called.
   - [ ] The `checkout` route with the three mappings.
8. **Review checklist (tutor):**
   - The user comes from the header, not the body.
   - Each of the three domain errors maps to one status.
   - The 502 detail does not include the provider's message.
   - The currency comes from settings, not the request.
   - No broad `except Exception` in the route.
9. **Common mistakes:**
   - No mapping for PaymentFailed, so the route returns 500. Spot: a missing except clause.
   - `detail=str(exc)` on the 502, which leaks provider text. Spot: the 502 detail.
   - Missing `response_model=OrderOut`, so extra fields can leak. Spot: the decorator.
10. **Verify:** `pytest tests/test_api.py::test_checkout_only_for_winner_and_charges_once -q`. Pass: 1 pass. This is the first API test that can run, because it needs the full import chain (Stages 1.2, 2.2, 3.1, 5.3, 6.3).
11. **Known reference issues:** `code/app/api/routes.py:105` maps every provider failure to 502. That is correct for now, but document it in the learner's README.
12. **Recall questions after the stage:**
    1. Why does a non-winner get 403 even though the auction is closed?
    2. Which status should a retry get after a successful checkout?
    3. Where does the currency come from?
    <details><summary>Answer points (tutor only)</summary>1. The user is not the winner: an authorization failure (`_reserve_in` check). 2. 200 with the same order and `provider_called` false. 3. Settings (`CURRENCY`, default INR), never the request.</details>
13. **Done when:** the API checkout test passes.

### Phase 6 end

- **Evidence Ledger prompt:** list *Ran & Passed* (`test_checkout.py`, the API checkout test), *Read statically* (the reserve, charge and mark order), and *Untested* (a real provider, which is not built).
- **Four senior interview questions:**
  1. Which three things make the charge exactly once? <details><summary>Hint</summary>Stable server-derived key; unique auction_id on orders; stored pending row that retries reuse.</details>
  2. Why no transaction during the provider call, and what if the provider times out after charging? <details><summary>Hint</summary>Holding a transaction blocks connections; the pending order plus the same key returns the original charge on retry.</details>
  3. What is the provider's idempotency window, and why does it matter? <details><summary>Hint</summary>Commonly 24 hours; a retry after the window can double-charge. Keep retries inside it and add reconciliation for old pending orders (ADR-003).</details>
  4. Why 502 for a provider failure and not 500? <details><summary>Hint</summary>502 says the upstream failed; 500 would blame this service's code, which is wrong.</details>

---

## Phase 7: Tracing and failure drills

Delivers spans on the four main paths and a traceable map from every DESIGN section 9 row to a test. **Done when (PHASES.md P7):** `ListTracer` records `bid.place`, `auction.close`, `checkout.winner` and `outbox.relay`; every DESIGN section 9 row has a test or a written reason it is not automated.

### Stage 7.1: Spans on every main path

1. **Goal:** the four span names are recorded, and a test asserts all four in one run.
2. **Files:** the span calls already exist in `app/services/bidding.py`, `closing.py`, `checkout.py`, `relay.py` (check them); learner writes `tests/test_tracing.py`.
3. **Reference:** `code/app/observability/tracing.py:13-33`; spans at `code/app/services/bidding.py:43`, `code/app/services/closing.py:36`, `code/app/services/checkout.py:42`, `code/app/services/relay.py:40`.
4. **Concepts to look up:** context managers around a block, `ListTracer.names`, `**attributes`, `contextlib.contextmanager`.
5. **Concept questions before coding:**
   1. Why does the core depend on a `Tracer` Protocol and not on OpenTelemetry?
   2. What does `ListTracer` record when the span body raises?
   3. Why should a span cover the whole operation, including its commit?
   <details><summary>Answer key (tutor only)</summary>1. The core stays free of the SDK; the no-op default is always safe (DESIGN section 4). 2. The name is recorded at entry, before yield, so it is recorded even when the body raises; the exception still propagates. 3. The span should measure what the caller waits for, including the commit.</details>
6. **Pseudocode:**
   - For each of the four services, confirm one `with tracer.span("<name>", ...)` wraps the main work.
   - Write one test: build a container with a `ListTracer`; place a bid; close the auction; run a checkout; run one relay pass; assert the four names are all in `tracer.names`.
7. **Learner writes:**
   - [ ] `tests/test_tracing.py` with one test named `test_main_paths_emit_spans`.
8. **Review checklist (tutor):**
   - Span names are exactly `bid.place`, `auction.close`, `checkout.winner`, `outbox.relay`.
   - Each span wraps the whole operation.
   - The test uses `ListTracer`, not a mock.
   - Attributes carry ids only, never payment data or charge ids.
   - The test asserts membership, not an exact list length.
9. **Common mistakes:**
   - A span name that does not match the one in the test. Spot: the string literal.
   - Asserting `len(tracer.names) == 4`, which breaks when a span is added. Spot: the assertion.
   - Putting the provider's charge id in a span attribute. Spot: attributes passed to `span`.
10. **Verify:** `pytest tests/test_tracing.py -q` and `pytest tests/test_api.py::test_bid_flow_and_reason_codes -q`. Pass: both pass. The API test asserts `bid.place` is recorded.
11. **Known reference issues:** `code/tests/test_api.py:76` asserts only `bid.place`. The other three span names are never checked, so the PHASES P7 gate is not met by the reference. The learner's test closes that gap.
12. **Recall questions after the stage:**
    1. Which span name covers the relay pass?
    2. Why does `NoopTracer.span` return `nullcontext()`?
    3. What is the risk of an attribute with a bidder's real name?
    <details><summary>Answer points (tutor only)</summary>1. `outbox.relay`. 2. It is a context manager that does nothing, so the core runs unchanged with no tracing backend. 3. Personal data leaks into the trace backend; attributes should carry ids only.</details>
13. **Done when:** `test_tracing.py` passes.

### Stage 7.2: The failure-drill map, with a real restart test

1. **Goal:** every row in DESIGN section 9 has a test name that exists in the learner's tests, or a written reason it is not automated. The restart row gets a real restart test.
2. **Files:** the learner's `README.md` in the learner folder (a table: DESIGN row, test name or reason); `tests/test_failure_drills.py` (new, with the restart test).
3. **Reference:** `docs/DESIGN.md` section 9 at lines 186-207 (the table); `docs/adr/ADR-001-transactional-outbox.md:38` (crash after publish); `code/tests/test_worker.py:46-58` (the test the reference maps the restart row to).
4. **Concepts to look up:** test traceability, `grep -rn "def test_"`, building a second container on the same SQLite file, `InMemoryScheduler` (a fresh instance has no jobs).
5. **Concept questions before coding:**
   1. Why can't a crash between publish and mark have an offline test?
   2. What is the difference between a test that names a failure and a test that proves it?
   3. Why does a restart test need a second container and not the same object?
   <details><summary>Answer key (tutor only)</summary>1. pytest cannot kill the process between two lines; the at-least-once rule covers it by design. 2. A name can point at a test that does not exercise the failure. 3. The same object keeps its in-memory scheduler; a new container models the restart.</details>
6. **Pseudocode:**
   - List the rows of DESIGN section 9 (about 20 rows).
   - For each row, run `grep -rn "def test_" tests/` and check the test name exists and tests that failure.
   - For rows with no test, write the reason.
   - Restart test: create an auction with a bid; build container A with a scheduler; schedule nothing; build container B on the same database file with a fresh scheduler; set the clock past the end; run `run_tick(container B)`; assert the auction is closed.
7. **Learner writes:**
   - [ ] The mapping table in the learner's `README.md`.
   - [ ] `test_restart_still_closes_due_auction` in `tests/test_failure_drills.py`.
8. **Review checklist (tutor):**
   - Each DESIGN section 9 row appears once, with a test name that exists (grep it).
   - The crash-after-publish row gives the reason, not a test.
   - The restart test uses a new container, not the old object.
   - The missing-config row names `test_payment_stub_requires_key` (`tests/test_money.py:44-46`) for PAYMENT_API_KEY, since DESIGN names only `test_money.py`.
   - The table does not claim coverage the test does not give.
9. **Common mistakes:**
   - Copying the DESIGN test names without checking they exist. Spot: grep finds nothing.
   - A restart test that reuses the same container, so the scheduler never restarts. Spot: the same variable is used twice.
   - Claiming "Missing config" is covered by `load_settings` alone. That test covers DATABASE_URL only. Spot: the row's test name.
10. **Verify:** `grep -rn "def test_" tests/ | wc -l` (a count to record), then `pytest tests/test_failure_drills.py -q`. Pass: the restart test passes.
11. **Known reference issues:**
    - DESIGN section 9 row "Process restart loses in-memory close jobs" (`docs/DESIGN.md:200`) points at `tests/test_worker.py::test_one_tick_closes_and_publishes`, which says "(no job is scheduled in that test)". It does not restart anything. The row is unproven in the reference.
    - The "Missing config" row (`docs/DESIGN.md:207`) does not name the PAYMENT_API_KEY test.
12. **Recall questions after the stage:**
    1. Why does the restart test assert on the auction's status and not on the scheduler?
    2. Which DESIGN row has no automated test, and why?
    3. What does the grep count tell you?
    <details><summary>Answer points (tutor only)</summary>1. The status is the state that must survive; the scheduler is an implementation detail that is supposed to be lost. 2. Crash after publish; the at-least-once rule and reasoning cover it (ADR-001). 3. A rough count of tests, to compare with the map; it is not a coverage number.</details>
13. **Done when:** the table has a row for every DESIGN section 9 entry, and the restart test passes.

### Phase 7 end

- **Evidence Ledger prompt:** list *Ran & Passed* (`test_tracing.py`, the restart test), *Read statically* (the span names against the four services), and *Untested* (the crash-after-publish row, and any row without a test).
- **Four senior interview questions:**
  1. Why a Tracer interface instead of OpenTelemetry in the core? <details><summary>Hint</summary>The core stays free of the SDK; the export to Jaeger is a later adapter (DESIGN section 4).</details>
  2. Which failure can you not test offline, and how do you cover it? <details><summary>Hint</summary>Crash between publish and mark. Use the at-least-once rule, consumer dedupe by event_id, and a reasoned write-up (ADR-001).</details>
  3. What must never go into a trace attribute? <details><summary>Hint</summary>Personal data and payment data, such as charge ids or card details. Ids only.</details>
  4. How would you alert on p95 bid latency? <details><summary>Hint</summary>A histogram from the `bid.place` span duration, with an alert when the p95 over a window passes 150 ms.</details>

---

## Phase 8: Ship and retro

Delivers the run steps, the live PostgreSQL race, the latency and outbox-lag measurements, and the retro. **Done when (PHASES.md P8):** the live race shows 0 double winners; p95 numbers and as-of dates are recorded; the retro answers the four DESIGN section 13 questions.

The reference has no live script and no load script. The learner writes both.

### Stage 8.1: The live PostgreSQL race

1. **Goal:** 200 rounds of a 50-bidder race on a local PostgreSQL database give 0 double winners, using the real `place_bid`.
2. **Files:** `scripts/live_race.py` (new, in the learner folder). Run it against the learner's own local PostgreSQL. Do not commit any `.env`.
3. **Reference:** `code/tests/test_bidding_race.py:31-66` (the `_race_once` pattern: barrier, threads, outcomes; the reference uses 2 threads); `code/app/db/session.py:18-28` (make_engine for non-SQLite URLs); `code/requirements.txt:6` (psycopg).
4. **Concepts to look up:** the `postgresql+psycopg://` URL scheme, `threading.Barrier`, `threading.Thread`, READ COMMITTED (the PostgreSQL default), the row-lock recheck (ADR-002), `SELECT ... FOR UPDATE` as the production comparison.
5. **Concept questions before coding:**
   1. What does PostgreSQL do with a second UPDATE that waits on the first row's lock?
   2. Why create a fresh auction for each round?
   3. What does 0 double winners prove, and what does it not prove?
   <details><summary>Answer key (tutor only)</summary>1. The second UPDATE blocks; after the first commits, it re-evaluates its WHERE on the new row version, so a stale version matches no row (ADR-002). 2. Each round starts from version 0 with no leftover state. 3. It proves the guard holds under contention on this machine; it does not prove throughput or latency.</details>
6. **Pseudocode:**
   - Read `DATABASE_URL` from the environment; raise ValueError if missing, without printing it.
   - Build the engine with `make_engine` and call `create_schema` once.
   - For each of 200 rounds: create an auction; start 50 threads behind one `threading.Barrier`; each calls `place_bid` with `expected_version=0` and a distinct amount above the minimum; collect outcomes.
   - Per round: exactly one "won", the rest `stale_version`, and no "error:" outcome. Count the failures.
   - Print the round count and the double-winner count. Exit non-zero if any round fails.
7. **Learner writes:**
   - [ ] `scripts/live_race.py` with a `main()` and a `__main__` guard.
8. **Review checklist (tutor):**
   - Fails fast when `DATABASE_URL` is missing, and does not print its value.
   - Calls the real `place_bid`, not a copy of the SQL.
   - Uses a fresh auction per round.
   - Uses 50 bidders (PHASES P8), not the reference's 2.
   - Treats any "error:" outcome as a failure.
   - Prints the host or database name only, never the URL with its password.
9. **Common mistakes:**
   - Using a SQLite URL by accident and calling it live. Spot: the URL scheme.
   - One session shared by all rounds, which mixes state. Spot: the session outside the loop.
   - Printing the full `DATABASE_URL`, which contains the password. Spot: any print of the env value.
10. **Verify:** from the learner folder, with the learner's own local password: `DATABASE_URL=postgresql+psycopg://<user>:<password>@localhost:5432/<db> python scripts/live_race.py`. Pass: prints 200 rounds and 0 double winners and exits 0. The learner runs this, not the tutor. Do not type a password in chat.
11. **Known reference issues:** the live PostgreSQL race has never been run (`docs/DESIGN.md` section 10; section 12 item 10). The reference test uses 2 threads, while PHASES P8 asks for 50. The offline race cannot reach the row-lock path (Stage 2.1).
12. **Recall questions after the stage:**
    1. What is the difference between `rowcount 0` and an error in the race?
    2. Why use one barrier for all 50 threads?
    3. What would `SELECT ... FOR UPDATE` change in this script?
    <details><summary>Answer points (tutor only)</summary>1. rowcount 0 is a clean loser (`stale_version`); an error is a failure to report. 2. All threads start together, so the contention is real, not staggered. 3. The lock is taken before the check, so losers wait instead of failing fast; the predicate is still the final check.</details>
13. **Done when:** the learner's run prints 0 double winners across 200 rounds with 50 bidders, and the learner records the date and PostgreSQL version.

### Stage 8.2: Latency and outbox lag

1. **Goal:** p95 bid latency at 50 concurrent bidders and p95 outbox lag (commit to publish, relay every second) are measured on local PostgreSQL, with dates and the machine recorded.
2. **Files:** `scripts/load_bids.py` (new, in the learner folder); numbers recorded in the learner's `README.md` (Stage 8.3).
3. **Reference:** none. Targets: `docs/DESIGN.md` section 2 N3 (p95 bid under 150 ms) and N4 (p95 outbox lag under 5 s), and section 11. `code/app/worker.py:26` (DEFAULT_INTERVAL_SECONDS = 1.0). `code/app/services/relay.py:38-53` (what the relay does per tick).
4. **Concepts to look up:** `time.perf_counter`, percentile from sorted samples (index ceil(0.95 * n) - 1), `statistics.quantiles` as a cross-check, `published_at - created_at`.
5. **Concept questions before coding:**
   1. Why is p95 more useful than the average for bids under contention?
   2. Why can clock skew make lag wrong, and how does the design avoid it?
   3. What does measuring on localhost not prove?
   <details><summary>Answer key (tutor only)</summary>1. The tail shows the slow requests that users feel; the average hides them. 2. Both timestamps come from `utc_now` in the same process type and the same database row; cross-machine skew would add error. 3. Network latency, connection pool sizing and real HTTP overhead.</details>
6. **Pseudocode:**
   - Start 50 threads. Each thread places bids against a shared set of open auctions with its own expected versions, timing only the `place_bid` call with `perf_counter`.
   - Count stale and other rejections as completed requests, and report them separately.
   - Compute p95 of the durations from the sorted samples.
   - Lag: run the relay once per second in the background; then, for each outbox row, compute `published_at - created_at` and take p95.
   - Print both p95 values with the target (150 ms, 5 s), pass or fail, the date, the machine, and the PostgreSQL version.
7. **Learner writes:**
   - [ ] `scripts/load_bids.py` with the latency and lag output.
8. **Review checklist (tutor):**
   - The timer wraps only `place_bid`, not the setup.
   - Stale rejections count as completed requests and are reported separately.
   - p95 uses a documented index rule on sorted samples.
   - Lag uses `published_at` and `created_at` from the same rows.
   - Output names the target and the pass or fail.
   - The output says "in-process, not HTTP" so the number is not misread as API latency.
9. **Common mistakes:**
   - Averaging instead of p95. Spot: `sum / len`.
   - Calling the in-process `place_bid` time "API latency". Spot: the output label.
   - Running the load on one thread, so there is no contention. Spot: the thread count.
10. **Verify:** `DATABASE_URL=<learner's local URL> python scripts/load_bids.py --bidders 50 --bids-per-bidder 20`. Pass: both p95 values print with pass or fail. A miss is recorded as a miss; the target is not changed.
11. **Known reference issues:** none. There is no reference load script, and N3 and N4 are targets only. Offline tests do not measure latency (DESIGN section 11).
12. **Recall questions after the stage:**
    1. What is the outbox lag made of, in this design?
    2. Why record the as-of date and the machine with each number?
    3. What would you change first if p95 misses 150 ms?
    <details><summary>Answer points (tutor only)</summary>1. Time from commit to the relay's next tick, plus publish time; the relay interval (1 s) dominates. 2. Numbers drift with hardware, database version and load; without the context the number cannot be compared. 3. Look at the transaction time and lock waits first (for example, the CAS on a hot row); the answer is evidence-based, not a guess.</details>
13. **Done when:** both p95 values, the date, the machine and the PostgreSQL version are recorded, including any miss.

### Stage 8.3: The retro and the README run steps

1. **Goal:** the setup steps are verified on a clean virtual environment; each open item has its status and evidence; the four interview answers are written with numbers from Phase 8.
2. **Files:** the learner's `README.md` in the learner folder (create it if absent).
3. **Reference:** `code/README.md:24-31` (setup), `65-79` (run the API and the worker), `81-90` (not built or not tested), `101-107` (open issues); `docs/DESIGN.md:252-261` (the four interview questions).
4. **Concepts to look up:** retro format (what worked, what broke, what you would change), claim against evidence, as-of dates, the difference between "not run" and "failed".
5. **Concept questions before coding:**
   1. Which open item blocks production first, and why?
   2. What is the difference between "built" and "verified" in this repo?
   3. Why does a README claim need an as-of date?
   <details><summary>Answer key (tutor only)</summary>1. Real auth: `X-User-Id` lets any caller act as any user (DESIGN section 8). 2. Built means the code exists; verified means a test or live run you can name passed. 3. Results change with time, hardware and versions, so the claim is only valid at a date.</details>
6. **Pseudocode:**
   - On a clean virtual environment, follow the setup steps; record each step that differed from the README.
   - Run `pytest -q` and record the count.
   - Update each open item: status (fixed, open, decided) with the evidence (test name or live run).
   - Write answers to the four DESIGN section 13 questions; each cites a number from Phase 8 and a file or test.
7. **Learner writes:**
   - [ ] The learner's `README.md` with the verified run steps.
   - [ ] The open-items list with status and evidence.
   - [ ] The four interview answers.
8. **Review checklist (tutor):**
   - Each setup step was run on a clean environment, and differences are recorded.
   - Each open item names its evidence.
   - The answers quote a Phase 8 number (rounds, p95).
   - Question 3 (exactly-once charge) names the stable key `checkout-auction-{id}` and the unique constraints.
   - X-User-Id is called "not real auth".
   - No `.env` values, passwords or keys appear anywhere.
   - The reference's open item 11 (ADR-002 file name) is marked as stale.
9. **Common mistakes:**
   - Writing "production ready" with no live evidence. Spot: a claim with no number.
   - A `postgresql+psycopg://user:password@...` URL in the README. Spot: any URL with credentials.
   - Answering the interview questions from memory, with no file or test cited. Spot: an answer with no reference.
10. **Verify:** `grep -nE "postgresql\+psycopg://[^ ]*:[^ ]*@" README.md` returns no lines. Then, on a clean venv, `pytest -q` shows the count the learner recorded.
11. **Known reference issues:**
    - `code/README.md` has no "Verify on first install" section. This stage is where the learner writes the verified steps.
    - The index open list and `docs/DESIGN.md:250` (item 11) say the ADR-002 file name is unconfirmed. It exists: `docs/adr/ADR-002-optimistic-cas-vs-select-for-update.md`.
    - The reference "Open issues" list does not mention the closing bug (Stage 5.1), the dead scheduler path (Stage 5.2), or the span gap (Stage 7.1). Add them with status.
12. **Recall questions after the stage:**
    1. Which claim in the reference README would you change first, and to what?
    2. Why is a README step that was never run on a clean machine a risk?
    3. What does "open" mean for an item that has evidence but no fix?
    <details><summary>Answer points (tutor only)</summary>1. The "Review pass" claim "No mismatch found", because the closing bug contradicts it; change it to name the bug. 2. The next reader follows a broken step and loses time; a verified step is the only trustworthy one. 3. Open means a known risk remains, even when the evidence shows the current behaviour.</details>
13. **Done when:** the grep check is clean, the setup steps are verified, and the four answers are written with Phase 8 numbers.

### Phase 8 end

- **Evidence Ledger prompt:** list *Ran & Passed* (the live race, the load run, the clean-environment `pytest`), *Read statically* (the README claims against the code), and *Untested* (real auth, a real payment provider, a real broker, and any multi-replica relay).
- **Four senior interview questions** (DESIGN section 13; reuse these four here, since this is the closing phase):
  1. Why optimistic CAS instead of `SELECT ... FOR UPDATE`, and when would you switch? <details><summary>Hint</summary>CAS holds no lock across the app and fails fast. FOR UPDATE is simpler under heavy contention on one row. Show the SQL for both (ADR-002).</details>
  2. How does the outbox keep a bid and its event consistent, and what does it not guarantee? <details><summary>Hint</summary>Same transaction. Not exactly-once: a crash after publish and before the mark causes a duplicate. Consumers dedupe by event_id.</details>
  3. How is the winner charged exactly once, and what is the provider's role? <details><summary>Hint</summary>The key is derived from the auction id and is stable. The unique auction_id stops a second order. No transaction during the provider call.</details>
  4. What breaks if two scheduler instances run close at the same time? <details><summary>Hint</summary>Nothing, if the close is a conditional update and only the rowcount-1 caller writes the event. The one thing that breaks it is writing before the rowcount check.</details>
- **Critique the answers bluntly** against the numbers from Stages 8.1 and 8.2.
