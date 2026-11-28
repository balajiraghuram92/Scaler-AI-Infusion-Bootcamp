# p19 Live Auction House: tutoring stages

**How to use:** one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist". Keep answer keys hidden until the learner has answered. When you show code, follow AGENTS.md: the pseudocode is followed in the same message by collapsible details blocks for (a) the learner's current code excerpt with line numbers, (b) the "Reference fix" (only the lines in the Reference range, marked `# <-- changed`), and (c) the "Full reference code" (collapsed, for comparison after the learner has tried). Every answer, hint and points list is inside a collapsed details block.

**Learner folder:** `excersices/Capstone-Practice/p19-live-auction-house/`. Learner paths below are relative to that folder and mirror the reference layout, so `app/core/config.py` there maps to `code/app/core/config.py`.
**Reference:** paths are relative to `excersices/AWS-Capstone-Projects/p19-live-auction-house/`. The reference is an answer key. Quote the lines you need. Never paste it as the answer. It was never run.

## Harness setup (do this first, before Phase 0)

- Copy the acceptance harness into the learner folder: `code/pytest.ini`, `code/requirements.txt`, and all of `code/tests/` (including `fixtures/auctions.json`). These are tests, not the answer. Do not copy `code/app/`.
- `tests/conftest.py` imports only Phase 0 and 1 modules at the top: `app/core/config.py`, `app/db/session.py`, `app/services/auctions.py`. The broker, pub/sub, payment, tracer and fake-provider fixtures import their module inside the fixture (fix pass, 27 Nov 2026). So Phase 0 and 1 test modules collect before the later phases exist. `tests/test_money.py` and `tests/test_api.py` also import later modules inside the test or fixture, not at the top. `tests/test_bidding_race.py` does not import the tracer. Since the 27 Nov pass, `app/services/bidding.py` imports neither the outbox nor the tracer: the outbox write arrives as the `on_accepted` hook, which `app/services/bid_events.py` supplies (Stage 3.1). So the race tests run from Stage 2.1, and `tests/test_import_order.py` checks the rule.
- `pytest.ini` sets `-q`, so a pass looks like `N passed in Xs`. A failure names the test and the assertion.
- Create empty `__init__.py` files where the reference has them (`app/`, `app/core/`, `app/db/`, `app/services/`, `app/api/`, `app/adapters/`, `app/observability/`).

## Known reference issues at a glance

Each one is repeated in the stage where it applies.

- **Closing bug (Stage 5.1): fixed in the fix pass.** `code/app/services/closing.py:46-55` now writes NULL for a no-bid auction. `code/tests/test_closing.py:46-53` expects `None` and passes.
- **Bid deadline read before the lock (Stage 2.1): fixed in the fix pass.** `code/app/services/bidding.py:62-66` takes the lock (line 64), then reads the clock (line 66). `code/tests/test_bid_deadline.py` proves a bid that waits past the end is rejected.
- **Scheduler is dead across processes (Stage 5.2):** `code/app/api/routes.py:53` schedules a close in the API process. Nothing calls `run_due` on that scheduler. The sweep is the only close path that runs.
- **Harness import chain (above; Stages 0.1, 2.1):** pytest cannot collect until several modules exist.
- **Span gap (Stage 7.1):** only `bid.place` is asserted (`code/tests/test_api.py::test_bid_flow_and_reason_codes`). The other span names are never checked.
- **No "Verify on first install" section (Stage 8.3): fixed.** `code/README.md` now has "Fix pass" and "Verify on first install" sections.
- **Restart row is not a restart test (Stage 7.2):** DESIGN section 9 maps "process restart" to a test that never restarts.
- **No live or load script (Phase 8):** the reference has no PostgreSQL race script and no latency script. The offline race uses 2 threads, not 50.
- **ADR-002 open item (Stage 2.1): resolved.** `docs/adr/ADR-002-optimistic-cas-vs-select-for-update.md` exists. DESIGN section 12 item 11 says so.
- **Scope and new phases:** `docs/DESIGN.md` "Scope from the site page" lists 78 rows. The extra phases 9 to 12 and 14 are at the end of this file. Phase 13 is the lock-and-clock change, covered by Stages 13.1 and 13.2 (which amend Stages 2.1 and 2.2).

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
11. **Known reference issues:** `tests/test_money.py` imports `StripeStylePayments` inside `test_payment_stub_requires_key` (fix pass), so the other money tests run before `payments.py` has its stub. None else.
12. **Recall questions after the stage:**
    1. What does `load_settings({})` raise, and why fail fast here?
    2. Why does `minimum_next_bid` return the starting price when there are no bids?
    3. Why are amounts integers in minor units?
    <details><summary>Answer points (tutor only)</summary>1. ValueError naming DATABASE_URL; no silent default, so a missing setting cannot start the service against the wrong database. 2. The first bid must reach the starting price; later bids need current plus one increment, the same rule as the SQL CASE in bidding. 3. Binary floats drift; integer paise are exact; Decimal is for display only.</details>
13. **Done when:** both `python -c` checks pass. The full `test_money.py` gate is checked after Stage 2.1.

### Stage 0.2: Models, session, app factory and health

1. **Goal:** the SQLAlchemy models create their tables in a SQLite file, and `create_app` returns a FastAPI app whose `GET /api/health` returns 200 `{"status": "ok"}`.
2. **Files:** `app/db/models.py`, `app/db/session.py`, `app/api/main.py` (`create_app` only), `app/api/routes.py` (health route only, for now).
3. **Reference:** `code/app/db/models.py:15-70` (Auction, Bid with the unique constraint at 35-36, OutboxEvent, Order; `OutboxEvent.traceparent` at line 57 is added in Stage 12.2, so skip it here); `code/app/db/session.py:18-52` (make_engine, the SQLite listeners at 31-44, make_session_factory, create_schema); `code/app/api/main.py:16-20`; health route only: `code/app/api/routes.py:23-24`. The reference health now also runs `SELECT 1` and returns 503 (lines 25-31). Do that in Stage 1.2, once the container exists.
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
11. **Known reference issues:** `code/app/api/routes.py` imports the services, schemas and container at module load, so the Phase 0 health-only router must not import them. `code/tests/test_api.py` collects now, because its imports sit inside the fixture. Its health test runs after Stage 1.2, when the container exists. The reference health answers `{"status": "ok", "db": "ok"}`, so the test asserts that body, not the Phase 0 body.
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
3. **Reference:** `code/app/api/deps.py:11-18`; `code/app/container.py:28-39` (Container, for the fields you keep), `51-53` and `54` (engine, session factory, tracer); `code/app/api/routes.py:23-31` (health with `SELECT 1`, the version to write now), `34-54` (create; skip line 53, the scheduler call, until Stage 5.2), `57-59` (read), `62-70` (`load_or_404`, `_auction_out`); `code/app/api/main.py:27-29` (`build_app`).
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
11. **Known reference issues:** `code/app/api/routes.py:53` calls the scheduler, which the minimal container does not have until Stage 5.2. `code/tests/test_api.py` cannot run until Stage 5.3 and the bid and checkout routes exist, because the reference imports the full chain. Stage 2.2 adds the bid history route. Stage 0.2's health change is above.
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

1. **Goal:** `place_bid` takes the auction row lock, reads an injected clock while it holds the lock, and then runs one conditional UPDATE that returns version + 1. The tracer, broker and pub/sub in-memory ports exist, so pytest can collect.
2. **Files:** `app/services/bidding.py` (`BidResult`, `place_bid` with the `on_accepted` hook and no outbox), `app/services/bid_rules.py` (`compare_and_set`), `app/services/errors.py` (add `BidRejected`), `app/observability/tracing.py` (`Tracer`, `NoopTracer`, `ListTracer` without `current_traceparent`, which Stage 12.1 adds), `app/adapters/broker.py` (Protocol and InMemoryBroker with `publish` only), `app/adapters/pubsub.py` (Protocol and InMemoryPubSub only). Phase 13 changes this stage: the clock is read after the lock (ADR-004).
3. **Reference:** `code/app/services/bidding.py:36-40` (BidResult), `47-93` (place_bid: the lock at 64, the clock at 66, the CAS at 68-69; skip 80-87, the `on_accepted` call, until Stage 3.1; the rejection raise is at 88-92, Stage 2.2); `code/app/services/bid_rules.py:19-42` (`compare_and_set`); `code/app/services/errors.py:10-19` (BidRejected, with `minimum_minor` from Stage 2.2); `code/app/observability/tracing.py:17-20` (Tracer; the `current_traceparent` line 20 is Stage 12.1), `23-25` (NoopTracer.span), `31-37` (ListTracer start; `_record` and `_stack` at 39-56 are Stage 12.1); `code/app/adapters/broker.py:15-19` (BrokerMessage; the `headers` field is Stage 10.1), `22-30` (Broker Protocol, publish only), `36-44` (InMemoryBroker, publish only; `fail_confirm_next` and `wait_for_confirms` are Stage 10.1); `code/app/adapters/pubsub.py:9-27`.
4. **Concepts to look up:** `sqlalchemy.update(Model).where(...).values(...)`, `sqlalchemy.case`, `.execution_options(synchronize_session=False)`, `Result.rowcount`, `Session.begin()`, `threading.Barrier`, `contextlib.nullcontext`, `contextlib.contextmanager`, `typing.Protocol`, `dataclasses.dataclass(frozen=True)`.
5. **Concept questions before coding:**
   1. Why is `rowcount == 1` the winner test, and not a SELECT before the UPDATE?
   2. In `SET version = version + 1`, which value does the right-hand side read?
   3. Why does the SQLite race test prove less than a PostgreSQL race?
   <details><summary>Answer key (tutor only)</summary>1. Exactly one UPDATE can match the predicate; the database decides and reports it. A SELECT would reopen the gap. 2. The old value, because SQL evaluates the SET expressions against the row before the update. 3. `BEGIN IMMEDIATE` serializes writers, so the row-lock path (blocked UPDATE re-checks its WHERE after commit) is never exercised (ADR-002).</details>
6. **Pseudocode:**
   - `place_bid(session_factory, tracer, *, auction_id, bidder_id, amount_minor, expected_version, clock) -> BidResult`: `clock` is a callable, not a timestamp. Call `require_positive_minor`; compute `new_version = expected_version + 1` in Python for the return value only.
   - Open a span named `bid.place` with `auction_id`.
   - Inside `session.begin()`, step 1: `SELECT id FROM auctions WHERE id = :id FOR UPDATE` (`select(...).with_for_update()`). Nothing else may run before this line. Step 2: `decided_at = clock()`. This is the only clock read, and it happens while the lock is held.
   - Step 3: execute the CAS with `decided_at`. `accepted = result.rowcount == 1`. If accepted, add one `Bid` row (auction_id, bidder_id, amount, version=new_version, created_at=decided_at).
   - Leave the `with tracer.span` block before any `raise`. A rejection is an outcome, not a span error. After the span, if not accepted, raise `BidRejected` with a placeholder reason "conflict". Stage 2.2 replaces the placeholder.
   - `_compare_and_set(...)`: `update(Auction)` where id matches, version == expected, status == "open", ends_at > decided_at, seller_id != bidder, and `minimum <= amount`. `minimum` is a `case` on `highest_bidder_id IS NULL`: starting price for the first bid, current price plus increment otherwise. `.values(current_price_minor=amount, highest_bidder_id=bidder, version=Auction.version + 1)`.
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
   - The lock statement (`FOR UPDATE`) is the first statement in the transaction. `clock()` is called once, after it. Neither the route nor `_compare_and_set` reads the time on its own.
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
   - Reading `datetime.now()` or `container.clock()` in the route and passing it in, so a bid that waited for the lock is judged on arrival time. Spot: a `now=` argument in the route. Fix: `clock=container.clock` and read it inside `place_bid`.
10. **Verify:**
    - `python -c "from app.observability.tracing import ListTracer; from app.adapters.broker import InMemoryBroker; from app.adapters.pubsub import InMemoryPubSub; print('ports ok')"`. Pass: prints `ports ok`. Importing `place_bid` waits until Stage 3.1 (outbox) and Stage 7.1 (tracer) exist, because `bidding.py` imports both at the top.
    - `pytest tests/test_money.py -q`. Pass: all money tests pass. This is the first pytest gate.
    - Race tests may fail with reason `conflict` until Stage 2.2. That is expected.
11. **Known reference issues:**
    - The SQLite race is weaker than PostgreSQL. `BEGIN IMMEDIATE` means the writers never overlap, so the offline race proves the WHERE clause and rowcount logic only. Teach this now, not in Phase 8 (`docs/DESIGN.md` section 10; `code/tests/test_bidding_race.py:7-10`).
    - The ADR-002 file exists under its full name (`docs/adr/ADR-002-optimistic-cas-vs-select-for-update.md`). The fix pass resolved DESIGN section 12 item 11.
    - Phase 13 (ADR-004): the reference bid path takes `FOR UPDATE` and reads the clock after it. The Stage 2.1 learner version does the same. `tests/test_bid_deadline.py` proves the order (fix pass).
    - `code/app/services/bidding.py:45` raises ValueError for a non-positive amount, not a domain error. The API schema (`gt=0`) prevents it from reaching the route, so only direct callers see it.
12. **Recall questions after the stage:**
    1. Why does `_compare_and_set` run inside `session.begin()` and not a separate call?
    2. What does `Auction.version + 1` evaluate to if the row's version is 4 at commit time?
    3. Why is `InMemoryBroker.fail_next` a one-shot flag?
    <details><summary>Answer points (tutor only)</summary>1. The UPDATE and the later Bid insert must commit together; the transaction is the unit. 2. 5, read from the row the UPDATE matched. 3. It simulates one outage, so the next tick or retry can succeed and the test can show recovery.</details>
13. **Done when:** `test_money.py` passes and the port import check prints `ports ok`.

### Stage 2.2: Rejection reasons and the bid endpoint

1. **Goal:** a rejected bid returns one reason code from DESIGN section 6. `POST /api/auctions/{id}/bids` returns 201 on success and the mapped 403, 404 or 409 otherwise. A `below_minimum` 409 carries `minimum_minor`. `GET /api/auctions/{id}/bids` lists accepted bids, newest first.
2. **Files:** `app/services/bid_rules.py` (`explain_rejection`), `app/services/bidding.py` (the raise after the span, `list_bids`), `app/services/errors.py` (`BidRejected` takes `minimum_minor`), `app/api/schemas.py` (`BidIn`, `BidOut`, `BidHistoryOut`), `app/api/bid_routes.py` (the bid route, `bid_history`, `BID_REASON_STATUS`, `DEFAULT_BID_REJECTION_STATUS`).
3. **Reference:** `code/app/services/bidding.py:88-92` (raise after the span) and `code/app/services/bid_rules.py:45-77` (`explain_rejection`, returns a tuple); `code/app/services/bidding.py:96-105` (`list_bids`); `code/app/services/errors.py:10-19`; `code/app/api/schemas.py:40-55` (BidIn, BidOut, BidHistoryOut at 51-55); `code/app/api/bid_routes.py:20-21` (constants) and `24-46` (bid route, with the 409 detail at 43-46) and `50-56` (`bid_history`).
4. **Concepts to look up:** `HTTPException(detail={...})`, `dict.get(key, default)`, `Field(ge=0)`, a fresh session for a read after a failed transaction.
5. **Concept questions before coding:**
   1. Why does `_explain_rejection` open a new session instead of reusing the failed one?
   2. Why is the seller check first in `_explain_rejection`?
   3. Why does the server never place a bid for the user when the version is stale?
   <details><summary>Answer key (tutor only)</summary>1. The decision was already made by the CAS; the read only names the reason, from a fresh snapshot. 2. An own-auction bid is a 403 even when the version is also stale, so the order decides which reason the user sees. 3. A bid is user intent; the client must re-read and bid again (ADR-002, "no automatic retry").</details>
6. **Pseudocode:**
   - `_explain_rejection(session_factory, auction_id, bidder_id, expected_version, amount_minor, now) -> tuple[str, int | None]`: open a new session and `get` the auction. Checks in order: missing returns ("not_found", None); seller returns ("own_auction", None); status not open returns ("auction_closed", None); `ends_at <= now` returns ("auction_ended", None); version differs returns ("stale_version", None); amount below `minimum_next_bid` returns ("below_minimum", minimum); otherwise ("conflict", None).
   - In `place_bid`, after the span block, replace the placeholder: `reason, minimum = _explain_rejection(...)`, then `raise BidRejected(reason, minimum_minor=minimum)`.
   - `list_bids(session_factory, auction_id)`: select `Bid` rows for the auction, ordered by `created_at` descending, then `id` descending. The id breaks ties when two bids share a clock reading.
   - `BidIn`: `amount_minor` gt 0; `expected_version` ge 0. `BidOut`: auction_id, version, amount_minor.
   - Route: call `place_bid` with the bidder from `Depends(get_current_user)` and `clock=container.clock`. Catch `BidRejected`; status is `BID_REASON_STATUS.get(reason, 409)`; the detail is `{"reason": reason}`, plus `"minimum_minor"` when it is set. Raise `HTTPException(status, detail=...)`.
   - `bid_history` route: check the auction exists (404 through `_load`), then return `BidHistoryOut` rows (bidder_id, amount_minor, created_at) from `list_bids`.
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
    - `pytest tests/test_bid_deadline.py -q`. Pass: the waiting-bid test rejects with `auction_ended`, the clock is read once after the lock, and the boundary test passes at -1 ms, 0 and +1 ms. The waiting test takes about 0.3 s, because it holds a lock for that long.
    - `pytest tests/test_bidding_race.py::test_three_equal_bids_at_once_give_exactly_one_winner -q`. Pass: one `won`, two `stale_version`.
    - The API bid flow in `tests/test_api.py` waits for Stage 5.3.
11. **Known reference issues:** `test_minimum_boundary_is_exact` checks that the SQL minimum and `minimum_next_bid` agree (`code/app/core/money.py:15-16`). If you change one, change the other and rerun this test.
12. **Recall questions after the stage:**
    1. Which HTTP status does a stale bid get, and why not 412?
    2. Why does `not_found` map to 404 but `below_minimum` to 409?
    3. What does the client do after `stale_version`?
    <details><summary>Answer points (tutor only)</summary>1. 409 Conflict: the state changed under the request. The client re-reads the auction and bids again. 2. 404 is about the resource; below_minimum is a valid request against the current state. 3. Re-read the auction, take the new version, and bid again if still wanted.</details>
13. **Done when:** the race test passes all 200 rounds with 0 double winners, and the double-click test returns `stale_version`.

### Phase 2 end

- **Evidence Ledger prompt:** list *Ran & Passed* (`test_bidding_race.py`, `test_bid_deadline.py`, `test_money.py`), *Read statically* (the reason order and the lock-then-clock order), and *Untested* (the PostgreSQL row-lock path, which Phase 8 covers).
- **Four senior interview questions** (DESIGN section 13 is reserved for Phase 8; these are specific to this phase):
  1. Why CAS instead of `SELECT ... FOR UPDATE` here, and why do we now use both? <details><summary>Hint</summary>CAS alone fails fast and holds no lock across the app. The lock queues bids without a retry and makes the clock read safe. The CAS predicate still decides the winner (ADR-004).</details>
  2. What does `BEGIN IMMEDIATE` hide from your race test? <details><summary>Hint</summary>The PostgreSQL row-lock recheck. A blocked UPDATE re-evaluates its WHERE after the other transaction commits.</details>
  3. What breaks if the SQL minimum and the Python minimum drift? <details><summary>Hint</summary>The reason code lies (`below_minimum` vs `conflict`), and the boundary test is the only guard.</details>
  4. Should the server retry a stale bid automatically? <details><summary>Hint</summary>No. A bid is user intent; the user did not see the new state (ADR-002).</details>

---

## Phase 3: Outbox in the same transaction

Delivers the outbox helper, a bid row and an outbox row in one transaction, and a proof that a failure rolls both back. **Done when (PHASES.md P3):** an injected outbox failure leaves 0 bids, an unchanged version and 0 outbox rows; a success leaves 1 bid and 1 event.

### Stage 3.1: The outbox helper and the atomic bid

1. **Goal:** an accepted bid writes the `bids` row, the auction update and one `bid.placed` outbox row in one transaction.
2. **Files:** `app/services/outbox.py` (new), `app/services/bid_events.py` (new: the `on_accepted` hook that writes the outbox row), `app/services/bidding.py` (the `on_accepted` call inside `if accepted:`).
3. **Reference:** `code/app/services/outbox.py:14-38` (the `traceparent` parameter at line 19 and its assignment at line 36 are Stage 12.2; skip them now); `code/app/services/bid_events.py:20-38` (the hook; line 34, `traceparent=`, is Stage 12.2); `docs/adr/ADR-001-transactional-outbox.md:14-20` (the decision).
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
    2. What is in the envelope the relay will later send? <details><summary>Hint</summary>`event_type`, `aggregate_type`, `aggregate_id`, `data`.</details>
    3. Why is `published_at` nullable?
    <details><summary>Answer points (tutor only)</summary>1. The same transaction as the state change, so both commit or neither does. 2. event_id, event_type, aggregate_type, aggregate_id, decoded data. 3. NULL means unpublished; the relay selects rows with NULL, in id order.</details>
13. **Done when:** the commit test passes.

### Stage 3.2: Prove the rollback (write the test yourself)

1. **Goal:** a failing outbox insert rolls back the bid, the version and the event. A rejected bid writes no event. The learner writes both tests.
2. **Files:** `tests/test_outbox_atomic.py` in the learner folder (the learner writes the two new tests, and may compare with the reference after trying).
3. **Reference:** `code/tests/test_outbox_atomic.py:38-54` (failure injection) and `57-64` (rejected bid writes no outbox row); `code/tests/conftest.py:23-95` (fixtures `now`, `settings`, `engine`, `session_factory`, `broker`, `pubsub`, `provider`, `tracer`, `make_auction`; the later-phase fixtures import inside their bodies).
4. **Concepts to look up:** `pytest.raises`, `monkeypatch.setattr("module.name", fn)` (patch where the name is used), `tests/helpers.py` (`auction_row`, `bid_count`, `outbox_count`).
5. **Concept questions before coding:**
   1. Why patch `app.services.bidding.add_outbox_event` and not `app.services.outbox.add_outbox_event`?
   2. Why assert `version == 0` after the failure, when the CAS already ran?
   3. Why assert zero outbox rows after a rejected bid?
   <details><summary>Answer key (tutor only)</summary>1. `bid_events.py` binds the name at import, so only that module's reference is replaced. 2. The CAS ran inside the same transaction; the rollback must undo it. 3. The outbox must follow only accepted state changes.</details>
6. **Pseudocode:**
   - Test 1: make an auction; monkeypatch the bidding module's outbox helper to raise RuntimeError; `pytest.raises(RuntimeError)` around `place_bid`.
   - Then assert: auction version 0, current price is the starting price, no highest bidder, `bid_count` 0, `outbox_count` 0.
   - Test 2: one accepted bid, then a stale second bid inside `pytest.raises(BidRejected)`. Assert the `bid.placed` outbox count is still 1.
7. **Learner writes:**
   - [ ] `test_outbox_failure_rolls_back_bid`.
   - [ ] `test_rejected_bid_writes_no_outbox_row`.
8. **Review checklist (tutor):**
   - The monkeypatch target is the name as imported in `services/bid_events.py` (the outbox write moved there on 27 Nov).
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
3. **Reference:** `code/app/services/relay.py:32-50` (class and constructor), `55-82` (`run_once`, final version: the Phase 4 learner loop publishes and marks each row inside the loop, so skip the `headers` line (Stage 12.2 in `envelope.py`), and the batch confirm at lines 76-77 and the separate mark loop at lines 78-79 (Stage 10.1)), `102-114` (`_load_batch`), `137-144` (`_mark_published`), `code/app/services/envelope.py:24-32` (`envelope_from_row`; the `traceparent` key is Stage 12.2). The 27 Nov pass adds the failure path (`_record_failure`, 116-135) and the doorbell (`envelope.py:14-22`): Stages 15.1 and 16.1. The 29 Nov outage circuit is Stage 17.3. Phase 10 changes the order to publish all rows, confirm the batch, then mark.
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
3. **Reference:** `code/app/adapters/broker.py:60-76` (RabbitMQBroker: `__init__` at 63-66 and the `publish` stub at 68-76; the `headers` parameter is Stage 12.2 and `wait_for_confirms` at 78-79 is Stage 10.1); `code/app/adapters/pubsub.py:30-39`; `code/app/core/config.py:17-18` (`rabbitmq_url`, `redis_url`).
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
3. **Reference:** `code/app/services/closing.py:23-27` (CloseResult), `30-79` (close_auction; the no-bid `case(...)` for `winning_amount_minor` is at 46-55, fixed in the fix pass), `106-122` (`_explain_no_change`); `code/app/services/errors.py:26-27` (CloseTooEarly).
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
   - **Check the no-bid case.** An auction with no bids must close with `winner_id` None and `winning_amount_minor` None. The reference does this now (lines 46-55). Check the learner's version against that and against `test_auction_without_bids_closes_with_no_winner`.
9. **Common mistakes:**
   - Writing the event before checking rowcount. Spot: `add_outbox_event` outside the `if`.
   - Reading the auction before the UPDATE and returning that stale winner. Spot: a `get` above the UPDATE.
   - Copying `current_price_minor` into `winning_amount_minor` without checking for a bidder. Spot: the SET line for `winning_amount_minor`.
10. **Verify:** `python -c "from app.services.closing import close_auction; print('close ok')"`. Pass: prints `close ok`. `tests/test_closing.py` imports the scheduler at module top, so it collects only after Stage 5.2. Run it then.
11. **Known reference issues:** the no-bid bug is fixed in the reference (fix pass, 27 Nov 2026). Before the fix, `code/app/services/closing.py` copied `current_price_minor` (the starting price) into `winning_amount_minor` for an auction with no bids. The fix is the `case(...)` at lines 46-55: the amount is NULL when `highest_bidder_id` is NULL. `code/tests/test_closing.py:46-53` asserts `winning_amount_minor is None` and passes. Make the learner's version do the same, then compare with lines 46-55.
12. **Recall questions after the stage:**
    1. What does `closed_now` mean, and who reads it?
    2. What is the state of an auction that closed with no bids?
    3. Why is the close call safe to retry after a crash?
    <details><summary>Answer points (tutor only)</summary>1. True only for the call that changed state; the sweep counts it. 2. status closed, winner None, winning amount None (the target after the fix). 3. A second call matches no open row and changes nothing.</details>
13. **Done when:** the import check prints, and after Stage 5.2 the three named tests and the no-bid test all pass.

### Stage 5.2: The due-auction sweep, the scheduler port and the worker tick

1. **Goal:** `close_due_auctions` closes every due auction. `InMemoryScheduler` runs and re-queues jobs. `run_tick` runs sweep, scheduler, relay in that order. `run_loop` keeps going after a failed tick.
2. **Files:** `app/services/closing.py` (`close_due_auctions`), `app/adapters/scheduler.py` (Scheduler Protocol, InMemoryScheduler), `app/worker.py` (`DEFAULT_INTERVAL_SECONDS`, `TickResult`, `run_tick`, `run_loop`).
3. **Reference:** `code/app/services/closing.py:81-104` (`close_due_auctions`); `code/app/adapters/scheduler.py:14-41`; `code/app/worker.py:26`, `29-33`, `36-42`, `45-65`.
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
    - **Dead path in a live run (read statically):** `code/app/api/routes.py:53` schedules a close into the API process's scheduler. Nothing calls `run_due` on that scheduler. The worker has its own container with an empty scheduler (`code/app/worker.py:40`). So scheduled closes never fire. The sweep is the only close path that runs. The in-memory job list also grows in the API process. Decide with the learner: keep the port and document it as not used in production, or remove the call.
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

- **Evidence Ledger prompt:** list *Ran & Passed* (`test_closing.py`, `test_worker.py`), *Read statically* (the scheduler path in `routes.py:53`), and *Untested* (`main()` run as a process beyond the one live check, and real adapters).
- **Four senior interview questions:**
  1. Why is a conditional UPDATE a better close guard than a scheduler lock? <details><summary>Hint</summary>The guard is in the data, so it holds across any number of schedulers, restarts and retries.</details>
  2. What happens if the same due auction is listed twice in one sweep? <details><summary>Hint</summary>The conditional close updates it once. The second call sees rowcount 0 and writes no event, so the sweep stays idempotent.</details>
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
2. **Files:** `app/api/schemas.py` (`OrderOut`), `app/api/checkout_routes.py` (the checkout route; the webhook and the payment view come in Stage 16.1).
3. **Reference:** `code/app/api/schemas.py:57-62` (OrderOut); `code/app/api/checkout_routes.py:25-49` (checkout route) and the 502 mapping at line 46.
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
11. **Known reference issues:** `code/app/api/checkout_routes.py:46` maps every provider failure to 502. That is correct for now, but document it in the learner's README.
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
3. **Reference:** `code/app/observability/tracing.py:17-20` (Tracer; `current_traceparent` at line 20 is Stage 12.1), `23-29` (NoopTracer), `31-37` (ListTracer start; the thread-local stack and `_record` at 39-56 are Stage 12.1); spans at `code/app/services/bidding.py:60` (`bid.place`), `code/app/services/closing.py:36` (`auction.close`), `code/app/services/checkout.py:42` (`checkout.winner`), `code/app/services/relay.py:64` (`outbox.relay`).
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
11. **Known reference issues:** `code/tests/test_api.py::test_bid_flow_and_reason_codes` asserts only `bid.place`. The other three span names are never checked, so the PHASES P7 gate is not met by the reference. The learner's test closes that gap.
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
   - The missing-config row names `test_payment_stub_requires_key` (`tests/test_money.py:43-46`) for PAYMENT_API_KEY, since DESIGN names only `test_money.py`.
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
3. **Reference:** none. Targets: `docs/DESIGN.md` section 2 N3 (p95 bid under 150 ms) and N4 (p95 outbox lag under 5 s), and section 11. `code/app/worker.py:26` (DEFAULT_INTERVAL_SECONDS = 1.0). `code/app/services/relay.py:55-82` (what the relay does per tick).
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
3. **Reference:** `code/README.md:24-31` (setup), "Fix pass" and "Verify on first install" (lines 56-93, the verify list is the first-install check), "Run the API locally" and "Run the worker locally" (lines 107-122), "What is not built or not tested" (line 123 on), and "Remaining open items" (inside the Fix pass section); `docs/DESIGN.md` section 13 (the four interview questions).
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

---

## Phases 9 to 16: extras and fix-pass changes (build after Phase 7; none needs the live run)

These phases match the (extra) rows in `docs/PHASES.md`. Phase 13 amends Stages 2.1 and 2.2 (Stages 13.1 and 13.2). Phase 14 is the scope discipline check. Phases 9 to 12 can be built in any order, but 12.2 edits `bidding.py` and `relay.py`, so do 10.2 before 12.2.

## Phase 9: Proof of payment by signed webhook (extra)

Delivers `apply_paid_webhook`: an order becomes `paid` only from a signed `checkout.session.completed` event that matches the order. A replay changes nothing. **Done when (PHASES.md P9):** `test_webhooks.py` passes, including valid, replay, noop, bad signature, tampered body and mismatched fields.

### Stage 9.1: The signature check

1. **Goal:** `sign_webhook` and `verify_webhook_signature` compute and compare an HMAC-SHA256 of the raw body in constant time.
2. **Files:** `app/services/webhooks.py` (`EVENT_TYPE`, `WebhookRejected`, `sign_webhook`, `verify_webhook_signature`).
3. **Reference:** `code/app/services/webhooks.py:24` (EVENT_TYPE), `38-43` (WebhookRejected), `46-49` (sign_webhook), `52-57` (verify_webhook_signature).
4. **Concepts to look up:** `hmac.new(key, msg, hashlib.sha256).hexdigest()`, `hmac.compare_digest`, `str.isascii`, bytes versus str, `raise ValueError` for a missing secret.
5. **Concept questions before coding:**
   1. Why sign the raw bytes and not `json.dumps(json.loads(body))`?
   2. Why is `==` on the signature a timing leak?
   3. Why refuse a missing secret instead of returning False?
   <details><summary>Answer key (tutor only)</summary>1. Re-serialising can change spacing and key order, so the signature no longer matches what the provider signed. 2. `==` stops at the first differing byte, so an attacker can learn the signature one byte at a time from response times. 3. A missing secret is a configuration error. Returning False hides it and rejects every webhook silently.</details>
6. **Pseudocode:**
   - `sign_webhook(body, secret)`: raise ValueError if the secret is empty; return the hex HMAC-SHA256 of `body` keyed by `secret.encode()`.
   - `verify_webhook_signature(body, signature, secret)`: compute the expected value first (so the missing-secret error fires); return False if the signature is missing or not ASCII; otherwise `hmac.compare_digest(expected, signature)`.
7. **Learner writes:**
   - [ ] `WebhookRejected(reason)` with a `reason` attribute.
   - [ ] `sign_webhook(body: bytes, secret: str) -> str`.
   - [ ] `verify_webhook_signature(body: bytes, signature: str | None, secret: str) -> bool`.
8. **Review checklist (tutor):**
   - The function takes `bytes`, and nothing parses the JSON before the check.
   - The comparison is `hmac.compare_digest`, never `==`.
   - A non-ASCII signature returns False before `compare_digest` (it raises TypeError on str with non-ASCII).
   - The missing-secret check runs even when the signature is None.
9. **Common mistakes:**
   - Calling `json.loads` before verifying. Spot: a `json` call above the verify line.
   - Using `==`. Spot: the last line of `verify_webhook_signature`.
   - Forgetting `isascii()`, so a crafted header raises TypeError and the route answers 500. Spot: the guard lines.
10. **Verify:** `python -c "from app.services.webhooks import sign_webhook, verify_webhook_signature as v; b=b'{}'; print(v(b, sign_webhook(b,'s'), 's'), v(b, 'x', 's'))"`. Pass: prints `True False`.
11. **Known reference issues:** the signature covers the body only. Real providers also sign a timestamp (DESIGN section 12 item 16). Not built.
12. **Recall questions after the stage:**
    1. Why is the check before any database work?
    2. What does the returned boolean for a wrong signature tell an attacker?
    3. Why does the function return False for a missing signature and raise for a missing secret?
    <details><summary>Answer points (tutor only)</summary>1. A forged request must cost nothing: no lock, no write, no logs of its contents. 2. Nothing beyond "wrong"; the comparison takes the same time whatever the input. 3. A missing signature is an input problem (reject); a missing secret is a deployment problem (fail loudly).</details>
13. **Done when:** the verify line prints `True False`, and `test_missing_or_wrong_signature_is_refused_before_any_write` passes once Stage 9.2 is in.

### Stage 9.2: Apply the paid event once

1. **Goal:** `apply_paid_webhook` moves a pending order to `paid` once, writes one `order.paid` outbox event, and returns `paid`, `noop` or `duplicate`.
2. **Files:** `app/services/webhooks.py` (`apply_paid_webhook`, `_parse`), `app/db/models.py` (`WebhookEvent`).
3. **Reference:** `code/app/services/webhooks.py:60-109` (`apply_paid_webhook`; the lock at 75-77, the match at 78-82, the recorded event at 84-85, the transition at 86-92, the outbox row at 94-106), `125-138` (`_parse`); `code/app/db/models.py:85-92` (WebhookEvent).
4. **Concepts to look up:** `select(...).with_for_update()`, `session.begin_nested()` (not used here), `IntegrityError` on a primary key, `update(...).where(status == 'pending')`, `rowcount`.
5. **Concept questions before coding:**
   1. Why match the order's key, amount and currency before recording the event id?
   2. What does the `WHERE status = 'pending'` guard protect if the lock is removed?
   3. Why does a duplicate return a result and not an error?
   <details><summary>Answer key (tutor only)</summary>1. A signed event for the wrong order must not be recorded as seen, or the real event for that order would later read as a duplicate. 2. Two events for one order could both see `pending` and both write `order.paid`. The guard makes only one `UPDATE` win. 3. The provider retries on errors, so a duplicate must succeed quietly; an error would cause endless retries.</details>
6. **Pseudocode:**
   - Verify the signature (Stage 9.1). Raise `WebhookRejected("bad_signature")` on failure.
   - `_parse(body)`: decode JSON; reject non-objects; check each required field's type, with bool rejected for ints; check `type == EVENT_TYPE`.
   - In one session and transaction: select the order `FOR UPDATE`. If missing or the key, amount or currency differ, raise `does_not_match_order`.
   - Add a `WebhookEvent(id=event_id, ...)` and `flush()`. A duplicate id raises IntegrityError: catch it outside the transaction and return "duplicate".
   - Update the order to paid with `WHERE id = ... AND status = 'pending'`. If the rowcount is 0, return "noop".
   - Otherwise `add_outbox_event` with `order.paid`, then return "paid".
7. **Learner writes:**
   - [ ] `_parse(body) -> dict` with the field table.
   - [ ] `apply_paid_webhook(session_factory, body, signature, secret, now) -> str`.
   - [ ] `WebhookEvent` in `app/db/models.py`.
8. **Review checklist (tutor):**
   - The signature check is the first statement, before `_parse` and before any session.
   - The order is locked with `FOR UPDATE` before the match.
   - The mismatch check runs before the `WebhookEvent` insert.
   - The IntegrityError handler is outside the `session.begin()` block.
   - The paid update repeats `status == 'pending'`.
   - A duplicate returns "duplicate" and writes nothing.
9. **Common mistakes:**
   - Recording the event id before the mismatch check. Spot: the insert above the `if` on the order fields.
   - Catching IntegrityError inside the transaction block, so the session is unusable. Spot: `try` inside `with session.begin()`.
   - Writing `order.paid` on every event. Spot: an `add_outbox_event` outside the rowcount check.
10. **Verify:** `pytest tests/test_webhooks.py -q`. Pass: all tests pass. The replay test shows one `order.paid` event after two deliveries.
11. **Known reference issues:** the hosted checkout session and the HTTP webhook route are not wired. The function is tested directly. The paid transition shares the `order.paid` event name with the synchronous checkout path (`services/orders.py`). Only one of the two should run for a given provider (ADR-005).
12. **Recall questions after the stage:**
    1. Which two checks happen before any database write?
    2. Why is `noop` different from `duplicate`?
    3. What makes a replay of a valid event harmless?
    <details><summary>Answer points (tutor only)</summary>1. The signature, then the parse. 2. `duplicate` is the same event id again; `noop` is a new event for an order that is already paid. 3. The event id is the primary key of `payment_webhook_events`, and the paid update only fires from `pending`.</details>
13. **Done when:** `test_webhooks.py` passes in full.

### Phase 9 end

- **Evidence Ledger prompt:** list *Ran & Passed* (`test_webhooks.py`), *Read statically* (the lock and the outbox call in the same transaction), and *Untested* (the HTTP route, the hosted session, and a real provider).
- **Four senior interview questions:**
  1. Why is a redirect back to the site not proof of payment? <details><summary>Hint</summary>Anyone can type the URL. Only a signed server-to-server message counts.</details>
  2. Why sign the raw body? <details><summary>Hint</summary>Re-serialised JSON changes bytes. The signature covers exactly what was sent.</details>
  3. What breaks if the webhook handler is not idempotent? <details><summary>Hint</summary>Providers retry. A second `order.paid` event means a second notification or a second fulfilment.</details>
  4. How would you add a timestamp check? <details><summary>Hint</summary>Sign `timestamp.body`, reject events older than a few minutes, keep the constant-time compare (DESIGN section 12 item 16).</details>

## Phase 10: Publisher confirms (extra)

Delivers the rule that an outbox row is marked published only after the broker confirms the batch. **Done when (PHASES.md P10):** a lost confirm leaves the rows pending, and the next run sends them again with the same `message_id`.

### Stage 10.1: The broker confirm

1. **Goal:** the `Broker` port has `wait_for_confirms()`. `InMemoryBroker` can simulate a lost confirm.
2. **Files:** `app/adapters/broker.py`.
3. **Reference:** `code/app/adapters/broker.py:15-19` (BrokerMessage, with `headers` at 19, which is Stage 12.2); `22-32` (Broker Protocol with `wait_for_confirms` at 32); `36-56` (InMemoryBroker: `fail_confirm_next` at 39, `publish` at 41-52, `wait_for_confirms` at 54-58); `60-82` (RabbitMQBroker stub, with `wait_for_confirms` at 78-79).
4. **Concepts to look up:** `typing.Protocol` method signatures, RabbitMQ publisher confirms (`channel.confirm_delivery()`), at-least-once delivery.
5. **Concept questions before coding:**
   1. What does a publisher confirm tell you that a successful `publish` call does not?
   2. Why must the confirm come before the mark, not after?
   3. What happens to a message that was sent but never confirmed?
   <details><summary>Answer key (tutor only)</summary>1. A `publish` call only hands the message to the client. The confirm says the broker has taken it. 2. If the mark came first, a lost confirm would lose the event. Confirm first means a loss can only become a duplicate. 3. It stays unmarked, so the next run sends it again. The broker may hold two copies; consumers dedupe.</details>
6. **Pseudocode:**
   - `Broker.wait_for_confirms(self) -> None`: block until every message since the last call is taken.
   - `InMemoryBroker`: `fail_confirm_next: bool = False`. `wait_for_confirms`: if the flag is set, clear it and raise `TimeoutError`; otherwise return.
   - `RabbitMQBroker.wait_for_confirms`: raise NotImplementedError (live phase).
7. **Learner writes:**
   - [ ] `wait_for_confirms` on the Protocol, InMemoryBroker and RabbitMQBroker.
   - [ ] The `fail_confirm_next` flag on InMemoryBroker.
8. **Review checklist (tutor):**
   - The flag clears itself after one raise (one-shot, like `fail_next`).
   - The stub raises NotImplementedError and does not return None.
   - `publish` still appends the message before any confirm.
9. **Common mistakes:**
   - Clearing the messages list in `wait_for_confirms`, which hides the duplicate on resend. Spot: any assignment to `messages` in that method.
   - Making the flag never reset, so every later run fails. Spot: the missing reset line.
10. **Verify:** `python -c "from app.adapters.broker import InMemoryBroker; b=InMemoryBroker(); b.fail_confirm_next=True; print('ok')"`. Pass: prints `ok`.
11. **Known reference issues:** `RabbitMQBroker` has no confirm channel yet (live phase). The durable exchange and persistent messages are not built.
12. **Recall questions after the stage:**
    1. Why is `fail_confirm_next` a one-shot flag?
    2. What is the difference between a publish failure and a confirm failure?
    3. Which one can produce a duplicate?
    <details><summary>Answer points (tutor only)</summary>1. It simulates one lost confirm, so the resend can succeed and the test can show recovery. 2. A publish failure means the client never sent it. A confirm failure means the client sent it and does not know whether the broker kept it. 3. The confirm failure: the message may already be in the broker, so the resend is a duplicate.</details>
13. **Done when:** the import check prints `ok`, and Stage 10.2's test passes.

### Stage 10.2: Confirm before mark

1. **Goal:** `OutboxRelay.run_once` publishes the whole batch, waits for the confirm, and only then marks each row.
2. **Files:** `app/services/relay.py` (`run_once`).
3. **Reference:** `code/app/services/relay.py:55-82` (`run_once`: publish loop 66-75 with the failure path, the confirm at 76-77, mark loop at 78-79; the 29 Nov outage and poison branches are in the same function, Stage 17.3). The headers argument (in `_publish`, `relay.py:91-100`) is Stage 12.2.
4. **Concepts to look up:** `if batch:` guard (an empty batch must not wait for confirms), the docstring of `run_once` as the statement of the ordering rule.
5. **Concept questions before coding:**
   1. Why keep the `if batch:` guard before `wait_for_confirms`?
   2. Why is pub/sub published before the confirm, while the mark waits for it?
   3. After a lost confirm, what does the second run's `message_id` look like?
   <details><summary>Answer key (tutor only)</summary>1. An empty batch has nothing to confirm; waiting on the broker for nothing is a wasted round trip and can block the tick. 2. Pub/sub is a live convenience and not durable, so an early update is acceptable; the durable record is the mark, which only follows the confirm. 3. The same string as the first run, because `message_id` is the outbox id.</details>
6. **Pseudocode:**
   - `batch = self._load_batch()`.
   - For each envelope: publish to the broker with `message_id=str(event_id)`; publish to pub/sub.
   - If the batch is non-empty, call `wait_for_confirms()`.
   - For each envelope in the batch: `_mark_published(event_id, now)`.
   - Return `len(batch)`.
7. **Learner writes:**
   - [ ] The rewritten `run_once` with the three phases.
8. **Review checklist (tutor):**
   - No mark happens before `wait_for_confirms` returns.
   - The `if batch:` guard is present.
   - A `TimeoutError` from the confirm propagates out of `run_once`, so the worker tick logs it.
9. **Common mistakes:**
   - Marking inside the publish loop. Spot: a `_mark_published` call above the confirm.
   - Swallowing the confirm exception. Spot: a `try` around `wait_for_confirms`.
10. **Verify:** `pytest tests/test_relay.py -q`. Pass: all four relay tests pass, including `test_missing_confirm_sends_again_and_consumers_see_the_same_id`.
11. **Known reference issues:** pub/sub is published before the confirm, so a live client can see an update the broker has not confirmed. Accepted, because pub/sub is not the record (DESIGN section 12 item 13).
12. **Recall questions after the stage:**
    1. What must be true for a row to be marked published?
    2. What does the test assert about the broker messages after the resend?
    3. Why does the at-least-once rule still hold after this change?
    <details><summary>Answer points (tutor only)</summary>1. The broker confirmed the batch that contains the row. 2. Two broker messages with the same `message_id`, and zero unpublished rows at the end. 3. A crash between the confirm and the mark still resends the row, so the loss case is still impossible.</details>
13. **Done when:** the relay tests pass and the learner can explain the order.

### Phase 10 end

- **Evidence Ledger prompt:** list *Ran & Passed* (`test_relay.py`), *Read statically* (the order of the three phases), and *Untested* (a real broker confirm).
- **Four senior interview questions:**
  1. What does a publisher confirm protect against, and what does it not? <details><summary>Hint</summary>It protects against a lost message after publish. It does not protect against a crash between the confirm and the mark: that is a duplicate, handled by consumers.</details>
  2. Why not use broker transactions instead? <details><summary>Hint</summary>Transactions across a database and a broker need two-phase commit. Confirms plus an outbox avoid it.</details>
  3. What is the cost of waiting for confirms on every batch? <details><summary>Hint</summary>Latency per batch. Batch size and the tick interval set the trade-off (DESIGN section 2 N4).</details>
  4. What does `message_id` buy you across a resend? <details><summary>Hint</summary>Consumers can dedupe on it, so the resend is harmless.</details>

## Phase 11: Notification consumer with an inbox (extra)

Delivers `NotificationConsumer`: each outbox event is notified once, even when the broker redelivers. **Done when (PHASES.md P11):** a redelivery is a duplicate; a failed notification rolls back so the redelivery is handled once; malformed messages are refused and not recorded.

### Stage 11.1: The inbox table and the message check

1. **Goal:** `ConsumedEvent` exists, and `_check` refuses a malformed message before any write.
2. **Files:** `app/db/models.py` (`ConsumedEvent`), `app/services/notifications.py` (`KNOWN_EVENT_TYPES`, `MalformedMessage`, `NotificationConsumer.__init__`, `_check`).
3. **Reference:** `code/app/db/models.py:60-66` (ConsumedEvent); `code/app/services/notifications.py:22` (KNOWN_EVENT_TYPES), `26-27` (MalformedMessage), `30-39` (NotificationConsumer `__init__`), `57-68` (`_check`).
4. **Concepts to look up:** primary key as a dedupe guard, `isinstance(value, bool)` before `int`, `str(event_id) != message_id`, `Callable[[], datetime]` for an injected clock.
5. **Concept questions before coding:**
   1. Why is the primary key the dedupe, and not a `SELECT` first?
   2. Why compare `str(event_id)` with `message_id`?
   3. Why check `isinstance(..., bool)` before `int`?
   <details><summary>Answer key (tutor only)</summary>1. A `SELECT` then `INSERT` has a gap; two workers can both see "not seen". The primary key makes the second insert fail. 2. A message whose body and header disagree is corrupt or forged; refuse it rather than guess which is right. 3. `True` is an `int` in Python, so `event_id: true` would pass as id 1.</details>
6. **Pseudocode:**
   - `ConsumedEvent`: `event_id` integer primary key, `consumed_at` datetime.
   - `_check(message)`: `event_id` must be an int and not a bool; `str(event_id)` must equal `message.message_id`; `event_type` must equal `routing_key` and be in `KNOWN_EVENT_TYPES`; `data` must be a dict. Raise `MalformedMessage` otherwise.
   - `__init__(session_factory, notify, clock)`: store the three.
7. **Learner writes:**
   - [ ] `ConsumedEvent` in `models.py`.
   - [ ] `MalformedMessage`, `KNOWN_EVENT_TYPES`, `NotificationConsumer.__init__`, `_check`.
8. **Review checklist (tutor):**
   - `_check` runs before any session is opened.
   - The bool guard is present for `event_id`.
   - `KNOWN_EVENT_TYPES` matches the three event names the code writes.
9. **Common mistakes:**
   - Reading `event_id` as a string from the header and skipping the int check. Spot: the first check in `_check`.
   - Opening a session before `_check`, so a malformed message writes nothing but still costs a connection. Spot: order of statements.
10. **Verify:** `python -c "from app.services.notifications import NotificationConsumer, MalformedMessage; print('consumer ok')"`. Pass: prints `consumer ok`.
11. **Known reference issues:** the inbox grows with every event. No pruning is built (DESIGN section 12, the live phase).
12. **Recall questions after the stage:**
    1. What is the first check in `_check`, and why?
    2. What happens to a malformed message on the broker side?
    3. Why does the consumer need an injected clock?
    <details><summary>Answer points (tutor only)</summary>1. The `event_id` type check, so the later string comparison cannot be fooled by a bool. 2. The caller nacks or drops it; the consumer records nothing. 3. Tests control `consumed_at`, the same as the other services.</details>
13. **Done when:** the import check prints `consumer ok`.

### Stage 11.2: Handle once, roll back on failure

1. **Goal:** `handle(message)` returns "handled" the first time, "duplicate" on a repeat, and raises (so the caller nacks) when the notification fails.
2. **Files:** `app/services/notifications.py` (`handle`).
3. **Reference:** `code/app/services/notifications.py:41-55` (`handle`); `code/tests/test_notifications.py` (the four tests, including the rollback case).
4. **Concepts to look up:** `session.begin()` as a context manager (rolls back when an exception leaves it), `IntegrityError`, `finally: session.close()`.
5. **Concept questions before coding:**
   1. Why does the notification run inside the same transaction as the inbox insert?
   2. What does an exception from `notify` do to the inbox row?
   3. What is the limit of catching `IntegrityError` around the whole block?
   <details><summary>Answer key (tutor only)</summary>1. So the insert and the notification commit together, or neither does. 2. It rolls back, so the redelivery is handled as new. 3. An `IntegrityError` raised by `notify` itself also reads as a duplicate. Give the notification its own constraint in the live phase.</details>
6. **Pseudocode:**
   - `envelope = _check(message)`.
   - Open a session. Inside `session.begin()`: add `ConsumedEvent(event_id, consumed_at=clock())`; `flush()`; call `notify(envelope)`.
   - Catch `IntegrityError`: return "duplicate".
   - In `finally`, close the session. After the block, return "handled".
7. **Learner writes:**
   - [ ] `handle(message) -> str`.
8. **Review checklist (tutor):**
   - `notify` runs after the flush and inside the transaction block.
   - The `except IntegrityError` is outside the `with session.begin()` block.
   - The session is closed in `finally`, including when `notify` raises.
9. **Common mistakes:**
   - Calling `notify` before the insert, so a redelivery after success notifies twice. Spot: the order of the two statements.
   - Catching `Exception` instead of `IntegrityError`, which swallows a failed notification as a duplicate. Spot: the except type.
10. **Verify:** `pytest tests/test_notifications.py -q`. Pass: all four tests pass.
11. **Known reference issues:** the `IntegrityError` limit in question 3 above. The reference does not separate it.
12. **Recall questions after the stage:**
    1. What does the caller do when `handle` raises?
    2. Why does a second delivery of a handled event not notify?
    3. What is the one case where "duplicate" would be a false answer?
    <details><summary>Answer points (tutor only)</summary>1. It nacks the message so the broker redelivers. 2. The inbox primary key already exists, so the flush fails and the notification is never reached. 3. When `notify` itself hits a unique constraint, which the consumer cannot tell apart.</details>
13. **Done when:** all four consumer tests pass.

### Phase 11 end

- **Evidence Ledger prompt:** list *Ran & Passed* (`test_notifications.py`), *Read statically* (the transaction boundary), and *Untested* (a real redelivery from RabbitMQ).
- **Four senior interview questions:**
  1. How does an inbox differ from an in-memory "seen" set? <details><summary>Hint</summary>The inbox survives a restart and is written in the same transaction as the effect.</details>
  2. Why does the consumer nack a failed message instead of acking it? <details><summary>Hint</summary>An ack removes it. A nack with requeue lets the broker try again.</details>
  3. What is the risk of a message that always fails? <details><summary>Hint</summary>It loops forever. A dead-letter queue and a retry limit are the fix (DESIGN section 12 item 14).</details>
  4. What must be true of the notification side effect for this design to be correct? <details><summary>Hint</summary>It must be transactional with the inbox row, or idempotent on its own key.</details>

## Phase 12: Trace context across the outbox (extra)

Delivers the W3C traceparent helpers, the per-thread span stack in `ListTracer`, and the trace context saved on the outbox row and sent as a broker header. **Done when (PHASES.md P12):** `test_traceparent.py` passes, and the bid event's traceparent reaches the broker header.

### Stage 12.1: The traceparent helpers and the span stack

1. **Goal:** `format_traceparent` and `parse_traceparent` work. `ListTracer.current_traceparent()` returns the innermost span's context, and nested spans share a trace id.
2. **Files:** `app/observability/traceparent.py` (new), `app/observability/tracing.py` (`current_traceparent` on each class, the thread-local stack in `ListTracer`).
3. **Reference:** `code/app/observability/traceparent.py:11-13` (regex and zero ids), `16-20` (format_traceparent), `23-33` (parse_traceparent); `code/app/observability/tracing.py:14` (import), `20` (Protocol method), `27-28` (NoopTracer), `39-41` (`_stack`), `47-49` (`current_traceparent`), `52-61` (`_record`, which pushes and pops the stack).
4. **Concepts to look up:** `re.compile`, `threading.local()`, `secrets.token_hex(16)` and `token_hex(8)`, `contextlib.contextmanager` with `try/finally`, the W3C traceparent format `00-<32>-<16>-<2>`.
5. **Concept questions before coding:**
   1. Why is the open-span stack per thread?
   2. Why does a child span keep its parent's trace id?
   3. Why reject an all-zero trace id?
   <details><summary>Answer key (tutor only)</summary>1. The race tests run threads against one tracer; a shared stack would mix up the spans of two threads. 2. One trace is one unit of work. A child that changed the trace id would split the work across two traces. 3. The W3C spec says an all-zero id is invalid, so it means "no context".</details>
6. **Pseudocode:**
   - `format_traceparent(trace_id, span_id, sampled=True)`: build `00-{trace}-{span}-01` (or `00` for not sampled); call `parse_traceparent` on the result and raise ValueError when it fails.
   - `parse_traceparent(value)`: return None unless `value` is a str that matches the regex and neither id is all zeros; otherwise return `(trace_id, span_id)`.
   - `ListTracer._stack()`: a per-thread list, created on first use.
   - `ListTracer._record`: record the name and attributes; read the parent with `current_traceparent()`; the trace id is `parent[3:35]` when there is a parent, else `secrets.token_hex(16)`; push `format_traceparent(trace_id, secrets.token_hex(8))`; `yield`; pop in `finally`.
7. **Learner writes:**
   - [ ] `format_traceparent` and `parse_traceparent` in `traceparent.py`.
   - [ ] `current_traceparent` on `Tracer` (Protocol), `NoopTracer` and `ListTracer`.
   - [ ] The thread-local stack and the push and pop in `ListTracer._record`.
8. **Review checklist (tutor):**
   - `parse_traceparent` never raises. It returns None for any bad input, including non-strings.
   - The trace id slice is `[3:35]`: 32 characters after `00-`.
   - The pop is in `finally`, so an exception inside the span does not leave a stale parent.
   - `NoopTracer.current_traceparent` returns None.
9. **Common mistakes:**
   - A shared list on the instance, not per thread. Spot: `self._stack = []` without `threading.local`.
   - Forgetting the zero-id check. Spot: the `parse_traceparent` return.
   - Slicing `[3:34]`, which drops the last character of the trace id. Spot: the slice in `_record`.
10. **Verify:** `pytest tests/test_traceparent.py::test_parse_accepts_w3c_and_rejects_bad_values tests/test_traceparent.py::test_nested_spans_share_a_trace_id_and_differ_in_span_id -q`. Pass: both pass.
11. **Known reference issues:** `ListTracer` records only names and attributes for tests. The reference does not export spans. OpenTelemetry and Jaeger are live-phase items (ADR-006).
12. **Recall questions after the stage:**
    1. What does `current_traceparent()` return outside any span?
    2. Why does `ListTracer` push in `_record` and not in `span()`?
    3. What does `parse_traceparent` return for a valid header with a non-hex trace id?
    <details><summary>Answer points (tutor only)</summary>1. None. There is no active context. 2. `span()` returns the generator-based context manager; the push must happen when the `with` block is entered, which is inside `_record`. 3. None. The regex requires lowercase hex, so the value is rejected.</details>
13. **Done when:** both verify tests pass.

### Stage 12.2: The context on the outbox row and the broker header

1. **Goal:** an accepted bid stores the active traceparent on its outbox row. The relay sends it as the `traceparent` header.
2. **Files:** `app/db/models.py` (`OutboxEvent.traceparent`), `app/services/outbox.py` (the `traceparent` parameter), `app/services/bid_events.py` (the `traceparent=` argument in the hook), `app/adapters/broker.py` (the `headers` field and the `headers` parameter), `app/services/relay.py` (the header and the envelope key).
3. **Reference:** `code/app/db/models.py:57` (the column); `code/app/services/outbox.py:22` (parameter), `26` (docstring), `36` (assignment); `code/app/services/bid_events.py:34` (the argument); `code/app/adapters/broker.py:19` (headers field), `29` and `47` (the parameters); `code/app/services/relay.py:70` (the header dict), `142` (the envelope key).
4. **Concepts to look up:** nullable column with `default=None`, keyword-only arguments with defaults, `dict(headers or {})` (copy, never a shared default), `BrokerMessage` frozen dataclass with `field(default_factory=dict)`.
5. **Concept questions before coding:**
   1. Why is `traceparent` nullable?
   2. Why copy `headers` in the broker instead of storing the caller's dict?
   3. Why is the traceparent read inside the span, and not after it closes?
   <details><summary>Answer key (tutor only)</summary>1. Tracing can be off (the no-op tracer returns None). A NULL means no context, not an error. 2. The caller may change its dict after the call; a copy freezes what was sent. 3. Inside the span, the current context is the bid's context. After the span closes, the stack is empty.</details>
6. **Pseudocode:**
   - Add the `traceparent` column (String 55, nullable).
   - `add_outbox_event(..., traceparent=None)`: store it on the row.
   - In `place_bid`, pass `traceparent=tracer.current_traceparent()` to the outbox call, inside the span.
   - In the relay, build `headers = {"traceparent": envelope["traceparent"]}` when the value is set, else `{}`; pass it to `publish`.
   - `_envelope` includes the `traceparent` key.
7. **Learner writes:**
   - [ ] The column and the parameter.
   - [ ] The argument in `place_bid`.
   - [ ] The `headers` parameter and field in the broker.
   - [ ] The header and the envelope key in the relay.
8. **Review checklist (tutor):**
   - The traceparent argument is inside `with tracer.span`.
   - `InMemoryBroker` copies the headers dict.
   - The relay sends no `headers` entry when the value is None.
   - A rejected bid writes no outbox row, so no traceparent is stored for it.
9. **Common mistakes:**
   - Passing the header dict as a mutable default argument. Spot: `headers=dict()` in a signature.
   - Calling `current_traceparent()` after the span has exited. Spot: the argument line's position relative to the `with`.
   - Sending `"traceparent": None` as a header. Spot: the relay's header construction.
10. **Verify:** `pytest tests/test_traceparent.py -q`. Pass: all five tests pass. `test_bid_event_carries_context_to_the_broker_header` shows the stored value equals the header.
11. **Known reference issues:** the context is saved on the outbox row only. The site also stores it on the auction, the close and the provider session. Open (DESIGN section 12 item 12).
12. **Recall questions after the stage:**
    1. Why is the header sent by the relay and not the bid handler?
    2. What is the trace across the gap between the bid and the close in this design?
    3. Why does a no-op tracer leave the outbox traceparent NULL?
    <details><summary>Answer points (tutor only)</summary>1. The relay runs later, in another process, so the context must travel with the row. 2. Not yet linked: the close does not read the bid's traceparent. Only the outbox event carries the bid's context. 3. No context is created, so there is nothing to store. NULL means "not traced".</details>
13. **Done when:** `test_traceparent.py` passes in full.

### Phase 12 end

- **Evidence Ledger prompt:** list *Ran & Passed* (`test_traceparent.py`), *Read statically* (the span boundary of the outbox call), and *Untested* (a real trace backend and the auction and session columns).
- **Four senior interview questions:**
  1. How does a trace survive a gap of hours? <details><summary>Hint</summary>Store the context in the database with the work, and continue it later. Do not keep a span open.</details>
  2. Why is trace context in a header and not in the payload? <details><summary>Hint</summary>The payload is business data. Headers are transport metadata and can be read by the infrastructure.</details>
  3. What must never go into a span attribute? <details><summary>Hint</summary>Names, card data, SQL text, and request bodies (DESIGN section 2 and the scope table, row 74).</details>
  4. What is the cost of tracing every bid? <details><summary>Hint</summary>A row and a few bytes per event, plus span creation time. Sample if the volume grows.</details>

## Phase 13: Decision time after the lock (fix pass, amends Phase 2)

Delivers the change to Phase 2: the row lock, then the clock. Stage 13.1 sets the order in `place_bid`, and Stage 13.2 proves the deadline boundary and the no-bid close. Both amend Stages 2.1 and 2.2, which you have already written. **Done when (PHASES.md P13):** `test_bid_deadline.py` passes, the clock is not read while the lock is held, and `test_closing.py` shows a no-bid close with no winning amount.

### Stage 13.1: Lock first, clock second in `place_bid`

1. **Goal:** in `place_bid`, the first statement in the transaction is the `FOR UPDATE` select, and the only clock read comes after it. A bid that waited for the lock is judged at decision time.
2. **Files the learner creates or edits:** `app/services/bidding.py` (the order of the lock, the clock and the CAS). `app/api/bid_routes.py` only if the route passes a timestamp instead of `clock=container.clock`.
3. **Reference:** `code/app/services/bidding.py:62-69` (the lock at line 64, the clock at line 66, the CAS at lines 68-69). Tests: `code/tests/test_bid_deadline.py` (whole file, the waiting-bid and boundary tests).
4. **Concepts to look up:** `select(...).with_for_update()`, `Session.begin()`, an injected `clock` callable (not a timestamp), `Update.where(...)` with `Auction.ends_at > decided_at`.
5. **Concept questions before coding:**
   1. Why must the clock be read after `FOR UPDATE` returns?
   2. Does the lock decide the winner?
   3. Which time is a bid that waited for the lock judged against?
   <details><summary>Answer key (tutor only)</summary>1. A request that waits for the lock is judged at decision time. Reading early makes a late bid look on time (ADR-004). 2. No. The CAS predicate decides; the lock only orders the transactions so the predicate sees the latest row. 3. The time at which the lock was granted, because `clock()` is read after the lock.</details>
6. **Pseudocode:**
   1. Keep the `FOR UPDATE` select as the first statement inside `session.begin()`.
   2. Call `clock()` once, directly after that select, and store the result as `decided_at`.
   3. Pass `decided_at` to the CAS predicate and to the `Bid` row's `created_at`.
   4. Make no other clock call in `place_bid`, and none in the route.

   <details><summary>View code: bidding.py lines 62-69</summary>

   ```python
   62  with session_factory() as session, session.begin():
   63      ...
   64      session.execute(select(Auction.id).where(Auction.id == auction_id).with_for_update())  # <-- line 64: the lock comes first
   66      decided_at = clock()  # <-- line 66: read only after the lock
   68      result = _compare_and_set(...)  # <-- lines 68-69: the CAS uses decided_at
   ```
   </details>

   <details><summary>Reference fix (try it yourself first)</summary>

   ```python
   66  decided_at = clock()  # <-- changed only if your clock call sits above the lock: move it below line 64
   ```
   </details>

   <details><summary>Full reference code: bidding.py (try it yourself first, then compare)</summary>

   Read `code/app/services/bidding.py` lines 47-93 side by side with your file. The order that matters is lines 62-69.
   </details>
7. **Learner writes:**
   - [ ] the `FOR UPDATE` select as the first statement in the transaction
   - [ ] one `clock()` call after it, stored as `decided_at`
   - [ ] `decided_at` passed to the CAS and to the `Bid` row
8. **Review checklist (tutor):**
   1. The first statement in the transaction is the `FOR UPDATE` select.
   2. Exactly one `clock()` call exists in `place_bid`, and it sits after the lock.
   3. The CAS and the `Bid` row both use `decided_at`.
   4. The route passes `clock=container.clock`, not a timestamp.
   5. A rejected bid still raises after the span closes, as in Stage 2.2.
9. **Common mistakes:**
   - Reading `clock()` above `FOR UPDATE` to save a line. Spot: a `clock()` call above the select.
   - Passing `now=container.clock()` from the route. Spot: a `now=` argument in the route.
   - Comparing `ends_at` with a Python `now` read before the lock. Spot: `ends_at` compared with any value other than `decided_at`.
10. **Verify:** from the learner folder, `pytest tests/test_bid_deadline.py -q`. Pass: the waiting bid is rejected with `auction_ended`, the clock is read once after the lock, and the boundary test passes at -1 ms, 0 and +1 ms.
11. **Known reference issues:** the bid-deadline ordering issue is fixed in the fix pass (see "Known reference issues at a glance"). Nothing is open for this stage.
12. **Recall questions after the stage:**
    1. Why does the lock come before the clock?
    2. Which statement decides the winner?
    3. How long does the waiting-bid test hold the lock, and why does that matter?
    <details><summary>Answer points (tutor only)</summary>1. The clock must be read when the bid is actually decided, not when the request arrived. 2. The CAS predicate, not the lock. 3. About 0.3 s, by design, so the second bid really waits on the lock.</details>
13. **Done when:** `test_bid_deadline.py` passes, and the learner can point to the one `clock()` call and say it comes after the lock.

### Stage 13.2: Prove the boundary and the no-bid close

1. **Goal:** a no-bid auction closes with `winning_amount_minor` as NULL (not 0), and the deadline boundary is proven at -1 ms, 0 and +1 ms.
2. **Files the learner creates or edits:** `app/services/closing.py` (the no-bid branch of the close path only). The tests are not written by the learner: run `tests/test_closing.py` and `tests/test_bid_deadline.py` from the harness.
3. **Reference:** `code/app/services/closing.py:46-55` (the no-bid branch writes NULL); `code/tests/test_closing.py:46-53` (expects `None`); `code/tests/test_bid_deadline.py` (whole file, the boundary cases).
4. **Concepts to look up:** nullable `Mapped[int | None]` columns, `None` versus `0` for a missing amount, `pytest.raises`, the injected clock used by the boundary tests.
5. **Concept questions before coding:**
   1. Why store NULL, not 0, as the winning amount of a no-bid auction?
   2. Which three clock values does the boundary test use?
   3. Why does the SQLite boundary test not prove PostgreSQL's row-lock wait?
   <details><summary>Answer key (tutor only)</summary>1. Zero reads as a real bid of zero. NULL says there is no winner. 2. -1 ms, 0 and +1 ms around the deadline. 3. SQLite serialises writers with `BEGIN IMMEDIATE`, so the lock wait and the re-check of the WHERE after commit never happen (Phase 8 covers that).</details>
6. **Pseudocode:**
   1. In the close path, check whether `highest_bidder_id` is None.
   2. If it is None, write None to `winner_id` and `winning_amount_minor`, and set status to closed.
   3. Leave the rest of the close logic unchanged, including the single `auction.closed` event.

   <details><summary>View code: closing.py lines 46-55</summary>

   ```python
   46  if auction.highest_bidder_id is None:   # <-- line 46: the no-bid branch
   ...
   55  auction.winning_amount_minor = None     # <-- line 55: NULL, not 0
   ```
   </details>

   <details><summary>Full reference code: closing.py (try it yourself first, then compare)</summary>

   Read `code/app/services/closing.py` lines 46-55 and compare with your no-bid branch.
   </details>
7. **Learner writes:**
   - [ ] the no-bid branch of the close path, writing None to `winning_amount_minor`
   - [ ] no other change to the close logic
8. **Review checklist (tutor):**
   1. The no-bid branch writes None, never 0 (`closing.py:46-55`).
   2. The winner and amount columns are nullable in the model from Stage 0.2.
   3. `test_closing.py:46-53` expects None for a no-bid close.
   4. The boundary cases cover -1 ms, 0 and +1 ms.
   5. The learner ran the harness tests, not a hand-written copy.
9. **Common mistakes:**
   - Writing 0 for the winning amount. Spot: `winning_amount_minor = 0` in the no-bid branch.
   - Annotating the winner column without `| None`, so NULL fails on insert. Spot: the annotation in `models.py`.
   - Running only `test_closing.py` and skipping the boundary tests. Spot: the verify line.
10. **Verify:** from the learner folder, `pytest tests/test_closing.py tests/test_bid_deadline.py -q`. Pass: all tests in both files pass.
11. **Known reference issues:** the closing bug (no-bid auction written as 0) is fixed in the fix pass; the reference now writes NULL (see "Known reference issues at a glance"). Nothing is open.
12. **Recall questions after the stage:**
    1. What is the winning amount of an auction that closed with no bids, and why?
    2. What does a boundary test at exactly the deadline prove?
    3. Which test file proves the no-bid close?
    <details><summary>Answer points (tutor only)</summary>1. None (NULL): there is no winner and no amount. 2. The comparison operator is right at the edge: a bid at the deadline is decided on the correct side. 3. `tests/test_closing.py`, the no-bid case at lines 46-53 of the reference.</details>
13. **Done when:** `test_closing.py` and `test_bid_deadline.py` both pass, and the learner can explain why NULL is used.

### Phase 13 end

- **Evidence Ledger prompt:** list *Ran & Passed* (`test_bid_deadline.py`, the three-equal-bid test), *Read statically* (the statement order in `place_bid`), and *Untested* (the PostgreSQL row-lock wait).
- **Four senior interview questions:**
  1. Why read the clock after the lock and not before? <details><summary>Hint</summary>A request that waits for the lock is judged at decision time. Reading early makes a late bid look on time (ADR-004).</details>
  2. Why not decide the deadline in SQL with `now()`? <details><summary>Hint</summary>The database clock and the test clock differ, and tests cannot move it. The injected clock keeps both the decision and the stored time in one place.</details>
  3. Does the lock or the CAS decide the winner? <details><summary>Hint</summary>The CAS predicate decides. The lock only orders the transactions so the predicate sees the latest row.</details>
  4. What does the SQLite test not prove? <details><summary>Hint</summary>PostgreSQL's row-lock wait and the re-check of the WHERE after commit. Phase 8 covers that.</details>

## Phase 14: Scope discipline (fix pass)

Delivers the scope table against the site page, and one ADR per stack swap. **Done when (PHASES.md P14):** every site row has a status, and every out-of-scope row has a reason.

### Stage 14.1: Read the source page and fill the scope table

1. **Goal:** you can take any row of the site page and find where it is covered, or why it is out of scope.
2. **Files:** `docs/DESIGN.md` (the section "Scope from the site page"). The learner's copy of this file, in the learner folder.
3. **Reference:** `code/` has no scope file. Use `docs/DESIGN.md` section "Scope from the site page" (81 rows: 34 covered, 15 added, 32 out of scope, recounted in the second audit) as the answer key. Read the three site pages in `balajiraghuram92.github.io/AWS-Capstone/live-auction-setup/`, `live-auction-build/` and `live-auction-ship/` first.
4. **Concepts to look up:** traceability matrix, "out of scope" with a reason, the difference between "covered" and "tested".
5. **Concept questions before coding:**
   1. Which three reasons justify an out-of-scope row in this repo?
   2. What is the difference between "covered by design" and "covered by a test"?
   3. Why does each row need a file or a reason and not just a status?
   <details><summary>Answer key (tutor only)</summary>1. UI work, a paid third-party surface, or live infrastructure (plus a decision already recorded in an ADR). 2. A design row names a reason the code is correct; a test row names a test that fails if it is not. Both need a row, but the second is stronger. 3. A status with no file cannot be checked; the reviewer has to redo the work.</details>
6. **Pseudocode:**
   - For each site item, in page order: write one row with the item, the file or phase that covers it, and a status (covered, added, or out of scope with a reason).
   - Count the statuses at the end. Check that the counts add up to the row count.
   - Open each "added" row's file and confirm it exists.
7. **Learner writes:**
   - [ ] The table, one row per site item.
   - [ ] The counts line.
8. **Review checklist (tutor):**
   - Every row has a status. No row says "etc." or "as needed".
   - Each out-of-scope reason names one of the three allowed causes.
   - Each "added" row names a file that exists in the folder.
   - The counts add up to the number of rows.
9. **Common mistakes:**
   - Marking UI work as "covered" because the API exists. Spot: a row whose file is a route, for a page item.
   - Counting "etc." rows as one. Spot: a row with a list in it.
10. **Verify:** `grep -c "^| [0-9]" docs/DESIGN.md` in the learner folder counts the rows. Then `ls` each "added" file.
11. **Known reference issues:** none. The table is the answer key.
12. **Recall questions after the stage:**
    1. Name one row you would move from out of scope to covered, and what it would take.
    2. Why does the table cite the site page and not your memory of it?
    3. What would you check first if a reviewer disagrees with one status?
    <details><summary>Answer points (tutor only)</summary>1. Any row with a small, testable backend part (for example the health route) can move if you write the code and the test. 2. Memory drifts; the page is the source the scope is measured against. 3. The reason and the file: is the reason one of the three allowed causes, and does the file exist?</details>
13. **Done when:** the counts line matches the row count, and every "added" file exists.

### Stage 14.2: One ADR per stack swap

1. **Goal:** every swap from the site (Node, Docker, Socket.IO, Mock Stripe, Jaeger) has an ADR entry with a reason.
2. **Files:** `docs/adr/ADR-006-scope-and-stack-swaps.md`.
3. **Reference:** `docs/adr/ADR-006-scope-and-stack-swaps.md` (the table of swaps, with the reason for each). Read it after you have written your own table.
4. **Concepts to look up:** architecture decision record (context, decision, alternatives, consequences), "swap" versus "gap".
5. **Concept questions before coding:**
   1. What is the difference between a swap and a gap?
   2. Why write the alternatives table even when there is one option?
   3. Which swap in ADR-006 would you reverse first, and why?
   <details><summary>Answer key (tutor only)</summary>1. A swap is a deliberate replacement with a reason; a gap is missing work. 2. It records what was rejected, so a reader does not reopen the choice. 3. Any answer with a reason is valid. A good answer names the swap, the trigger, and the test that would change.</details>
6. **Pseudocode:**
   - One row per site technology: the site choice, our choice, and why.
   - A consequences section with the cost of each swap.
7. **Learner writes:**
   - [ ] The swap table.
   - [ ] The consequences list.
8. **Review checklist (tutor):**
   - Every site technology in the scope table has a swap row or an out-of-scope row that names it.
   - Each reason is a reason, not a restatement of the choice.
9. **Common mistakes:**
   - Writing "we chose X because it is better". Spot: a reason with no trade-off.
10. **Verify:** `grep -c "^| " docs/adr/ADR-006-scope-and-stack-swaps.md` counts the table rows (header included).
11. **Known reference issues:** the scope rows that mention live infrastructure point at ADR-005 and ADR-006 as their reason. Keep those links working.
12. **Recall questions after the stage:**
    1. Why is the Python stack in ADR-006 a swap and not a gap?
    2. What does the "no UI" decision cost?
    3. Which ADR covers the outbox, and which covers the webhook?
    <details><summary>Answer points (tutor only)</summary>1. It is a deliberate choice of language and framework for this learner, with the same ideas kept. 2. The page cannot be checked by a user in this pass; the API is the only surface. 3. ADR-001 for the outbox and ADR-005 for the webhook, inbox and trace context.</details>
13. **Done when:** every site technology appears in the ADR or the scope table with a reason.

### Phase 14 end

- **Evidence Ledger prompt:** list *Ran & Passed* (the row count and the file-exists checks), *Read statically* (the swap reasons), and *Untested* (the site pages' interactive parts).
- **Four senior interview questions:**
  1. How do you prove a scope table is complete? <details><summary>Hint</summary>Every row of the source has a row here. Count both and compare. Re-read the source page once more.</details>
  2. When is out of scope the right answer? <details><summary>Hint</summary>UI work, a paid third-party surface, live infrastructure, or a decision recorded in an ADR, with the reason on the row.</details>
  3. What is the risk of a scope table that nobody checks? <details><summary>Hint</summary>It drifts from the code. Each "added" row needs a file and a test that a reviewer can run.</details>
  4. Why write a separate ADR for each swap? <details><summary>Hint</summary>A future reader can see what was rejected and why, without reopening the whole design.</details>

## Phase 15: Retry limit and dead letters (extra, open-items pass, 27 Nov)

Delivers a bounded retry for the outbox relay and a parked table for rows that never publish (ADR-007). **Done when (PHASES.md P15):** a row that fails `max_attempts` times is parked, and the healthy rows behind it still publish.

### Stage 15.1: Count the failures per row

1. **Goal:** each failed publish adds one to the row's `attempts` and stores `last_error` in one transaction. A row below the limit is counted and stays eligible for the next run. Parking comes in Stage 15.2.
2. **Files:** `app/db/models.py` (`OutboxEvent.attempts`, `last_error`, `dead_lettered_at` as columns), `app/services/relay.py` (the `max_attempts` parameter and the failure path in the publish loop, plus the counting part of `_record_failure`).
3. **Reference:** `code/app/db/models.py:58-61` (the new columns); `code/app/services/relay.py:29` (`DEFAULT_MAX_ATTEMPTS`), `41` (the `max_attempts` parameter), `72-73` (the failure path in `run_once`), `116-135` (`_record_failure`, read the counting part first). Test: `code/tests/test_relay.py:128-144` (a failure below the limit only counts an attempt).
4. **Concepts to look up:** bounded retry, poison message, `session.begin()` around a counter update, a bare `raise` to re-raise, a select by primary key.
5. **Concept questions before coding:**
   1. Why store `attempts` on the outbox row and not only in a dead-letter table?
   2. Why is the failure recorded before the exception is re-raised?
   3. Why does one failed publish not park a row?
   <details><summary>Answer key (tutor only)</summary>1. The counter has to survive between runs, and a dead-letter row exists only after the limit is reached. 2. The count is written in its own transaction and survives. The re-raise still lets the worker tick log the error. 3. Parking happens only at the limit (three tries in `test_poison_row_is_dead_lettered_and_the_rest_still_publish`), so one blip does not park a good event.</details>
6. **Pseudocode:**
   1. In the publish loop, wrap one row's publish in a try block.
   2. On an exception, call `_record_failure` for that row, then re-raise.
   3. In `_record_failure`, inside one `session.begin()`: load the row, add one to `attempts`, and store the error text in `last_error`.
   4. Do not add the parking branch here. Stage 15.2 adds it.

   <details><summary>Full reference code: relay.py and models.py (try it yourself first, then compare)</summary>

   Read `code/app/db/models.py` lines 58-61 and `code/app/services/relay.py` lines 29, 41, 72-73 and 116-135. Compare the counting part of `_record_failure` with yours.
   </details>
7. **Learner writes:**
   - [ ] the three columns (`attempts`, `last_error`, `dead_lettered_at`) on `OutboxEvent` in `app/db/models.py`
   - [ ] the `max_attempts` parameter with a default
   - [ ] the failure path in the publish loop and the counting part of `_record_failure`
   - [ ] confirm `test_a_failure_below_the_limit_only_counts_an_attempt` runs green (the harness supplies it)
8. **Review checklist (tutor):**
   1. The counter and the stored error are written in one transaction.
   2. The exception is re-raised after the failure is recorded, so the worker tick logs it.
   3. A failure below the limit leaves `dead_lettered_at` empty.
   4. The counting code runs per row, not once per batch.
9. **Common mistakes:**
   - Counting attempts in memory. A restart resets the count. Spot: no column write in the failure path.
   - Swallowing the exception after recording. The worker tick never logs it. Spot: no `raise` in the except branch.
10. **Verify:** from the learner folder, `pytest tests/test_relay.py::test_a_failure_below_the_limit_only_counts_an_attempt -q`. Pass: 1 passed.
11. **Known reference issues:** none for the counting part. The broker-outage issue that comes with counting per row is covered in Stage 15.2.
12. **Recall questions after the stage:**
    1. What does `attempts` hold after two failed publishes of the same row, and is the row still eligible?
    2. Why is the counter in the database and not on the relay object?
    3. Why does the exception still reach the worker after it is recorded?
    <details><summary>Answer points (tutor only)</summary>1. 2, with `last_error` holding the latest text, and yes: the row is below the limit, so the next run takes it. 2. A restart clears in-memory counts; the database keeps them. 3. So the worker tick can log it, and the loop continues.</details>
13. **Done when:** `test_a_failure_below_the_limit_only_counts_an_attempt` passes, and a failed row shows `attempts` of 1 and a `last_error` in the database.

### Stage 15.2: Park the poison row and skip parked rows

1. **Goal:** a row that reaches `max_attempts` gets `dead_lettered_at` and one `outbox_dead_letters` row, and `_load_batch` never loads parked rows. The healthy rows behind a poison row still publish.
2. **Files:** `app/db/models.py` (the `DeadLetter` class), `app/services/relay.py` (the parking branch of `_record_failure`, the filter in `_load_batch`).
3. **Reference:** `code/app/db/models.py:64-73` (`DeadLetter`); `code/app/services/relay.py:102-114` (`_load_batch`, which skips parked rows), `116-135` (`_record_failure`, the parking branch). Test: `code/tests/test_relay.py:104-127` (the poison row).
4. **Concepts to look up:** `session.add`, `where(... .is_(None))` in SQLAlchemy, a dead-letter queue, poison rows and head-of-line blocking, the primary key of `DeadLetter` (`outbox_event_id`).
5. **Concept questions before coding:**
   1. Why does one failing row block the rows behind it in this relay?
   2. Why is a parked row still counted by `unpublished_count`?
   3. Why should the counter and the parking happen in one transaction?
   <details><summary>Answer key (tutor only)</summary>1. Rows go out in id order and the first failed publish raises, so the batch stops there. 2. It is still unpublished, so an operator sees it in the backlog count. 3. Otherwise a row can be at the limit but not parked, or parked without its count.</details>
6. **Pseudocode:**
   1. In `_record_failure`, inside the same transaction as the counter, check whether `attempts` has reached `max_attempts`.
   2. If it has, set `dead_lettered_at` on the row and insert one `DeadLetter` row with the event id, the attempt count and the last error.
   3. In `_load_batch`, add `dead_lettered_at IS NULL` to the SQL filter.
   4. Keep the healthy-row publish path unchanged. Re-drive is not built here; Stage 17.3 adds it.

   <details><summary>Full reference code: relay.py and models.py (try it yourself first, then compare)</summary>

   Read `code/app/db/models.py` lines 64-73 and `code/app/services/relay.py` lines 102-114 and 116-135. Compare the parking branch and the filter with yours.
   </details>
7. **Learner writes:**
   - [ ] `DeadLetter` in `app/db/models.py`, with the outbox event id as its primary key
   - [ ] the parking branch in `_record_failure`
   - [ ] the `dead_lettered_at IS NULL` filter in `_load_batch`
   - [ ] confirm `test_poison_row_is_dead_lettered_and_the_rest_still_publish` runs green (the harness supplies it)
8. **Review checklist (tutor):**
   1. The counter, the parking and the `DeadLetter` insert share one transaction.
   2. Parked rows are excluded by the SQL filter in `_load_batch`, not by a Python `if` after loading.
   3. The four healthy rows behind the poison row still publish in the same run.
   4. The `DeadLetter` row keeps the last error text and the attempt count.
9. **Common mistakes:**
   - Parking on the first failure. A single broker blip parks a good event. Spot: the limit compared to 1.
   - Filtering parked rows with a Python `if` inside the loop. Spot: `if row.dead_lettered_at` in the loop instead of the WHERE clause.
   - Counting a broker outage against every row in the batch. Spot: the outage path; the fix is in Stage 17.3.
10. **Verify:** from the learner folder, `pytest tests/test_relay.py -q`. Pass: the poison-row test, the Stage 15.1 counting test and the three older relay tests all pass.
11. **Known reference issues:** a broker outage counts against every row in the batch, so five failed ticks can park a whole batch. ADR-007 records this. Stage 17.3 replaces it with a broker-wide circuit. Until then, nothing re-drives a parked row.
12. **Recall questions after the stage:**
    1. What happens to the healthy rows after a poison row is parked?
    2. Who reads `outbox_dead_letters`, and what would they do?
    3. Why is there no backoff timer at this stage?
    <details><summary>Answer points (tutor only)</summary>1. They publish on the next run, because the parked row is excluded from the batch. 2. An operator, who fixes the payload or the row. No re-drive command exists until Stage 17.3. 3. The worker tick is the only delay here. Stage 17.2 adds the backoff.</details>
13. **Done when:** `test_relay.py` passes, and a parked row shows an attempt count and a last error.

### Phase 15 end

- **Evidence Ledger prompt:** list *Ran & Passed* (`test_relay.py`, after a learner run), *Read statically* (the failure path and the filter), and *Untested* (a real broker outage and the re-drive).
- **Four senior interview questions:**
  1. How do you stop one bad message from blocking the queue? <details><summary>Hint</summary>Bound the attempts per row and park the row. Keep the counter in the same transaction as the row.</details>
  2. What is the cost of a broker outage under a per-row limit? <details><summary>Hint</summary>Every row in the batch takes an attempt, so a long outage parks rows that were fine. The fix is to count only row-level errors.</details>
  3. How would you re-drive a parked row safely? <details><summary>Hint</summary>Reset the parked flag and the counter in one transaction, and rely on the consumer's dedupe by event_id.</details>
  4. Why is a dead-letter table better than a log line? <details><summary>Hint</summary>It is queryable, it keeps the payload and the error, and it survives log rotation.</details>

## Phase 16: Doorbell, webhook route and role-based payment view (extra, open-items pass, 27 Nov)

Delivers three backend pieces from the site scope: pub/sub sends a doorbell, not the payload (Part 4); the signed webhook is an HTTP route (Part 7); the payment view shows each role only what it should see (Part 7). **Done when (PHASES.md P16):** `test_relay.py`, `test_webhook_route.py` and `test_payment_view.py` pass.

### Stage 16.1: The doorbell

1. **Goal:** a subscriber learns that an auction changed, but does not receive the price. It re-reads the state over HTTP.
2. **Files:** `app/services/relay.py` (`_doorbell`, called from `_publish`).
3. **Reference:** `code/app/services/envelope.py:14-22` (`doorbell`: ids and type only), `91-100` (`_publish`: the broker gets the full envelope, pub/sub gets the doorbell). Test: `code/tests/test_relay.py` (`test_pubsub_receives_live_update_through_subscription`, which asserts there is no `data` key).
4. **Concepts to look up:** doorbell (invalidation signal) versus payload, a single source of truth, re-fetch on event.
5. **Concept questions before coding:**
   1. Why should a live event carry no price?
   2. Why does the broker still get the full envelope?
   3. What does a page do if it misses one doorbell?
   <details><summary>Answer key (tutor only)</summary>1. A missed or duplicated event could then show a wrong price. The database stays the only truth. 2. The notification consumer needs `data` to write the notification. 3. Nothing is lost if the next event or a reload re-reads the state.</details>
6. **Pseudocode:**
   - Build a dict with `event_id`, `event_type`, `aggregate_type`, `aggregate_id`, and nothing else.
   - Publish that dict to pub/sub. Publish the full envelope to the broker, as before.
7. **Learner writes:**
   - [ ] `_doorbell` and the change in `_publish`.
   - [ ] The assertion that the pub/sub body has no `data` key.
8. **Review checklist (tutor):**
   - The pub/sub body has no price, no bidder and no amount.
   - The broker message is unchanged, so the notification consumer still works.
9. **Common mistakes:**
   - Publishing `envelope` to pub/sub and calling it a doorbell. Spot: a `data` key in the body.
10. **Verify:** `pytest tests/test_relay.py::test_pubsub_receives_live_update_through_subscription -q`. Pass: 1 pass.
11. **Known reference issues:** the React page and Socket.IO transport are not built (ADR-006). The doorbell is tested at the pub/sub port only.
12. **Recall questions after the stage:**
    1. Which message does the notification consumer read, and why does it need the full one?
    2. What would break if the doorbell carried the amount?
    3. How would a page recover from a dropped socket?
    <details><summary>Answer points (tutor only)</summary>1. The broker message, since it has `data`. 2. A stale or duplicated event could show a wrong price. 3. It re-reads the auction over HTTP on reconnect (site Part 4).</details>
13. **Done when:** the doorbell test passes and the broker test still reads `data`.

### Stage 16.2: The signed webhook HTTP route

1. **Goal:** the provider can POST a signed event to the API, and the route applies it only when the signature and the order match.
2. **Files:** `app/api/checkout_routes.py` (`payment_webhook`), `app/core/config.py` (`payment_webhook_secret`).
3. **Reference:** `code/app/api/checkout_routes.py:56-69` (the route: missing secret is 503, the raw body, the signature header, `WebhookRejected` is 400); `code/app/core/config.py:20` and `41` (`PAYMENT_WEBHOOK_SECRET`). Tests: `code/tests/test_webhook_route.py` (four tests).
4. **Concepts to look up:** raw-body signing, constant-time comparison, fail closed (503 without a secret), `run_in_threadpool` in an async route.
5. **Concept questions before coding:**
   1. Why read `request.body()` and not the parsed JSON?
   2. Why answer 503 when the secret is missing, and not 200 with nothing done?
   3. Why does a duplicate answer 200?
   <details><summary>Answer key (tutor only)</summary>1. Re-serialising changes the bytes, so the HMAC no longer matches. 2. Fail closed: a missing secret means the route cannot prove anything. 3. The provider stops retrying on 200, and the event is already applied.</details>
6. **Pseudocode:**
   - If the secret is not set, answer 503.
   - Read the raw body and the signature header.
   - Run `apply_paid_webhook` in a thread. Map `WebhookRejected` to 400, and return the outcome.
7. **Learner writes:**
   - [ ] The route and the 503 check.
   - [ ] One test for a signed replay and one for a bad signature.
8. **Review checklist (tutor):**
   - The signature is checked before any database work.
   - The route never returns 200 for a bad signature.
9. **Common mistakes:**
   - Using `request.json()`. Spot: the signature check fails on valid events.
   - Blocking the event loop with the database call. Spot: no `run_in_threadpool`.
10. **Verify:** `pytest tests/test_webhook_route.py -q`. Pass: 4 pass.
11. **Known reference issues:** timestamped signatures (DESIGN section 12, item 16) are not checked. The provider session is not created in this code.
12. **Recall questions after the stage:**
    1. What does a valid replay return, and why is that safe?
    2. Which header carries the signature in this code?
    3. Where would timestamp checking go?
    <details><summary>Answer points (tutor only)</summary>1. `duplicate`, which changes nothing and answers 200. 2. `x-payment-signature`. 3. Before `apply_paid_webhook`, against the signed timestamp and the current clock.</details>
13. **Done when:** the four route tests pass.

### Stage 16.3: The role-based payment view

1. **Goal:** the winner sees the amount and the status; the seller sees only the status; anyone else sees that there is nothing for them.
2. **Files:** `app/services/payment_view.py` (new), `app/api/checkout_routes.py` (`payment`).
3. **Reference:** `code/app/services/payment_view.py:18-36` (`payment_view`); `code/app/api/checkout_routes.py:72-81` (the route). Tests: `code/tests/test_payment_view.py`.
4. **Concepts to look up:** least information per role, a read model, authorisation by identity from the request only.
5. **Concept questions before coding:**
   1. Why must the seller not see the amount?
   2. Where does the user identity come from, and why not from the body?
   3. What should a stranger get back?
   <details><summary>Answer key (tutor only)</summary>1. The site asks for status only, so the seller learns when the buyer has paid, and nothing about money. 2. From `X-User-Id` (the stand-in for real auth). A body field could be forged. 3. `{"role": "none"}`, with no status and no amount.</details>
6. **Pseudocode:**
   - Load the auction and its order.
   - If the user is the winner, return status, amount and `can_pay`.
   - If the user is the seller, return status only (`awaiting_payment` or `paid`).
   - Otherwise return `{"role": "none"}`.
7. **Learner writes:**
   - [ ] `payment_view` with the three branches.
   - [ ] Tests for the winner, the seller and a stranger.
8. **Review checklist (tutor):**
   - The seller's dict has no `amount_minor` key.
   - A stranger's dict has no status key.
9. **Common mistakes:**
   - Returning the whole order row to every role. Spot: `amount_minor` in the seller's answer.
10. **Verify:** `pytest tests/test_payment_view.py -q`. Pass: 3 pass.
11. **Known reference issues:** the React page that reads this view is not built (ADR-006).
12. **Recall questions after the stage:**
    1. What does the winner see before any payment?
    2. What changes for the seller after the webhook marks the order paid?
    3. Why is the view a read model and not a write?
    <details><summary>Answer points (tutor only)</summary>1. `not_started`, the amount, and `can_pay: true`. 2. Status changes from `awaiting_payment` to `paid`, and nothing else is added. 3. The order is written by the checkout and webhook services only.</details>
13. **Done when:** the three role tests pass.

### Phase 16 end

- **Evidence Ledger prompt:** list *Ran & Passed* (`test_relay.py`, `test_webhook_route.py`, `test_payment_view.py`, after a learner run), *Read statically* (the doorbell and the route), and *Untested* (a real provider webhook, and the React page).
- **Four senior interview questions:**
  1. Why should a realtime event carry no data? <details><summary>Hint</summary>A doorbell cannot show a stale or wrong value. The page re-reads the database.</details>
  2. How do you make a webhook endpoint safe to replay? <details><summary>Hint</summary>Check the signature on the raw bytes, record the event id once, and make the state change conditional on the current status.</details>
  3. What does a role-based view protect against? <details><summary>Hint</summary>Over-sharing: a seller learning the buyer's amount or card details.</details>
  4. What would you add before using the webhook in production? <details><summary>Hint</summary>A signed timestamp with a window, a real secret store, and a metric for rejected signatures.</details>

## Phase 17: Replay protection and retry backoff (extra, 28 Nov build pass)

Delivers: a webhook timestamp check with a 5-minute tolerance (Stage 17.1), exponential, capped retry backoff for the relay with a fake clock (Stage 17.2), and a broker-wide outage circuit with a re-drive for parked rows (Stage 17.3, DESIGN section 12 item 18, 29 Nov). Owner decisions, 28 Nov 2026: reference defaults, learner may change (DESIGN section 12, items 14 and 16). Done when: `pytest -q` passes with the new tests and the numbers in each stage hold.

### Stage 17.1: The webhook timestamp check

1. **Goal:** an event more than 5 minutes old, or more than 5 minutes ahead of the receiver's clock, is refused with `stale_timestamp` or `future_timestamp` before any database work.
2. **Files the learner creates or edits:** `app/services/webhooks.py` (`REPLAY_TOLERANCE` at `:35`, the call at `:71`, `_check_timestamp` at `:112-122`). Tests: `tests/test_webhook_replay.py`.
3. **Reference:** `code/app/services/webhooks.py:35` (`REPLAY_TOLERANCE`), `70-71` (the `_parse` and `_check_timestamp` calls), `112-122` (`_check_timestamp`); `code/tests/test_webhook_replay.py` (the five-minute boundary tests).
4. **Concepts to look up:** `datetime.fromtimestamp(..., tz=timezone.utc)`, naive UTC in the database, `timedelta` comparison, why the check goes after the signature.
5. **Concept questions before coding:**
   1. Why is `sent_at` inside the body and not in a header?
   2. Why check the timestamp after the signature?
   3. Why does a replay inside 5 minutes still do nothing?
   <details><summary>Answer key (tutor only)</summary>

   1. The HMAC covers the body, so a signed `sent_at` cannot be changed by a replayer. A header outside the body would need its own signature.
   2. An unsigned body could carry any time. The check only means something once the signature passes (`webhooks.py:70-71`).
   3. The event id is the primary key of `payment_webhook_events`, so the second insert fails and returns `duplicate` (Stage 9.2).
   </details>
6. **Pseudocode:**
   1. Add `sent_at` (int) to the required fields in `_parse`.
   2. In `apply_paid_webhook`, after `_parse`, call `_check_timestamp(event["sent_at"], now)`.
   3. In `_check_timestamp`, convert the integer to a naive UTC datetime. Refuse a value that does not convert.
   4. Compute the skew. Refuse when it is more than the tolerance behind, or more than it ahead.

   <details><summary>View code: webhooks.py lines 66-74</summary>

   ```python
   66  if not verify_webhook_signature(body, signature, secret):
   67      raise WebhookRejected("bad_signature")
   68  event = _parse(body)
   69  with session_factory() as session:   # <-- line 69 in the old order; the check now sits before it
   70 ...
   ```
   </details>

   <details><summary>Reference fix (try it yourself first)</summary>

   ```python
   71  _check_timestamp(event["sent_at"], now)  # <-- changed: before any database work
   ```
   </details>

   <details><summary>Full reference code: webhooks.py (try it yourself first, then compare)</summary>

   Read `code/app/services/webhooks.py` in full. The changed parts are `REPLAY_TOLERANCE` (line 35), the `sent_at` entry in `_REQUIRED_FIELDS`, the call at line 71, and `_check_timestamp` at lines 112-122.
   </details>
7. **Learner writes:**
   - [ ] `_check_timestamp` and its call
   - [ ] the `sent_at` field in the body builder of your test
8. **Review checklist (tutor):**
   1. The check is after `verify_webhook_signature` and before `session_factory()` (`webhooks.py:66-71`).
   2. The boundary is inclusive: exactly 5 minutes is accepted (`test_webhook_replay.py::test_event_exactly_five_minutes_old_is_accepted`).
   3. An unreadable timestamp is `malformed`, not a crash (`:118-120`).
   4. A stale replay writes no row to `payment_webhook_events`.
   5. A future timestamp beyond the same tolerance is refused as `future_timestamp`.
9. **Common mistakes:**
   - Using `datetime.timestamp()` on the naive datetime. Spot: the result is off by the machine's timezone offset.
   - Comparing with `>=`. Spot: the exact-5-minute test fails.
   - Putting the check before the signature. Spot: `test_timestamp_is_checked_after_the_signature` fails.
10. **Verify:** from the learner folder, `pytest -q tests/test_webhook_replay.py tests/test_webhooks.py tests/test_webhook_route.py`. Expect the replay file's 6 tests, and every older webhook test, to pass.
11. **Known reference issues:** the provider's own timestamp header is not modelled. A real provider signs differently (DESIGN section 12 item 16).
    **Teaching-tip exercise:** write down what a 4-minute-old replay could still do, given the primary key check. Keep it in your notes.
12. **Recall questions after the stage:**
    1. Why is the tolerance 5 minutes and not 1 hour?
    2. What happens to a stale event's row in `payment_webhook_events`?
    3. Which check runs first, the signature or the timestamp?
    <details><summary>Answer points (tutor only)</summary>

    1. A short window limits the replay time, while allowing for clock skew between provider and receiver. The number is a reference default (DESIGN section 12 item 16).
    2. Nothing is written, because the check runs before the insert.
    3. The signature. An unsigned timestamp proves nothing.
    </details>
13. **Done when:** the six replay tests pass, and the stale replay writes no row.

### Stage 17.2: Exponential, capped backoff for the relay

1. **Goal:** a failed row waits 1, 2, 4, 8, 16, 32, then 60 seconds (never more) before its next try, and the rows behind it still publish. Tests use a fake clock.
2. **Files the learner creates or edits:** `app/services/backoff.py` (the whole file, 19 lines: `BASE_SECONDS`, `CAP_SECONDS`, `retry_delay_seconds`), `app/db/models.py` (the `next_attempt_at` column, the line after `dead_lettered_at`), `app/services/relay.py` (`_load_batch(now)` at `:80-92`, and the `else` branch at `:112-113`). Tests: `tests/test_backoff.py`.
3. **Reference:** `code/app/services/backoff.py:1-19` (the whole file); `code/app/services/relay.py:102-114` (`_load_batch`, with the `next_attempt_at` filter) and `135` (the `next_attempt_at` assignment); `code/app/db/models.py:61` (the column); `code/tests/test_backoff.py` (the fake-clock tests).
4. **Concepts to look up:** `2 ** n`, `min` for a cap, `or_` in SQLAlchemy, `timedelta(seconds=...)`, fake clocks (pass `now` in; never read the wall clock).
5. **Concept questions before coding:**
   1. Why is the cap needed, if the default limit is 5 attempts?
   2. Why does the relay take `now` as an argument?
   3. Why does a row in backoff not block the rows behind it?
   <details><summary>Answer key (tutor only)</summary>

   1. With a higher limit the delay would double past any useful wait. The cap bounds it at 60 s. With the default 5 attempts the cap is never reached (1+2+4+8+16).
   2. The tests can move time forward without sleeping. The worker passes the container clock (`worker.py:38`).
   3. `_load_batch` filters by `next_attempt_at`, so the waiting row is not loaded.
   </details>
6. **Pseudocode:**
   1. In `retry_delay_seconds`, refuse `attempts` below 1 with `ValueError`.
   2. Return the cap when the exponent is too large. Otherwise return `min(BASE * 2**(attempts-1), CAP)`.
   3. In `_record_failure`, below the limit, set `next_attempt_at = now + delay`.
   4. In `_load_batch`, load only rows where `next_attempt_at` is empty or not after `now`.

   <details><summary>View code: relay.py lines 102-109 and 133-135</summary>

   ```python
   102  def _load_batch(self, now: datetime) -> list[dict[str, Any]]:
   109          or_(OutboxEvent.next_attempt_at.is_(None), OutboxEvent.next_attempt_at <= now),
   ...
   135  row.next_attempt_at = now + timedelta(seconds=retry_delay_seconds(row.attempts))
   ```
   </details>

   <details><summary>Reference fix (try it yourself first)</summary>

   ```python
   135  row.next_attempt_at = now + timedelta(seconds=retry_delay_seconds(row.attempts))  # <-- changed: the backoff sets the next try
   ```
   </details>

   <details><summary>Full reference code: backoff.py and relay.py (try it yourself first, then compare)</summary>

   Read `code/app/services/backoff.py` (19 lines) and `code/app/services/relay.py` (144 lines). The changed parts are the whole of `backoff.py`, `_load_batch` at `:102-109` and the `else` branch at `:134-135`.
   </details>
7. **Learner writes:**
   - [ ] `backoff.py` (the whole file)
   - [ ] the column in `models.py`, the filter in `_load_batch`, the `else` branch in `_record_failure`
   - [ ] the fake-clock tests in `tests/test_backoff.py`
8. **Review checklist (tutor):**
   1. The delay sequence in `test_fake_clock_walks_the_schedule_and_stops_at_the_cap` is `[1, 2, 4, 8, 16, 32, 60]`.
   2. `attempts` 0 raises `ValueError` (`test_zero_or_negative_attempts_have_no_delay`).
   3. `test_a_row_in_backoff_does_not_block_the_rows_behind_it` shows the second row out at +0.5 s.
   4. `retry_delay_seconds` never computes `2**50` as a number (the guard at `backoff.py:17`).
9. **Common mistakes:**
   - Forgetting the cap. Spot: the 7th delay is 64, not 60.
   - Filtering by `next_attempt_at < now`. Spot: a row due at exactly `now` is skipped.
   - Tests that reuse one `now`. Spot: the poison-row test fails, because the row is still waiting.
10. **Verify:** from the learner folder, `pytest -q tests/test_backoff.py tests/test_relay.py tests/test_worker.py`. Expect the delay tests and the relay tests to pass. Then `pytest -q` for the whole suite.
11. **Known reference issues:** a database created before this pass needs `ALTER TABLE outbox_events ADD COLUMN next_attempt_at TIMESTAMP;` (ADR-007 amendment). No migration tool exists in this project.
    **Teaching-tip exercise:** explain in your notes why a broker outage counts against every row in a batch (ADR-007, consequences), and whether backoff changes that.
12. **Recall questions after the stage:**
    1. What is the delay after the third failure?
    2. Why does the relay not sleep between tries?
    3. Which test would fail if the cap were removed?
    <details><summary>Answer points (tutor only)</summary>

    1. 4 seconds (`min(2**(3-1), 60)`).
    2. The worker ticks about once a second, and the stored time decides when a row is due. A sleep would block the other rows.
    3. `test_fake_clock_walks_the_schedule_and_stops_at_the_cap` (the 7th delay would be 64).
    </details>
13. **Done when:** the fake-clock schedule test passes and the 0.5-second test shows the second row going out.

### Stage 17.3: Outage circuit and re-drive (29 Nov, DESIGN section 12 item 18)

1. **Goal:** a broker outage charges no row an attempt; it opens a broker-wide circuit instead. Only a refused message (`MessageRejected`) is a poison row. A parked row can be moved back into the outbox with `redrive_dead_letters`.
2. **Files the learner creates or edits:** `app/adapters/broker.py` (`BrokerOutage`, `MessageRejected`, `reject_ids`), `app/services/relay_circuit.py` (new, 36 lines), `app/services/relay.py` (`run_once`, `_confirm`, `circuit_open_until`), `app/services/envelope.py` (new, the two envelope helpers moved out to keep `relay.py` under 150 lines), `app/services/redrive.py` (new). Tests (harness-supplied, you run them): `tests/test_relay_circuit.py`, `tests/test_redrive.py`, and the rewritten poison-row tests in `tests/test_relay.py` and `tests/test_backoff.py`.
3. **Reference:** `code/app/adapters/broker.py:14-18` (the two error types) and `:48`, `:60-62` (the test hooks); `code/app/services/relay_circuit.py:1-36` (the whole file); `code/app/services/relay.py:55-82` (`run_once`: `except BrokerOutage` at 69-71, `except Exception` poison branch at 72-73, `_confirm` at 76-77, `record_success` at 80-81) and `:84-89` (`_confirm`); `code/app/services/redrive.py:1-35` (the whole file).
4. **Concepts to look up:** `BrokerOutage` and `MessageRejected` as separate exception classes (`BrokerOutage` subclasses `ConnectionError`), `except` clause order, a circuit breaker (open until a time, closed by a success), `session.begin()`, `delete(DeadLetter)`, `reject_ids`.
5. **Concept questions (answer before reading the reference):**
   1. Why must an outage and a poison row be classified by different exceptions?
   2. Why does the circuit live on the relay object and not in the database?
   3. Why does `redrive_dead_letters` delete the `outbox_dead_letters` row?
   <details><summary>Answer key (tutor only)</summary>

   1. An outage hits every row, so charging each row turns one outage into a parked backlog. A poison row fails only itself, so counting it is the only way to park it.
   2. It is a short wait for the current process. Persisting it would stop a restarted worker from probing the broker straight away. The cost: each process runs its own circuit.
   3. The table has `outbox_event_id` as its primary key. Keeping the row would make a second parking fail on a duplicate key. The attempt history stays in `last_error` until the next failure.
   </details>
6. **Pseudocode (look up the names):**
   1. `run_once(now)`: if the circuit is open at `now`, return 0 without touching the broker.
   2. For each due row: `try` publish. On `BrokerOutage`: open the circuit, then re-raise (no attempt is counted). On any other exception: record the failure on that row and continue. On success: add it to `sent`.
   3. If `sent`, confirm the batch. Mark only the rows in `sent`, then close the circuit.
   4. `redrive_dead_letters(session_factory, event_ids=None)`: in one transaction, select the parked rows, reset `attempts` and `next_attempt_at` on each outbox row, delete its `DeadLetter`, and return the count.

   <details><summary>View code: relay.py lines 66-82</summary>

   ```python
   66  for envelope in self._load_batch(now):
   69  except BrokerOutage:           # <-- line 69: an outage opens the circuit and stops the batch
   72  except Exception as exc:       # <-- line 72: a poison row is charged, the batch goes on
   76  if sent:
   77      self._confirm(now)         # <-- line 77: confirm before any mark
   81  self._circuit.record_success() # <-- line 81: the first good publish closes the circuit
   ```
   </details>

   <details><summary>Reference fix (try it yourself first)</summary>

   ```python
   69  except BrokerOutage:
   70      self._circuit.record_outage(now)  # <-- changed: a connection failure opens the circuit, charges no row
   71      raise
   ```
   </details>

   <details><summary>Full reference code: relay_circuit.py and redrive.py (try it yourself first, then compare)</summary>

   Read `code/app/services/relay_circuit.py` (36 lines) and `code/app/services/redrive.py` (35 lines). They are the complete reference for this stage.
   </details>
7. **Learner writes:**
   - [ ] `BrokerOutage` and `MessageRejected` in `app/adapters/broker.py`
   - [ ] `app/services/relay_circuit.py` (the circuit with `record_outage` and `record_success`)
   - [ ] the `run_once` branches, `_confirm` and `circuit_open_until` in `app/services/relay.py`
   - [ ] the envelope helpers moved into `app/services/envelope.py`
   - [ ] `redrive_dead_letters` in `app/services/redrive.py`
   - [ ] run the harness tests named in Files against your code
8. **Review checklist (tutor):**
   1. `BrokerOutage` subclasses `ConnectionError`, so older `pytest.raises(ConnectionError)` checks still match.
   2. `run_once` returns 0 before it loads any rows while the circuit is open.
   3. A poison row does not stop the rows behind it in the same batch.
   4. `redrive_dead_letters` only touches rows that are still unpublished.
   5. `_confirm` runs before any mark, so a row is marked only after its batch is confirmed.
9. **Common mistakes:**
   - Charging `attempts` in the `BrokerOutage` branch. The circuit test `test_long_outage_parks_nothing_and_the_backlog_goes_out_after_recovery` fails.
   - Forgetting `record_success()`, so the wait keeps doubling after recovery. `test_repeated_outages_double_the_wait_and_a_success_resets_it` shows it.
10. **Verify:** from the learner folder, `pytest -q tests/test_relay_circuit.py tests/test_redrive.py tests/test_relay.py tests/test_backoff.py`. Pass: the circuit schedule reads 1, 3, 7 s, the 20-row backlog publishes after six outages, and the redrive tests pass. Then `pytest -q` for the whole project.
11. **Known reference issues:** none recorded for this stage in this file. A real RabbitMQ outage is untested (see the phase-end Evidence Ledger).
12. **Recall questions after the stage:**
    1. Why does a broker outage not increment `attempts`?
    2. What does `run_once` do while the circuit is open?
    3. Why must `record_success()` run after a good publish?
    <details><summary>Answer points (tutor only)</summary>

    1. An outage hits every row, so the circuit opens instead. Only `MessageRejected` counts toward parking a row.
    2. It returns 0 without loading rows or touching the broker.
    3. It resets the doubling wait. `test_repeated_outages_double_the_wait_and_a_success_resets_it` checks this.
    </details>
13. **Done when:** the two new test files pass, the poison-row tests pass with `MessageRejected`, and `pytest -q` passes for the whole project.

### Phase 17 end

- **Evidence Ledger prompt:** list *Ran & Passed* (the replay file, `test_backoff.py`, the circuit and re-drive tests, and the updated relay and worker tests, with the summary line), *Read statically* (`webhooks.py`, `relay.py`, `backoff.py`, `relay_circuit.py`, `redrive.py`), and *Untested* (a real provider's timestamp header, a real RabbitMQ outage, a multi-process worker, the ALTER on a live database, and a re-drive CLI or route, which are not built).
- **Four senior interview questions:**
  1. Why sign the timestamp inside the body? <details><summary>Hint</summary>The signature then covers it, so a replayer cannot move it. Reference: `app/services/webhooks.py:35`.</details>
  2. Why is 5 minutes a trade-off and not a fact? <details><summary>Hint</summary>Short windows limit replays. Too short rejects honest events from a slow network or a skewed clock.</details>
  3. Why is a cap on backoff a safety feature, not a tuning detail? <details><summary>Hint</summary>Without it, a row waits hours, and the operator sees no progress. The cap sets the worst case.</details>
  4. What would you change first before running this on RabbitMQ? <details><summary>Hint</summary>The broker's own dead-letter exchange and its retry policy, so the count is not kept in the outbox alone (ADR-007).</details>
