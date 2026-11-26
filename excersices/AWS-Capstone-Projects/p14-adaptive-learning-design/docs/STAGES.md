# p14 Adaptive learning app: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist".
Learner folder: `excersices/Capstone-Practice/p14-adaptive-learning-design/`. Reference: `excersices/AWS-Capstone-Projects/p14-adaptive-learning-design/code/`. Design: `excersices/AWS-Capstone-Projects/p14-adaptive-learning-design/docs/`.

Test rules for every stage:
- The files in reference `code/tests/` are the spec. Copy a test file unchanged into the learner's `tests/` when a Verify step says so. Never edit a test to make it pass.
- Do not copy `tests/conftest.py` until Phase 4 is done. The reference conftest imports `app.container`, `app.main` and `tests.fakes` (reference lines 11-17), so no test under `tests/` collects until the whole app exists. Until then, a stub conftest with only the `settings` fixture (reference lines 20-26) and the `sf` fixture (reference lines 43-49) and their imports is enough.
- `tests/test_cost_cap.py` imports `app.main` (line 15) and the `client` fixture needs the routers, so cap tests that use the API run only after Stage 3.2.

## Module warm-up (once, before Phase 1)
Ask these one at a time. Wait for the learner's answer before the answer key.

1. Why does `load_settings` raise at startup instead of at the first request?
<details><summary>Answer key (tutor only)</summary>A missing DATABASE_URL or LLM setting is a deploy failure, not a 500 on a learner's first read. Fail fast, and name the missing variables.</details>

2. Why is the daily spend cap computed with `Decimal` and rounded up, not with float?
<details><summary>Answer key (tutor only)</summary>Float rounding can under-charge (34.5 can become 34.4999...). Decimal gives exact decimal arithmetic. Rounding up means the cap is never exceeded because of rounding.</details>

3. Why does `latest_approved_version` filter `status == 'approved'` in SQL, when the cache already holds only approved versions?
<details><summary>Answer key (tutor only)</summary>A cache bug or a stale pointer must not leak pending text. The SQL filter is the last line of defence, and it is the test that proves it (DESIGN section 9, "Pending text served").</details>

4. Why is learner identity a header and not a body field? What does `extra="forbid"` add?
<details><summary>Answer key (tutor only)</summary>Identity comes from the caller, never from the content the caller can edit. `X-User-Id` is a stand-in for a validated token here, and production must replace it. `extra="forbid"` turns a body `learner_id` into a 422, so a forged value is rejected instead of silently ignored.</details>

## Phase 0: Scaffold and config (extra)
Delivers: `Settings` with fail-fast validation, `get_llm` and `enquire_llm`, and an app factory with `/health`. Done when: `pytest tests/test_config.py` passes; `load_settings({})` raises `ValueError` naming `DATABASE_URL`; `GET /health` returns 200.

### Stage 0.1: Fail-fast settings and the LLM factory
1. **Goal:** `load_settings` and `get_llm` fail with a clear `ValueError` before any call, and `tests/test_config.py` passes (7 tests).
2. **Files the learner creates or edits:** `app/__init__.py` (empty), `app/config.py`, `app/core/__init__.py` (empty), `app/core/llminfo.py`, `tests/__init__.py` (empty), `pytest.ini` (copy unchanged), `requirements.txt` (copy, then install). Copy `tests/test_config.py` unchanged. Do not copy `conftest.py` yet.
3. **Reference:** `code/app/config.py:10-79` (REQUIRED 10, Settings 13-35, helpers 38-57, load_settings 60-79, reviewer parse 70); `code/app/core/llminfo.py:16-43` (`_env` 16-17, `get_llm` 20-38, `enquire_llm` 41-43); `code/tests/test_config.py:8-57`.
4. **Concepts to look up:** `dataclasses.dataclass(frozen=True)`, `__post_init__`, `collections.abc.Mapping`, `decimal.Decimal` and `InvalidOperation`, `dotenv.load_dotenv`, `str.removesuffix`, `langchain_anthropic.ChatAnthropic`, `langchain_openai.ChatOpenAI`, `langchain_core.language_models.BaseChatModel`, `ainvoke`.
5. **Concept questions before coding:**
   a. Why does `load_settings` accept a mapping, and read `.env` only when the mapping is None?
   <details><summary>Answer key (tutor only)</summary>Tests pass a dict and never touch files or the real environment. Production passes nothing and gets the environment plus `.env`.</details>
   b. Why does `get_llm` check four names before it builds any client?
   <details><summary>Answer key (tutor only)</summary>A half-configured client fails later with an opaque auth error. Checking first names what is missing.</details>
   c. Why does `Settings` hold no API key?
   <details><summary>Answer key (tutor only)</summary>Settings can be printed, logged or put in a traceback. The key is read only where the client is built (`test_config.py:34-36`).</details>
6. **Pseudocode:**
   1. Declare `REQUIRED` as a tuple of the five names: DATABASE_URL, LLM_PROVIDER, LLM_BASE_URL, LLM_API_KEY, LLM_MODEL.
   2. Frozen dataclass `Settings`: database URL, LLM model, max output tokens (600), input and output prices per 1,000 tokens as Decimal (9 and 44), daily cap in paise (50,000), three TTLs as floats (3600, 300, 30), reviewer ids as a frozenset.
   3. `__post_init__`: raise ValueError naming the setting for a non-positive token limit or cap, a negative price, or a non-positive TTL.
   4. Helpers `_get`, `_int`, `_dec`: strip the value; empty means the default; a bad number raises ValueError naming the variable and the raw value, never a secret.
   5. `load_settings(env=None)`: if env is None call `load_dotenv()` and use `os.environ`. Collect every missing REQUIRED name and raise one ValueError listing all of them. Split REVIEWER_IDS on commas, strip, drop empties.
   6. `get_llm(max_tokens=600)`: read the four LLM names; if any is empty raise ValueError "LLM config missing". For provider `anthropic` return `ChatAnthropic` with the base URL minus `/v1/messages`. For `openai` return `ChatOpenAI`. Anything else raises ValueError listing the allowed providers.
   7. `async enquire_llm(llm, prompt)`: `await llm.ainvoke(prompt)` and return the whole message, so the caller can read usage.
7. **Learner writes:**
   - The `REQUIRED` tuple, five names, in this order.
   - `Settings` with the field names and defaults in reference lines 14-24.
   - `Settings.__post_init__` with the checks in reference lines 27-35.
   - `_get(env, name)`, `_int(env, name, default)`, `_dec(env, name, default)`.
   - `load_settings(env=None) -> Settings`.
   - `get_llm(max_tokens: int = 600) -> BaseChatModel`, then `async enquire_llm(llm, prompt) -> AIMessage`.
8. **Review checklist (tutor):**
   - The missing-settings error names every missing variable in one message, and prints no values.
   - The missing check runs before any `_int` or `_dec` parse.
   - `REVIEWER_IDS="rev-a, rev-b ,"` gives `{"rev-a", "rev-b"}`.
   - `_dec` builds Decimal from the string, never from a float.
   - `Settings` is frozen, and no field holds the API key.
   - `get_llm` raises before it constructs any client when a value is empty.
   - The anthropic branch removes `/v1/messages`, not `/v1`.
9. **Common mistakes:**
   - `os.getenv(name).strip()` with no `or ""`: None crashes. Spot: `_get` has no default.
   - `Decimal(0.009)` from a float: the value is not exact. Spot: `Decimal(` with a float argument.
   - Logging the LLM key while debugging. Spot: any `print` or log line that reads `LLM_API_KEY`.
   - Calling `load_dotenv()` in tests without monkeypatch. `load_dotenv` does not override existing variables, so an empty value set by the test sticks. Spot: `test_get_llm_fails_fast_without_config` fails only on a machine with a `.env`.
10. **Verify:** from the learner folder run `pytest tests/test_config.py -q`. Pass looks like `7 passed`. Run this before copying conftest.py.
11. **Known reference issues:** `code/app/config.py:18-19` and `code/.env.example:16-17` hold price assumptions, not a quoted price list. `code/app/core/llminfo.py:11` calls `load_dotenv()` at import time. The README has no "Verify on first install" list, although the AWS index says every README has one.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why one ValueError with every missing name? Points: one fix cycle for the learner; names only, never values.
2. What does `frozen=True` protect? Points: settings cannot change after load, so a cap cannot be changed in the middle of a run.
3. Why does `get_llm` check before building the client? Points: a clear error at the boundary; the provider SDK's error would be opaque.
</details>
13. **Done when:** `pytest tests/test_config.py -q` shows 7 passed, and the learner can explain why `get_llm` checks before building.

### Stage 0.2: App factory and health route
1. **Goal:** `uvicorn app.main:app` serves `GET /health` with `{"status": "ok"}`, and no DB or LLM is touched at import.
2. **Files the learner creates or edits:** `app/main.py`.
3. **Reference:** `code/app/main.py:15-26` (factory and lifespan shell; skip the `build_container` line 19 and the dispose line 24 for now), `code/app/main.py:33-37` (health and return), `code/app/main.py:40` (module-level `app`). The routers at lines 10-12 and 29-31 come in Phases 3, 5 and 6.
4. **Concepts to look up:** `fastapi.FastAPI(title=...)`, `@app.get`, `contextlib.asynccontextmanager`, FastAPI lifespan, `app.state`, `uvicorn app.main:app`.
5. **Concept questions before coding:**
   a. Why an app factory when a module-level `app` would also run?
   <details><summary>Answer key (tutor only)</summary>Tests inject a fake container into a fresh app (`code/tests/conftest.py:52-57`). No global state is shared between tests.</details>
   b. What does the module-level `app = create_app()` do at import time?
   <details><summary>Answer key (tutor only)</summary>It builds the app object only. The lifespan that builds the container runs at server start, not import (`code/app/main.py:40`).</details>
   c. Why should `/health` make no DB or LLM call?
   <details><summary>Answer key (tutor only)</summary>Liveness must answer even when the database or the provider is down. Otherwise the platform restarts a healthy process.</details>
6. **Pseudocode:**
   1. `create_app(container=None)` returns a new FastAPI object with a title.
   2. Define a lifespan context manager. In this phase it only yields.
   3. Add a `/health` route that returns a dict with key `status` and value `ok`.
   4. Return the app. At module level, `app = create_app()`.
7. **Learner writes:**
   - `create_app(container: Container | None = None) -> FastAPI`. Keep the `Container` import out until Phase 1, and type the parameter as `object | None` until then.
   - The `lifespan` function that yields only.
   - `async def health()` returning the dict.
   - The module-level `app`.
8. **Review checklist (tutor):**
   - `/health` is `async` and returns exactly `{"status": "ok"}`.
   - `/health` makes no DB or LLM call.
   - `create_app` returns a new app each call, with no module state changed.
   - No router module is imported before it exists.
   - The lifespan has no side effects yet.
9. **Common mistakes:**
   - Importing `routes_lessons` before the file exists. Spot: `ModuleNotFoundError` at `uvicorn` start.
   - Making `/health` depend on the container. Spot: 500 on health when no container is set.
   - Calling `build_container` at import. Spot: the server connects to the database just by importing the module.
10. **Verify:** from the learner folder run `uvicorn app.main:app --port 8000`, then `curl -s localhost:8000/health`. Pass looks like `{"status":"ok"}`.
11. **Known reference issues:** `code/app/main.py:40` runs `create_app()` at import. That is harmless in this stage, but the reference lifespan (lines 16-24) builds the container from the environment, so a server start without a `.env` fails. That is intended, and it is covered in Phase 9.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why does health not need `.env`? Points: no container in this phase; the lifespan that reads settings does not exist yet.
2. What runs at import, and what runs at startup? Points: import builds the app object; startup (lifespan) builds resources.
3. Why keep the factory when the app is one object? Points: tests need a fresh app around a fake container.
</details>
13. **Done when:** `curl` returns `{"status":"ok"}` on a running server.

**Phase 0 end**
- **Evidence Ledger prompt:** ask the learner to list *Ran & Passed* (`pytest tests/test_config.py`, uvicorn and curl), *Read statically* (the `get_llm` branches, since no live provider was called) and *Untested* (any live LLM call, and the lifespan).
- **Senior interview questions** (critique the answers bluntly; "for security" alone is not an answer):
  1. Why fail at startup rather than at the first request? <details><summary>Hint (tutor only)</summary>A missing secret is a deploy failure, not a 500 for a learner.</details>
  2. Why keep the API key out of `Settings`? <details><summary>Hint (tutor only)</summary>Logs, reprs and tracebacks. Read the key where the client is built.</details>
  3. Why one `get_llm` for Anthropic and an OpenAI-compatible endpoint? <details><summary>Hint (tutor only)</summary>The rest of the code takes a BaseChatModel. Changing provider is configuration (ADR-002: injected LLM).</details>
  4. Why an app factory? <details><summary>Hint (tutor only)</summary>Tests inject a fake container, and nothing runs at import.</details>

## Phase 1: Data model and catalogue (extra)
Delivers: seven SQLAlchemy tables, the container, and a fixture seed. Done when: `build_container` creates tables on SQLite, the seed loads 3 lessons and 2 learners, and a duplicate `(lesson_id, level, version)` raises IntegrityError (`test_generator.py::test_seed_and_unique_version_key`, which runs once conftest is in place).

### Stage 1.1: Engine, constants and the seven tables
1. **Goal:** the seven tables exist on SQLite, with the unique version key and the lookup indexes.
2. **Files the learner creates or edits:** `app/db.py`, `app/domain.py`, `app/models.py`.
3. **Reference:** `code/app/db.py:7-20` (Base 7-8, make_engine 11-16, session factory 19-20); `code/app/domain.py:6-31` (constants 6-11, utc_now 14-15, LessonBrief 18-23, exceptions 26-31); `code/app/models.py:12-87` (Learner 12-18, Concept 21-26, Lesson 29-36, LessonVariant 39-56, ProgressEvent 59-68, ReviewDecision 71-79, LlmSpendDaily 82-87).
4. **Concepts to look up:** `DeclarativeBase`, `Mapped`, `mapped_column`, `UniqueConstraint`, `Index`, `create_engine(pool_pre_ping=True)`, `sessionmaker(expire_on_commit=False)`, `DateTime(timezone=True)`.
5. **Concept questions before coding:**
   a. Why is `version` part of the unique key, not just `(lesson_id, level)`?
   <details><summary>Answer key (tutor only)</summary>Each version is a new immutable row. The constraint makes two writers (batch job and API) fail on the same number, so only one row survives.</details>
   b. Why `expire_on_commit=False`?
   <details><summary>Answer key (tutor only)</summary>The code reads attributes after the session closes (for example `record_progress` returns `event.event_id`, `progress.py:32`). Without the flag, that read raises a detached-instance error.</details>
   c. Why index `(lesson_id, level, status)`?
   <details><summary>Answer key (tutor only)</summary>The pointer query filters on exactly those three columns (`repository.py:27-35`).</details>
6. **Pseudocode:**
   1. `db.py`: a `Base` class from `DeclarativeBase`. `make_engine(url)` adds `check_same_thread=False` only for SQLite URLs. `make_session_factory(engine)` returns a sessionmaker.
   2. `domain.py`: constants for levels, variant statuses, decisions and event types; `utc_now()`; frozen dataclass `LessonBrief`; exceptions `LessonNotFound` (LookupError) and `ReviewConflict` (RuntimeError).
   3. `models.py`: seven classes on `Base`, using `Mapped[...]` and `mapped_column`.
   4. `LessonVariant`: `__table_args__` with the unique constraint and the lookup index.
   5. `ProgressEvent`: index on learner and event type.
7. **Learner writes:**
   - `Base`, `make_engine`, `make_session_factory`.
   - The constants, `utc_now`, `LessonBrief`, `LessonNotFound`, `ReviewConflict`.
   - Seven ORM classes with the reference column names. Index and constraint names: `uq_variant_version`, `ix_variant_lookup`, `ix_progress_learner_type`.
8. **Review checklist (tutor):**
   - Only the SQLite branch sets `check_same_thread`.
   - `LessonVariant` has the unique constraint on `(lesson_id, level, version)` and the index on `(lesson_id, level, status)`.
   - `ProgressEvent.event_id` is a 36-character string primary key, not an autoincrement.
   - `LlmSpendDaily.spend_date` is the primary key, one row per day.
   - Every money column is an integer named `*_paise`. No Float column anywhere.
   - `ReviewDecision.decided_at` has a Python default (`utc_now`), not a database default.
9. **Common mistakes:**
   - A plain integer `version` without the constraint. Spot: no IntegrityError when the same version is inserted twice.
   - `Float` for `cost_paise`. Spot: `Float` in `models.py`.
   - Core-style `Column(...)` mixed into `Mapped` classes. Spot: missing type hints and inconsistent class style.
10. **Verify:** from the learner folder run `python -c "from app import models; from app.db import Base, make_engine; from sqlalchemy import inspect; e = make_engine('sqlite:///:memory:'); Base.metadata.create_all(e); print(sorted(inspect(e).get_table_names()))"`. Pass prints seven names: concepts, lesson_variants, lessons, learners, llm_spend_daily, progress_events, review_decisions.
11. **Known reference issues:** `code/app/models.py:1` says variants and review rows are "immutable history", but `code/app/reviews.py:35` changes `variant.status`. The body is immutable; the status moves once from pending to approved or rejected. Ask the learner to word the docstring correctly.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. What makes a second version a new row? Points: the unique key on `(lesson_id, level, version)`, and a new insert with `max + 1`.
2. Why integers for paise? Points: exact sums; no float drift; cap arithmetic stays exact (ADR-003).
3. Why `expire_on_commit=False` in this code? Points: values are read after the session closes.
</details>
13. **Done when:** the verify command prints the seven table names.

### Stage 1.2: Container and fixture seed
1. **Goal:** `build_container(settings, llm)` creates the tables, and a seed function loads the fictional catalogue and learners in one transaction.
2. **Files the learner creates or edits:** `app/container.py`, `tests/helpers.py` (only `seed_catalogue` and the `FIXTURES` path for now), `tests/fixtures/catalog.json` and `tests/fixtures/learners.json` (copy unchanged; FICTIONAL data).
3. **Reference:** `code/app/container.py:18-38` (Container 18-24, build_container 27-38, `create_all` line 29, `get_llm` line 31, generator and service 34-37); `code/tests/helpers.py:10` and `19-25` (FIXTURES path and seed); `code/tests/test_generator.py:49-69` (the unique-key check).
4. **Concepts to look up:** `Base.metadata.create_all`, `session.begin()`, `session.add_all`, `pathlib.Path(__file__).parent`, `json.loads`, `sqlalchemy.exc.IntegrityError`.
5. **Concept questions before coding:**
   a. Why does the reference call `create_all` a "development convenience"?
   <details><summary>Answer key (tutor only)</summary>`create_all` makes tables but cannot alter them later and keeps no migration history. Use migrations (for example Alembic) before production (`container.py:29`).</details>
   b. Why one `begin()` block for the whole seed?
   <details><summary>Answer key (tutor only)</summary>All or nothing. A half-loaded catalogue would give confusing test results.</details>
   c. Why does `build_container` accept an `llm` argument?
   <details><summary>Answer key (tutor only)</summary>Tests inject `CountingFakeLLM`; production calls `get_llm`. This is the injection point in ADR-002.</details>
6. **Pseudocode:**
   1. `build_container(settings, llm=None)`: make the engine from the database URL.
   2. Call `create_all` on the engine. Note in a comment that migrations come later.
   3. Make the session factory. Use the given `llm`, or call `get_llm(settings.max_output_tokens)` when none is given.
   4. Build the cap, the pricing and the generator. Return a Container dataclass. Leave the `generator` and `lesson_service` fields as None until Phases 2 to 4 add them.
   5. `seed_catalogue(sf)`: read the two JSON files from the fixtures folder; in one transaction add concepts, lessons and learners, one row per object.
7. **Learner writes:**
   - `Container` dataclass with fields settings, engine, session_factory, generator, lesson_service.
   - `build_container(settings: Settings, llm: BaseChatModel | None = None) -> Container`.
   - `seed_catalogue(session_factory)` in `tests/helpers.py`.
8. **Review checklist (tutor):**
   - When `llm` is passed, `get_llm` is never called, so tests need no environment variables.
   - `create_all` runs before the session factory is returned.
   - The seed uses one `begin()` block.
   - Every JSON key matches a model column exactly. An extra key raises a TypeError in `Lesson(**row)`.
   - `display_name` is a label only. No real names.
   - Nothing under `app/` reads the fixture files.
9. **Common mistakes:**
   - Calling `get_llm` unconditionally. Spot: a test error "LLM config missing".
   - Inserting learners before lessons. SQLite does not enforce foreign keys by default, so this passes silently. Spot: insert order in the seed function.
   - Putting seed rows into a `.sql` file or Python module under `app/`. This breaks the AGENTS.md rule that seed rows go into PostgreSQL through `psql`. Spot: a new seed file in `app/`.
10. **Verify:** write a short check (not in the reference). In a temp SQLite file, build the container with a fake LLM, seed it, and count rows: 3 lessons and 2 learners. Then insert a duplicate variant and expect IntegrityError. Once conftest is in place, the reference check is `pytest tests/test_generator.py::test_seed_and_unique_version_key -q`.
11. **Known reference issues:** `code/tests/fixtures/*.json` are committed seed data. They are fictional and offline-only, which fits the tests. The live catalogue still has no `psql` seed path in the reference, and AGENTS.md requires one. Name this gap in the Phase 9 retro.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why all-or-nothing seed? Points: a partial catalogue gives misleading test failures.
2. Why the `llm` parameter? Points: tests inject a fake; production uses `get_llm`; no network in tests.
3. What does `create_all` not do? Points: it does not alter an existing table, so a changed column needs a migration.
</details>
13. **Done when:** the check prints 3 lessons, 2 learners, and raises IntegrityError on the duplicate version.

**Phase 1 end**
- **Evidence Ledger prompt:** *Ran & Passed* (the table-name check and the seed check), *Read statically* (the unique constraint and the seed order), *Untested* (PostgreSQL, where foreign keys are enforced).
- **Senior interview questions:**
  1. Why a unique key in the database rather than a check in code? <details><summary>Hint (tutor only)</summary>The batch job and the API race. Only the database sees both writers.</details>
  2. Why integer paise for money? <details><summary>Hint (tutor only)</summary>Exact sums; ADR-003.</details>
  3. If versions are immutable, why does a variant have a status? <details><summary>Hint (tutor only)</summary>The body is immutable; the state moves once from pending to approved or rejected (DESIGN section 6). The models docstring overstates it.</details>
  4. Why sync SQLAlchemy with `asyncio.to_thread` instead of an async engine? <details><summary>Hint (tutor only)</summary>DESIGN section 3: a simpler path, so the single-flight lock is the teaching point.</details>

## Phase 2: Read-through cache (extra)
Delivers: `ReadThroughCache` with TTL, a per-key lock, an epoch check and counters. Done when: `tests/test_cache.py` passes: hit and miss, TTL expiry, failed load not cached, a stampede of 20 gives 1 load, and an invalidation during a load is not stored. `test_cache.py` needs no fixtures, so run it without conftest.

### Stage 2.1: TTL, hits, misses and failed loads
1. **Goal:** `get_or_load` returns a cached value within the TTL, reloads after expiry, counts hits and misses, and never stores a failed load.
2. **Files the learner creates or edits:** `app/cache.py`. Copy `tests/test_cache.py` unchanged.
3. **Reference:** `code/app/cache.py:19-29` (class and init), `31-39` (`_get_fresh`), `41-45` (fast path), `54-59` (store after a successful load); `code/tests/test_cache.py:18-68` (hit and miss 18-32, TTL 35-51, failed load 54-68).
4. **Concepts to look up:** `typing.Generic`, `TypeVar`, `collections.abc.Callable` and `Awaitable`, `time.monotonic`, the one-element tuple used as a "found" marker.
5. **Concept questions before coding:**
   a. Why `time.monotonic` and not `time.time`?
   <details><summary>Answer key (tutor only)</summary>The wall clock can jump backwards, so an entry could live forever. A TTL needs a clock that only moves forward.</details>
   b. Why wrap the stored value in a tuple (`cache.py:39`)?
   <details><summary>Answer key (tutor only)</summary>A cached None must count as a hit. Without the wrapper, a cached "no approved version" reloads on every read.</details>
   c. Why must a failed load store nothing?
   <details><summary>Answer key (tutor only)</summary>A provider blip would otherwise be served for the whole TTL (ADR-001 consequence).</details>
6. **Pseudocode:**
   1. `__init__(ttl_seconds, clock)`: reject a non-positive TTL; keep a dict from key to (expires_at, value); start hits and misses at 0.
   2. `_get_fresh(key)`: return None when missing. If the clock has reached expires_at, remove the entry and return None. Otherwise return a one-element tuple.
   3. `get_or_load(key, loader)`: if `_get_fresh` finds a value, count a hit and return it.
   4. On a miss: count a miss, `await loader()`. If it raises, let the exception pass and store nothing. On success store `(clock() + ttl, value)` and return the value.
   5. `hit_ratio()`: hits divided by total reads, 0.0 when there are none.
7. **Learner writes:** `ReadThroughCache(Generic[V])` with `__init__`, `_get_fresh`, `get_or_load` (no lock yet), and `hit_ratio`.
8. **Review checklist (tutor):**
   - Expiry uses `>=`, so the entry is gone at exactly the TTL (`test_cache.py:49-51`).
   - A failed loader leaves the store unchanged (`test_cache.py:54-68`).
   - A cached None returns without calling the loader.
   - `hit_ratio()` returns 0.0 with no reads, not a ZeroDivisionError.
   - The constructor rejects a TTL of zero or less.
   - The clock is injected, so tests do not sleep.
9. **Common mistakes:**
   - `if not cached:` on the value. Spot: a cached 0 or empty string reloads every time.
   - Using `>` for expiry. Spot: `test_ttl_expiry_forces_a_reload` fails at 10.0.
   - Storing before the loader finishes. Spot: a failing loader still leaves an entry.
10. **Verify:** from the learner folder run `pytest tests/test_cache.py -q -k "hit_and_miss or ttl or failed"`. Pass looks like `3 passed`.
11. **Known reference issues:** none in this stage. The lock map that stage 2.2 adds is never pruned (ADR-001 consequence).
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why an injected clock? Points: tests move time without sleeping.
2. Why the tuple wrapper? Points: a cached None is a hit.
3. What breaks if a failed load is cached? Points: an outage is served for the whole TTL.
</details>
13. **Done when:** the three tests pass.

### Stage 2.2: Per-key lock, single flight and epoch
1. **Goal:** 20 concurrent misses on one key call the loader once, and a load that overlaps an `invalidate` is returned to its caller but not stored.
2. **Files the learner creates or edits:** `app/cache.py` (extend stage 2.1).
3. **Reference:** `code/app/cache.py:26-27` (locks and epoch dicts), `46-53` (per-key lock and second check), `55-58` (epoch check before store), `61-63` (`invalidate`); `code/tests/test_cache.py:71-84` (stampede), `87-99` (invalidation during load).
4. **Concepts to look up:** `asyncio.Lock`, double-checked locking, `asyncio.gather`, `dict.get(key, 0)`, an epoch counter.
5. **Concept questions before coding:**
   a. Why check the cache again after taking the lock (`cache.py:50`)?
   <details><summary>Answer key (tutor only)</summary>A waiter that queued behind a load finds the value already stored. Without the second check, each waiter calls the loader.</details>
   b. What does the epoch protect against?
   <details><summary>Answer key (tutor only)</summary>A pointer or body loaded before a review decision and stored after it. The old value would then be served for the whole TTL.</details>
   c. Why one lock per key and not one global lock?
   <details><summary>Answer key (tutor only)</summary>A global lock queues unrelated keys behind one load (DESIGN section 13, question 1).</details>
6. **Pseudocode:**
   1. Keep a dict of locks and a dict of epochs. Create one lock per key on first use.
   2. Run the fast path from stage 2.1.
   3. Take the key's lock. Check the cache again; if fresh, count a hit and return.
   4. Count a miss. Read the key's epoch. Await the loader.
   5. Store only if the epoch is unchanged. Return the loaded value to this caller either way.
   6. `invalidate(key)`: increase the epoch and remove the stored item.
7. **Learner writes:** the two dicts in `__init__`; the locked branch in `get_or_load`; `invalidate(key)`.
8. **Review checklist (tutor):**
   - The lock is taken only on a miss, so hits never wait.
   - The second check is inside the lock.
   - The epoch is read before the loader and compared after it.
   - The caller that loaded a stale value still gets it, but nothing is stored (`test_cache.py:94-99`).
   - `invalidate` bumps the epoch even when nothing is stored yet.
   - The docstring says the locks are per process (`cache.py:5-8`), and the code makes no cross-replica claim.
9. **Common mistakes:**
   - Creating a new lock per call, so waiters never share one. Spot: the stampede test reports more than 1 load.
   - Missing the second check. Spot: the stampede loads once per waiter.
   - Storing before comparing the epoch. Spot: `test_invalidation_during_a_load_is_not_stored` fails.
10. **Verify:** `pytest tests/test_cache.py -q`. Pass looks like `5 passed`.
11. **Known reference issues:** the lock and the epoch live in one process. Other replicas are not invalidated and do not share the lock. Cross-replica behaviour is untested (DESIGN section 12, item 7; open items table, row P14).
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why a counter for the epoch and not a flag? Points: several invalidations during one load each change the count, and the comparison catches any change.
2. What does the stampede test prove? Points: one load within one process. It does not prove anything across replicas.
3. Why return a stale value to its own caller but not store it? Points: the caller asked before the change; the cache must not keep it.
</details>
13. **Done when:** all five cache tests pass, and the learner can say why the lock is per key.

**Phase 2 end**
- **Evidence Ledger prompt:** *Ran & Passed* (`test_cache.py`, five tests), *Read statically* (the cross-replica limit), *Untested* (multiple processes).
- **Senior interview questions:**
  1. Why a per-key lock and not a global one? <details><summary>Hint (tutor only)</summary>DESIGN section 13, question 1. Mention the lock map grows with keys and that the outcome cache (Phase 4) stops a retry storm.</details>
  2. Why does an invalidation during a load not store the result? <details><summary>Hint (tutor only)</summary>The epoch check. A stale pointer would last the full 300 s TTL.</details>
  3. Why does a failed content load retry, but a failed generation is cached for 30 s? <details><summary>Hint (tutor only)</summary>A read failure is cheap to retry. A generation failure costs money and the provider may be down (ADR-001 and ADR-002).</details>
  4. Why 300 s for pointers and 3600 s for content? <details><summary>Hint (tutor only)</summary>Pointers change on approval; content is immutable per version, so its TTL can be long.</details>

## Phase 3: Serve approved content (core)
Delivers: `GET /lessons/{lesson_id}` with the pointer and content caches and the 200, 202 and 503 mapping. Done when: `test_lessons_api.py::test_unapproved_variant_is_never_served` passes and 200 is returned only after approval. Note: that test calls the generator (Phase 4) and the review API (Phase 6). Read Stage 3.2's Known issues before you start.

### Stage 3.1: Approved-only queries and the pointer
1. **Goal:** the repository returns the latest approved version only through SQL filters, and `LessonService.approved_version` reads it through the pointer cache.
2. **Files the learner creates or edits:** `app/repository.py` (`get_lesson_brief`, `latest_approved_version`), `app/lesson_service.py` (`ServeResult`, `_pointer_or_404`, `LessonService.__init__`, `approved_version`).
3. **Reference:** `code/app/repository.py:19-35` (brief and latest approved); `code/app/lesson_service.py:23` (scan limit, later), `26-29` (ServeResult), `32-35` (`_pointer_or_404`), `38-50` (init), `52-56` (`approved_version`).
4. **Concepts to look up:** `select(func.max(...)).where(...)`, `session.scalar`, `session.get`, `asyncio.to_thread`, `ReadThroughCache[int | None]`, `dataclass(frozen=True)`, `LessonNotFound`.
5. **Concept questions before coding:**
   a. Why put `status == 'approved'` in the SQL of `latest_approved_version`?
   <details><summary>Answer key (tutor only)</summary>The only path to a version number goes through approved rows. A cache bug cannot leak pending text.</details>
   b. Why raise `LessonNotFound` instead of caching None for an unknown lesson?
   <details><summary>Answer key (tutor only)</summary>A 404 cached as "no version" would hide a newly added lesson for 300 s.</details>
   c. Why cache None (no approved version) at all?
   <details><summary>Answer key (tutor only)</summary>A lesson still in review would hit PostgreSQL on every read otherwise.</details>
6. **Pseudocode:**
   1. `get_lesson_brief(sf, lesson_id)`: open a session, get the row by primary key, return a LessonBrief or None.
   2. `latest_approved_version(sf, lesson_id, level)`: select the max version where lesson, level and status are approved; return the scalar (None when no row).
   3. `_pointer_or_404(sf, lesson_id, level)`: if the brief is None raise LessonNotFound; otherwise return the latest approved version.
   4. `LessonService.__init__(sf, generator, settings, clock)`: build three caches with the TTLs from settings: pointers, contents, outcomes.
   5. `approved_version(lesson_id, level)`: `pointers.get_or_load((lesson_id, level), loader)` where the loader runs `_pointer_or_404` in `asyncio.to_thread`.
7. **Learner writes:** the two repository functions; the `ServeResult` dataclass; `_pointer_or_404`; `LessonService` with its init and `approved_version`.
8. **Review checklist (tutor):**
   - `latest_approved_version` compares `status` to the approved constant in SQL.
   - It uses `func.max(version)` and returns None when there is no row.
   - `_pointer_or_404` raises before the cache stores anything.
   - TTLs come from `Settings`, not literals.
   - The sync query runs inside `asyncio.to_thread`. No sync DB call sits on the event loop.
   - The cache key is the tuple `(lesson_id, level)`. Stage 6.2 invalidates with the same key.
9. **Common mistakes:**
   - `status != 'rejected'` in the filter. Spot: a pending variant can be served.
   - A sync DB call in `approved_version` with no `to_thread`. Spot: the event loop blocks under load.
   - Caching the 404 result. Spot: a lesson added later still returns 404 for 300 s.
10. **Verify:** by hand, in a temp DB seeded in Phase 1, insert one `pending_review` variant for L-001 at beginner. Call `latest_approved_version` and expect None. Change that row to approved in SQL and expect 1.
11. **Known reference issues:** `code/app/lesson_service.py:1-4` says a pending or rejected variant "produces a 'pending_review' state". That is wrong. A rejected variant triggers a new generation, and failures return `unavailable` (`lesson_service.py:68-83`). Fix the docstring in Phase 4.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why the SQL status filter? Points: it is the guard that does not depend on the cache.
2. Why not cache 404s? Points: a new lesson must appear within the TTL, and the error must be re-checked.
3. Why cache None? Points: a lesson in review would otherwise hit the database on every read.
</details>
13. **Done when:** the by-hand check returns None, then 1.

### Stage 3.2: Content cache and the HTTP mapping
1. **Goal:** `GET /lessons/{lesson_id}` returns 200 with the approved body, and 202 or 503 with no body text for the other states.
2. **Files the learner creates or edits:** `app/repository.py` (`load_approved`), `app/lesson_service.py` (`get_lesson`), `app/routes_lessons.py` (`get_lesson` route), `app/main.py` (include the router).
3. **Reference:** `code/app/repository.py:38-55` (load_approved); `code/app/lesson_service.py:58-66` (get_lesson); `code/app/routes_lessons.py:14-30` (route and status mapping, 24-25 for ready and 26-30 for the other states); `code/app/main.py:10` and `29` (router import and include).
4. **Concepts to look up:** `select(...).join(...)`, `JSONResponse(status_code=..., content=...)`, `response_model=`, `Literal` (`schemas.py:7`), `HTTPException`, `APIRouter`.
5. **Concept questions before coding:**
   a. Why key the content cache by version and never invalidate it?
   <details><summary>Answer key (tutor only)</summary>A version is immutable. An approval moves the pointer, not the body (DESIGN section 4).</details>
   b. Why 202 for a version in review, and not 404?
   <details><summary>Answer key (tutor only)</summary>The lesson exists; its content is not ready. A 404 would tell the client the lesson does not exist.</details>
   c. What does 503 tell the client?
   <details><summary>Answer key (tutor only)</summary>Generation failed or the cap is reached. The client may retry later. No unreviewed text is returned in either case.</details>
6. **Pseudocode:**
   1. `load_approved(sf, lesson_id, level, version)`: join the variant to the lesson title; filter on lesson, level, version and approved status; raise LookupError if no row; return LessonOut.
   2. `get_lesson(lesson_id, level)`: call `approved_version`. If None, return a ServeResult with state `pending_review` for now (stage 4.3 replaces this with `_ensure_in_review`).
   3. Otherwise load the body through `contents.get_or_load((lesson_id, level, version), loader)`, with the loader in `asyncio.to_thread`. Return ServeResult `ready`.
   4. Route: call the service; map LessonNotFound to 404 with a fixed message; for `ready` return the model; for other states return JSON with status 202 for pending and 503 otherwise. The JSON carries state, lesson_id and level only.
   5. `main.py`: include the lessons router in `create_app`.
7. **Learner writes:** `load_approved`; `get_lesson`; `routes_lessons.py` with the `get_lesson` route; the router include line.
8. **Review checklist (tutor):**
   - The route returns `body_md` only when the state is `ready` (`routes_lessons.py:24-25`).
   - The 202 and 503 bodies contain no body text (`test_lessons_api.py:15`).
   - `load_approved` raises when no approved row matches.
   - The content cache key includes the version (`lesson_service.py:62-63`).
   - LessonNotFound maps to 404 with a fixed message.
   - `level` is a Literal, so a bad level is 422 (`test_lessons_api.py:64-66`).
9. **Common mistakes:**
   - Putting `body_md` in the 202 JSON. Spot: `BODY not in first.text` fails.
   - Keying content by `(lesson_id, level)` without the version. Spot: after a new approval the old body is served until the TTL ends.
   - Forgetting the router include. Spot: every route returns 404.
10. **Verify:** this stage's done-when test needs Phases 4 and 6. Before that, check by hand that a pending state returns 202 with no body text. After Phase 6, run `pytest tests/test_lessons_api.py::test_unapproved_variant_is_never_served tests/test_lessons_api.py::test_approved_variant_is_served_and_cached -q`. Pass looks like `2 passed`.
11. **Known reference issues:** the phase order makes Phase 3's done-when test depend on Phase 4 (generation) and Phase 6 (review). Either build Phases 4 and 6 first, or write a Phase 3 check that inserts an approved row directly through the repository in a temp DB. Record which path you took.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why a 202 and not a 404 for a lesson in review? Points: the lesson exists; the content is not ready.
2. Why the version in the content key? Points: a new approval changes the pointer, and the old body must stop being served.
3. What should a client do on 503? Points: retry later; never display a placeholder as content.
</details>
13. **Done when:** a pending lesson returns 202 with no body text, and an approved lesson returns 200 with the body (after Phase 6).

**Phase 3 end**
- **Evidence Ledger prompt:** *Ran & Passed* (the Phase 3 tests, if run after Phase 6), *Read statically* (the SQL filter and the status mapping), *Untested* (the 503 path in this phase).
- **Senior interview questions:**
  1. Why is the SQL filter the real guard, and not the cache? <details><summary>Hint (tutor only)</summary>DESIGN section 9, "Pending text served". A bug in the cache alone cannot leak text.</details>
  2. Why two caches with different TTLs? <details><summary>Hint (tutor only)</summary>Pointers change on approval (300 s). Content is immutable per version (3600 s).</details>
  3. Which of 202, 404 and 503 can a client retry, and when? <details><summary>Hint (tutor only)</summary>202: poll later. 503: retry later. 404: do not retry; the lesson is unknown.</details>
  4. After an approval, what can a learner on another replica see, and for how long? <details><summary>Hint (tutor only)</summary>The old version, for up to 300 s (DESIGN section 12, item 7). Push the learner to say what they would change.</details>

## Phase 4: Generation with cost cap (core)
Delivers: `VariantGenerator.generate` with `enquire_llm`, `DailyCostCap` reserve and settle, and `batch.py`. Done when: `test_cost_cap.py` and `test_generator.py` pass; bad JSON writes no row but is charged; a stampede of 20 causes 1 LLM call (`test_lessons_api.py::test_generation_stampede`); a failed call settles at the worst case.

### Stage 4.1: Cost maths by hand, then the pure cost functions
1. **Goal:** `cost_cap.py` has `Pricing`, `estimate_tokens` and `cost_paise`, and the learner has worked the per-variant cost by hand before coding.
2. **Files the learner creates or edits:** `app/cost_cap.py` (first part).
3. **Reference:** `code/app/cost_cap.py:17-18` (DailyCapExceeded), `21-24` (Pricing), `33-35` (estimate_tokens), `38-43` (cost_paise); `code/app/config.py:17-20` (defaults); `code/.env.example:13-20`.
4. **Concepts to look up:** `decimal.Decimal`, `ROUND_CEILING`, `Decimal.to_integral_value`, `dataclass(frozen=True)`, `RuntimeError` subclass.
5. **Concept questions before coding, with the hand maths first:**
   a. Work out by hand: 900 input tokens at 9 paise per 1,000, plus 600 output tokens at 44 paise per 1,000.
   <details><summary>Answer key (tutor only)</summary>900/1000 x 9 = 8.1. 600/1000 x 44 = 26.4. Total 34.5 paise. Rounded up: 35 paise.</details>
   b. Why round up and not to nearest?
   <details><summary>Answer key (tutor only)</summary>The recorded cost is a ceiling, so the cap is never under-counted. Rounding to nearest can under-charge.</details>
   c. Why is `estimate_tokens` length divided by 4, with a minimum of 1?
   <details><summary>Answer key (tutor only)</summary>A rough fallback when the provider reports no usage. An empty prompt still costs at least one token.</details>
6. **Pseudocode:**
   1. `estimate_tokens(text)`: character count divided by 4, never less than 1.
   2. `cost_paise(input_tokens, output_tokens, pricing)`: build Decimals from the integers; multiply by the two prices; divide by 1000; round up to a whole number; return an int.
   3. `Pricing` as a frozen dataclass with two Decimal fields. `DailyCapExceeded` as a RuntimeError subclass.
7. **Learner writes:** `DailyCapExceeded`, `Pricing`, `estimate_tokens`, `cost_paise`.
8. **Review checklist (tutor):**
   - `cost_paise` builds Decimals from integers, never from floats.
   - The rounding mode is ROUND_CEILING and the result is an int.
   - `cost_paise(1, 0, ...)` returns 1.
   - `cost_paise(900, 600, ...)` returns 35.
   - `estimate_tokens("")` returns 1.
   - No LLM output reaches this module.
9. **Common mistakes:**
   - Truncating with `int(total)`. Spot: 34.5 becomes 34.
   - Dividing with `/` on int-based floats. Spot: a float result where the code needs an int.
   - `Decimal(0.009)` from a float. Spot: a long unexact value in a test.
10. **Verify:** hand-check first, then run `python -c "from decimal import Decimal; from app.cost_cap import cost_paise, Pricing; p = Pricing(Decimal('9'), Decimal('44')); print(cost_paise(900, 600, p), cost_paise(1, 0, p))"`. Pass prints `35 1`. The reference check `test_cost_paise_rounds_up` (`test_cost_cap.py:46-48`) runs once conftest is in place.
11. **Known reference issues:** the prices in `code/app/config.py:18-19` and `code/.env.example:16-17` are assumptions (DESIGN section 11; open question 6). Do not quote a rupee figure until the price list is checked.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why Decimal? Points: exact decimal arithmetic; no float drift.
2. Why ceiling? Points: never under-count the spend.
3. What is `estimate_tokens` for? Points: a fallback when usage is not reported; roughly four characters per token.
</details>
13. **Done when:** the hand total and the code result both give 35.

### Stage 4.2: Reserve and settle, the daily cap
1. **Goal:** `DailyCostCap.reserve` refuses a call that would pass the day's cap, and `settle` replaces the reservation with the actual cost.
2. **Files the learner creates or edits:** `app/cost_cap.py` (`Reservation`, `_row_for_day`, `DailyCostCap`).
3. **Reference:** `code/app/cost_cap.py:27-30` (Reservation), `46-52` (`_row_for_day`), `55-67` (init, lock on line 67), `69-76` (reserve), `78-82` (settle), `84-88` (totals); `code/tests/test_cost_cap.py:23-43` (reserve blocks, settle releases, day reset) and `90-95` (concurrent reserves).
4. **Concepts to look up:** `threading.Lock`, `sessionmaker`, `session.begin()`, `session.get(..., with_for_update=True)`, `session.flush()`, `datetime.now(timezone.utc).date()`.
5. **Concept questions before coding:**
   a. Why reserve before the call, not check after it?
   <details><summary>Answer key (tutor only)</summary>Concurrent calls all pass a check made after the call and overshoot. Reserve first (ADR-003, option 1 and 3).</details>
   b. What does `with_for_update` do, and what does SQLite ignore?
   <details><summary>Answer key (tutor only)</summary>On PostgreSQL it locks the row across processes. SQLite ignores it. The threading lock covers one process only (`cost_cap.py:67`).</details>
   c. Why settle using the reservation's day and not today?
   <details><summary>Answer key (tutor only)</summary>A call that spans midnight UTC must settle on the day it was reserved on.</details>
6. **Pseudocode:**
   1. `reserve(estimate)`: take the process lock; open a transaction; get or create today's row with a row lock; if spent plus reserved plus estimate is over the cap, raise DailyCapExceeded; else add the estimate to reserved and return a Reservation with the day and the estimate.
   2. `settle(reservation, actual)`: take the lock; open a transaction; get the row for the reservation's day; subtract the reserved amount, never below 0; add the actual to spent.
   3. `totals()`: return spent and reserved for today, or (0, 0) when no row exists.
7. **Learner writes:** `Reservation`, `_row_for_day`, `DailyCostCap.__init__`, `reserve`, `settle`, `totals`.
8. **Review checklist (tutor):**
   - The cap check counts reserved as well as spent.
   - The check and the increment happen in one transaction, under the lock.
   - `settle` uses `reservation.day`.
   - `totals()` returns (0, 0) with no row.
   - The constructor rejects a cap of zero or less.
   - No LLM call happens in this class.
9. **Common mistakes:**
   - Checking spent only. Spot: `test_concurrent_reserves_do_not_overshoot` fails.
   - Using today's date in `settle`. Spot: a call spanning midnight settles on the wrong day.
   - Changing the row after the `begin()` block ends. Spot: the increment never commits.
10. **Verify:** by hand, in a script you write: cap 100, reserve 60 (OK), reserve 60 again (raises), settle the first reservation with an actual of 10, then totals returns (10, 0). Once conftest is in place: `pytest tests/test_cost_cap.py -q -k "reserve or settle or resets or overshoot"`. Pass looks like `4 passed`.
11. **Known reference issues:** `code/app/cost_cap.py:67` makes the lock per process; PostgreSQL row locking across processes is untested (ADR-003). A crash between reserve and settle is untested. The stuck reservation then counts against the day's cap until it rolls over, which fails closed (`cost_cap.py:69-82`; DESIGN section 9).
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why reserve before the call? Points: concurrent calls cannot overshoot.
2. What does the row lock buy on PostgreSQL? Points: correctness across processes; SQLite tests are single-process.
3. What does a crash between reserve and settle cost? Points: the reservation stays until midnight UTC; the cap fails closed.
</details>
13. **Done when:** the by-hand check passes, and the four named tests pass after conftest is restored.

### Stage 4.3: Generator, batch job and the on-miss path
1. **Goal:** one `VariantGenerator.generate` writes a pending variant from the LLM, charges it, and is called by both the batch job and the API's on-miss path, behind the outcome cache.
2. **Files the learner creates or edits:** `app/generator.py`, `app/batch.py`, `app/repository.py` (`has_open_variant`, `insert_pending_variant`), `app/lesson_service.py` (`_ensure_in_review` replaces the stage 3.2 stub; fix the docstring at lines 1-4).
3. **Reference:** `code/app/generator.py:18-33` (LEVEL_GUIDE and prompt), `36-46` (strip_fences and parse), `49-60` (text_of and usage_of), `63-82` (init and estimate), `84-109` (generate; 91-107 try, 108-109 finally); `code/app/batch.py:28-47` (run_batch, cap break 41-43); `code/app/repository.py:58-69` (has_open_variant) and `72-103` (insert_pending_variant); `code/app/lesson_service.py:68-83` (`_ensure_in_review`); `code/tests/test_generator.py:19-46`; `code/tests/test_lessons_api.py:46-56`.
4. **Concepts to look up:** `langchain_core.language_models.BaseChatModel`, `AIMessage.usage_metadata`, `asyncio.to_thread`, `try` and `finally`, `pydantic.BaseModel.model_validate_json`, `pydantic.ValidationError` (a ValueError subclass), `ReadThroughCache` as an outcome cache.
5. **Concept questions before coding:**
   a. Why is `settle` in a `finally` block (`generator.py:108-109`)?
   <details><summary>Answer key (tutor only)</summary>A timeout or bad JSON must still settle the reservation, or the cap leaks.</details>
   b. Why does bad JSON still cost money?
   <details><summary>Answer key (tutor only)</summary>The provider billed the tokens. The stored row is absent, but the spend is real (`test_generator.py:29-39`).</details>
   c. Why guard generation with the 30 s outcome cache and not only the lock?
   <details><summary>Answer key (tutor only)</summary>The outcome cache stops a retry storm when the provider is down, and it shares one generation across waiters (ADR-001 and ADR-002).</details>
6. **Pseudocode:**
   1. Prompt builder: fixed instruction text, the lesson title, the objective, the level and its guide; ask for JSON with `body_md` only.
   2. `strip_fences`: remove a leading code-fence line and a trailing fence, then strip whitespace.
   3. `parse_generated_lesson(raw)`: run `GeneratedLesson.model_validate_json` on the cleaned text.
   4. `generate(lesson_id, level)`: load the brief in a thread; raise LessonNotFound when missing; build the prompt; reserve the worst-case cost in a thread.
   5. In `try`: call `enquire_llm`; take the text; take usage or estimate it; compute the actual cost; parse (this raises on bad output, so no row is written); insert the pending variant in a thread; return its id.
   6. In `finally`: settle with the actual cost in a thread. If the call raised, the actual stays at the worst case.
   7. `run_batch(container, level, limit)`: for each lesson id up to the limit, skip if it has an approved version or an open variant; otherwise generate; stop at DailyCapExceeded and give the reason; count failures and continue.
   8. `_ensure_in_review`: outcome cache keyed by (lesson, level). Inner function: if an open variant exists, return pending_review; else generate. DailyCapExceeded returns unavailable. Any other exception is logged and returns unavailable. Success returns pending_review.
7. **Learner writes:** the prompt builder; `strip_fences`; `parse_generated_lesson`; `text_of`; `usage_of`; `VariantGenerator` with init, `estimate_paise` and `generate`; `BatchReport` and `run_batch`; `has_open_variant`; `insert_pending_variant`; `_ensure_in_review`.
8. **Review checklist (tutor):**
   - `settle` is in `finally`. `actual` is the worst case unless usage came back (`generator.py:90, 95, 108-109`).
   - Parsing runs before `insert_pending_variant`, so bad JSON writes no row.
   - The prompt takes no ids, levels or costs from the LLM. Ids come from the function arguments.
   - `insert_pending_variant` computes max plus one in one transaction and relies on the unique key for the race.
   - `_ensure_in_review` returns unavailable on every exception and never returns text (`lesson_service.py:77-79`).
   - `run_batch` stops at DailyCapExceeded and reports why.
9. **Common mistakes:**
   - Calling `enquire_llm` before `reserve`. Spot: `test_generation_is_blocked_before_any_llm_call` fails with calls above 0.
   - Settling only on success. Spot: `test_failed_call_settles_at_worst_case...` leaves a reservation.
   - Using `json.loads` and dict access. Spot: a body with the wrong type passes.
10. **Verify:** `pytest tests/test_generator.py -q` (pass looks like `5 passed`); `pytest tests/test_lessons_api.py::test_generation_stampede -q` (`1 passed`); `pytest tests/test_cost_cap.py -q` (`9 passed`). All run from the learner folder with conftest in place.
11. **Known reference issues:**
   - `code/app/lesson_service.py:1-4` docstring is wrong (see Stage 3.1). Fix it here.
   - Only the cap path to 503 is tested (`test_reads_return_503_when_the_cap_is_reached`). The LLM-exception path (`lesson_service.py:77-79`) has no test. DESIGN section 9 says to add a persistent-failure test in this phase.
   - `run_batch` skips only approved or open lessons, so a re-run after rejections spends again (`batch.py:33-36`). This is intended: each rejection needs a new version.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why settle in finally? Points: a timeout or bad output still releases the reservation and records the charge.
2. Why does bad JSON still charge? Points: the provider billed the tokens.
3. Why an outcome cache of 30 s? Points: no retry storm during an outage; one generation shared across concurrent waiters.
</details>
13. **Done when:** the three commands in Verify give 5, 1 and 9 passes.

**Phase 4 end**
- **Evidence Ledger prompt:** *Ran & Passed* (the 15 tests above), *Read statically* (the cap and the outcome cache), *Untested* (the LLM-exception path, and PostgreSQL row locks).
- **Senior interview questions:**
  1. A provider call times out after billing you. How does the cap stay correct? <details><summary>Hint (tutor only)</summary>DESIGN section 13, question 3. Reserve the worst case, settle to actual on success, settle the worst case on exception. Stuck reservations fail closed.</details>
  2. Single-flight stops duplicate generation in one process. What about two replicas? <details><summary>Hint (tutor only)</summary>DESIGN section 12, item 7. Two pending variants are possible; the shared cap still bounds spend.</details>
  3. Why 30 s for the outcome cache and not 300 s? <details><summary>Hint (tutor only)</summary>A transient failure must not block a lesson for five minutes. A success is caught by the open-variant check anyway.</details>
  4. Why parse LLM output with Pydantic and not trust the JSON? <details><summary>Hint (tutor only)</summary>Schema and length bounds (`schemas.py:61-64`). The LLM never chooses ids or costs (ADR-002).</details>

## Phase 5: Learner APIs (core)
Delivers: `GET /me/next-lesson` and `POST /progress`, both identified by `X-User-Id`. Done when: `test_progress_api.py` passes: isolation, header required (422), body `learner_id` rejected (422), unknown learner (401).

### Stage 5.1: Identity dependency and the append-only progress write
1. **Goal:** `POST /progress` appends one event for the header's learner, and a body with `learner_id` gets 422.
2. **Files the learner creates or edits:** `app/deps.py` (`CurrentLearner`, `get_container`, `get_current_learner`), `app/schemas.py` (`ProgressIn`, `ProgressOut`), `app/progress.py` (`learner_level`, `record_progress`), `app/routes_learning.py` (`post_progress`), `app/main.py` (include the learning router).
3. **Reference:** `code/app/deps.py:12-32`; `code/app/schemas.py:10-22`; `code/app/progress.py:13-32`; `code/app/routes_learning.py:16-25`; `code/app/main.py:11` and `30`; `code/tests/test_progress_api.py:37-59`.
4. **Concepts to look up:** `fastapi.Header(...)`, `Depends`, `ConfigDict(extra="forbid")`, `Field(min_length, max_length, ge, le)`, `Literal`, `uuid.uuid4`, `status_code=201`.
5. **Concept questions before coding, with hand maths:**
   a. Work out by hand: 2,000,000 learners x 5 lessons x 3 events a day. Average events per second, and the peak at x3.
   <details><summary>Answer key (tutor only)</summary>30,000,000 / 86,400 = 347.2 per second. Peak x3 = about 1,042 per second (DESIGN section 11).</details>
   b. Storage per day at 120 bytes per event, and for two years.
   <details><summary>Answer key (tutor only)</summary>30,000,000 x 120 bytes = 3.6 GB a day. For 730 days: about 2.6 TB raw. This is why the table is partitioned by month (ADR-003).</details>
   c. Why does a body field named `learner_id` return 422, and not get ignored?
   <details><summary>Answer key (tutor only)</summary>`extra="forbid"` makes a forged identity an error, so the bug shows in the test.</details>
6. **Pseudocode:**
   1. `get_current_learner`: read the `X-User-Id` header; strip it; reject empty or longer than 64 characters with 401; look up the learner's level in a thread; if None raise 401; return CurrentLearner.
   2. `ProgressIn`: lesson_id length 1 to 64; event_type one of four literals; optional score from 0 to 100; extra fields forbidden.
   3. `record_progress(sf, learner_id, body)`: in one transaction check the lesson exists (LessonNotFound if not); add one event with a new UUID string and the learner id from the header.
   4. Route: depend on the learner; run `record_progress` in a thread; map LessonNotFound to 404; return 201.
   5. Keep it append-only: no update or delete function.
7. **Learner writes:** `CurrentLearner`; `get_container`; `get_current_learner`; `ProgressIn`; `ProgressOut`; `learner_level`; `record_progress`; the `post_progress` route.
8. **Review checklist (tutor):**
   - `record_progress` takes the learner id from its argument, which the route builds from the header, never from the body (`progress.py:25`).
   - `ProgressIn` forbids extra fields (`schemas.py:12`).
   - `progress.py` has no update or delete function.
   - A missing header gives 422; an unknown learner gives 401 (`deps.py:28, 31`).
   - The lesson check and the insert share one transaction.
   - The route runs DB work through `asyncio.to_thread`.
9. **Common mistakes:**
   - Reading `body.learner_id`. Spot: removing `extra="forbid"` makes `test_body_cannot_name_the_learner` fail.
   - An integer `event_id`. Spot: the column is `String(36)` (`models.py:63`).
   - A sync DB call directly in the async route. Spot: no `to_thread`; the event loop blocks.
10. **Verify:** `pytest tests/test_progress_api.py -q` runs after Stage 5.2 and after Phase 6, because conftest imports the review router through `app.main`. Pass looks like `5 passed`.
11. **Known reference issues:** `progress.py` does not check that the learner exists. `deps.get_current_learner` does (`deps.py:29-31`), and SQLite does not enforce foreign keys, so the database does not guard this on SQLite. PostgreSQL does. The 100 ms progress-write target (N2) is not tested.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why the header and not the body? Points: identity is taken from the caller's header, and the body cannot name another learner.
2. Why append-only? Points: no lost updates; history for audit and replay (ADR-003).
3. What is 401 and what is 422? Points: 401 is an unknown identity; 422 is a malformed request, including a forbidden field or a missing header.
</details>
13. **Done when:** the two hand answers (347.2 a second and 3.6 GB a day) are given, and the tests pass after Stage 5.2.

### Stage 5.2: Next-lesson scan
1. **Goal:** `GET /me/next-lesson` returns the first lesson the learner has not completed that has approved content at their level, or 404.
2. **Files the learner creates or edits:** `app/repository.py` (`next_candidates`), `app/lesson_service.py` (`NEXT_SCAN_LIMIT`, `next_lesson`), `app/routes_lessons.py` (`next_lesson` route).
3. **Reference:** `code/app/repository.py:128-141`; `code/app/lesson_service.py:23` and `85-92`; `code/app/routes_lessons.py:33-41`; test `code/tests/test_progress_api.py:12-34`.
4. **Concepts to look up:** `select(...).where(... .not_in(subquery))`, `order_by`, `limit`, `scalars().all()`.
5. **Concept questions before coding:**
   a. Why a NOT IN subquery, and not a join?
   <details><summary>Answer key (tutor only)</summary>A learner's completed set is small. The subquery is clear, and phase 7 measures it (ADR-003).</details>
   b. Why scan only 20 candidates?
   <details><summary>Answer key (tutor only)</summary>Bounded work per request for the 150 ms target. The cost is that a learner far behind can get 404 (DESIGN section 12, item 3).</details>
   c. Why check approval per candidate through the pointer cache, and not in SQL?
   <details><summary>Answer key (tutor only)</summary>The pointer cache keeps the check cheap and keeps approval logic in one place (`lesson_service.py:89-90`).</details>
6. **Pseudocode:**
   1. `next_candidates(sf, learner_id, limit)`: build a subquery of lesson ids this learner completed; select lessons not in that set, ordered by position, limited.
   2. `next_lesson(learner_id, level)`: fetch candidates in a thread. For each in order, check `approved_version`. The first one with a version returns a NextLessonOut.
   3. Return None when no candidate has approved content.
   4. Route: depend on the learner; call `next_lesson`; raise 404 when None.
7. **Learner writes:** `next_candidates`; `LessonService.next_lesson`; the `next_lesson` route.
8. **Review checklist (tutor):**
   - The completed subquery filters on `learner_id` and on `event_type == 'completed'`.
   - Ordering uses catalogue `position`.
   - Approval is checked per candidate through `approved_version`, not with raw SQL on variants.
   - The route returns 404 with a message when None.
   - `NEXT_SCAN_LIMIT` is a named constant (`lesson_service.py:23`).
   - The level comes from the dependency, not a query parameter.
9. **Common mistakes:**
   - No `learner_id` filter on the completed subquery. Spot: test_progress_api.py:24-28 fails, because one learner's completions hide lessons from others.
   - No `order_by`. Spot: the next lesson changes between calls.
   - Returning the first candidate without the approval check. Spot: a learner is sent to a lesson with only pending content.
10. **Verify:** `pytest tests/test_progress_api.py -q` after Phase 6 (see Stage 5.1). Pass looks like `5 passed`. Then write one extra test: 25 lessons, the first 20 unapproved, the 21st approved. Expect the current code to return 404. That exposes the scan limit.
11. **Known reference issues:** the next-lesson scan looks at 20 candidates only (`lesson_service.py:23`; `repository.py:128-141`). If the first 20 uncompleted lessons have no approved content, the reply is 404 even when a later lesson is approved. That breaks F2 for learners far behind (DESIGN section 12, item 3). No test covers it.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why filter completions by learner? Points: isolation; the test proves it.
2. Why bound the scan? Points: bounded latency; the trade-off is a 404 that is wrong for far-behind learners.
3. Why use the pointer cache inside the loop? Points: each check is a cache hit most of the time.
</details>
13. **Done when:** the five progress tests pass, and the extra 25-lesson case has been run and its result recorded.

**Phase 5 end**
- **Evidence Ledger prompt:** *Ran & Passed* (progress tests, after Phase 6), *Read statically* (the scan limit), *Untested* (the 100 ms write target).
- **Senior interview questions:**
  1. How do you compute "completed" at 347 writes a second? <details><summary>Hint (tutor only)</summary>DESIGN section 13, question 4. Indexed query, NOT IN versus a materialised view, partitioning by month.</details>
  2. Why must learner identity never be a client-chosen body field? <details><summary>Hint (tutor only)</summary>Architecture invariant: user_id comes from the request only. `extra="forbid"` enforces it.</details>
  3. Why is the 20-candidate cap a correctness problem and not only a performance problem? <details><summary>Hint (tutor only)</summary>A 404 tells the client that nothing is approved, which is false. It is a wrong answer.</details>
  4. How would you partition `progress_events` by month without breaking the queries? <details><summary>Hint (tutor only)</summary>Partition on `created_at`; keep the learner filter on every query; each query prunes to the months it needs; the subquery runs across partitions.</details>

## Phase 6: Human review (core)
Delivers: `GET /reviews/pending`, `POST /reviews/{variant_id}` and the reviewer allow-list. Done when: `test_review.py` passes: 403 for a non-reviewer, idempotent repeat, 409 on a conflict, 404 for an unknown variant.

### Stage 6.1: Decision state machine and audit row
1. **Goal:** `decide_variant` moves a pending variant to approved or rejected once, writes one audit row for that change, and returns `changed: false` for a repeat of the same decision.
2. **Files the learner creates or edits:** `app/reviews.py`.
3. **Reference:** `code/app/reviews.py:11-16` (ReviewResult), `20-45` (decide_variant: lookup 27-30, repeat 31-32, conflict 33-34, change and audit 35-45); `code/tests/test_review.py:11-29` (repeat and conflict).
4. **Concepts to look up:** `session.get(..., with_for_update=True)`, `dataclass(frozen=True)`, `ReviewConflict`, `LookupError`, `session.begin()`, `ReviewDecision`.
5. **Concept questions before coding:**
   a. Why read the variant with a row lock before deciding?
   <details><summary>Answer key (tutor only)</summary>Two reviewers, or a double click, race on the same row. The second must see the first one's status.</details>
   b. Why is a repeat of the same decision not an error?
   <details><summary>Answer key (tutor only)</summary>Double clicks and retries must be safe. `changed: false` tells the caller that nothing changed.</details>
   c. Why 409 for a conflicting decision and not last-write-wins?
   <details><summary>Answer key (tutor only)</summary>Approved text must not flip silently. The first decision stands, and the caller sees the conflict.</details>
6. **Pseudocode:**
   1. In one transaction, load the variant with a row lock. If it does not exist, raise LookupError.
   2. If its status already equals the requested decision, return a result with `changed` false and write nothing.
   3. If its status is not pending, raise ReviewConflict naming the current status.
   4. Otherwise set the status to the decision, add one ReviewDecision row (reviewer, decision, reason, time), and return `changed` true.
7. **Learner writes:** `ReviewResult` dataclass; `decide_variant(sf, variant_id, reviewer_id, decision, reason)`.
8. **Review checklist (tutor):**
   - The variant row is read with `with_for_update=True` inside `begin()`.
   - The same-decision check runs before the pending check (`reviews.py:31-34`).
   - An audit row is written only when the status changes.
   - `changed` is false for a repeat (`test_review.py:19`).
   - An unknown variant raises LookupError.
   - The function does not touch the cache. The route does (`routes_review.py:41`).
9. **Common mistakes:**
   - Writing an audit row on every call. Spot: a double click creates two rows, which breaks the one-row-per-variant assumption that the Phase 8 first-pass metric relies on.
   - Checking pending before the same-decision check. Spot: a repeat approval returns 409, and `test_repeat_decision_is_idempotent` fails.
   - No row lock. Spot: two reviewers both see pending and both succeed on PostgreSQL.
10. **Verify:** after Stage 6.2, `pytest tests/test_review.py -q`. Pass looks like `4 passed`.
11. **Known reference issues:**
   - A reviewer can approve an older pending version after a newer one is approved. The pointer uses the highest approved version (`repository.py:27-35`), so the older approval is recorded but never served. Ask the learner to decide: reject it as stale, or accept it.
   - Two replicas approving at once: untested (DESIGN section 9).
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why the row lock? Points: a race between reviewers and double clicks.
2. Why changed false for a repeat? Points: idempotency; a safe retry.
3. Why 409 for a conflict? Points: the first decision stands; the caller must see the conflict.
</details>
13. **Done when:** after Stage 6.2, the four review tests pass.

### Stage 6.2: Reviewer allow-list, pending list and the routes
1. **Goal:** only allow-listed reviewers can list pending variants and decide; a decision clears the pointer and outcome caches in this process.
2. **Files the learner creates or edits:** `app/deps.py` (`get_reviewer`), `app/schemas.py` (`ReviewIn`, `ReviewOut`, `PendingReviewOut`), `app/repository.py` (`pending_variants`), `app/routes_review.py`, `app/lesson_service.py` (`invalidate`), `app/main.py` (include the review router).
3. **Reference:** `code/app/deps.py:35-42`; `code/app/config.py:70` (reviewer parse, from Phase 0); `code/app/schemas.py:39-58`; `code/app/repository.py:106-125`; `code/app/routes_review.py:17-23` (list), `26-42` (decide), `41` (invalidate call); `code/app/lesson_service.py:94-97`.
4. **Concepts to look up:** `Header(...)`, `Query(20, ge=1, le=100)`, `HTTPException`, `response_model=list[...]`, `Literal["approved", "rejected"]`.
5. **Concept questions before coding:**
   a. Why is the allow-list a setting and not a database table in this build?
   <details><summary>Answer key (tutor only)</summary>It is a placeholder for real roles. ADR and DESIGN section 8 say to replace it with Entra ID app roles later.</details>
   b. Why invalidate after the decision and not before?
   <details><summary>Answer key (tutor only)</summary>Invalidating first lets a read in between reload the old pointer and cache it for 300 s.</details>
   c. What does `Query(ge=1, le=100)` protect against?
   <details><summary>Answer key (tutor only)</summary>A reviewer pulling the whole table in one request.</details>
6. **Pseudocode:**
   1. `get_reviewer`: read `X-Reviewer-Id`, strip it; if it is not in `settings.reviewer_ids`, raise 403.
   2. `list_pending(limit)`: query pending variants with lesson titles, ordered by variant id, in a thread.
   3. `decide(variant_id, body)`: call `decide_variant` in a thread; LookupError gives 404; ReviewConflict gives 409 with its message; on success call `lesson_service.invalidate(lesson_id, level)`; return ReviewOut.
   4. `invalidate(lesson_id, level)`: invalidate the pointer key and the outcome key.
7. **Learner writes:** `get_reviewer`; `ReviewIn`, `ReviewOut`, `PendingReviewOut`; `pending_variants`; `routes_review.py` with both routes; `LessonService.invalidate`.
8. **Review checklist (tutor):**
   - `get_reviewer` checks exact membership in `settings.reviewer_ids`, not a prefix or a substring.
   - `ReviewIn` forbids extra fields, and `reason` is at most 500 characters (`schemas.py:43`).
   - `pending_variants` filters on the pending status in SQL.
   - The 409 body names the current status; the 404 message is fixed.
   - `invalidate` runs only after a successful `decide_variant` (`routes_review.py:41`), and clears both pointer and outcome keys (`lesson_service.py:96-97`).
   - The decision route returns `changed`.
9. **Common mistakes:**
   - No `get_reviewer` on the pending list. Spot: a non-reviewer gets `body_md`.
   - Invalidating before the decision. Spot: a read between the two calls caches the old pointer.
   - A default on the reviewer header. Spot: a missing header passes.
10. **Verify:** `pytest tests/test_review.py -q` (`4 passed`), then `pytest -q` from the learner folder. The reference suite has 41 tests by count (not run): 1 app, 5 cache, 7 config, 9 cost cap, 5 generator, 5 lessons API, 5 progress, 4 review.
11. **Known reference issues:** `code/app/routes_review.py:41` clears only this process. Other replicas keep the old pointer for up to 300 s (DESIGN section 9, "Two replicas approve"; section 12, item 7). The pending list has a limit but no cursor for paging.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why exact membership for reviewers? Points: a prefix match lets a similar name approve.
2. Why invalidate after the commit? Points: a read between invalidate and commit reloads the old state.
3. What does the cross-replica limit mean for a reviewer? Points: an approval can take up to 300 s to be served on another replica.
</details>
13. **Done when:** the four review tests pass and the full suite is green.

**Phase 6 end**
- **Evidence Ledger prompt:** *Ran & Passed* (review tests and full suite), *Read statically* (the cache invalidation), *Untested* (two replicas approving the same variant).
- **Senior interview questions:**
  1. Why is a repeat decision safe and an opposite decision a 409? <details><summary>Hint (tutor only)</summary>DESIGN section 9, "Double-click approve".</details>
  2. Why an allow-list and not roles in this build? <details><summary>Hint (tutor only)</summary>DESIGN section 8. Name what roles would add: per-tenant scope, audit by identity provider.</details>
  3. Why keep an audit row per change, and who reads it? <details><summary>Hint (tutor only)</summary>Phase 8 uses it for the first-pass approval rate.</details>
  4. What breaks when two replicas approve the same variant at once? <details><summary>Hint (tutor only)</summary>DESIGN section 9. The database row lock works across processes. The pointer invalidation does not reach the other replica for up to 300 s.</details>

## Phase 7: Load and cache evidence (extra)
Delivers: a load script for `GET /lessons` at 350 requests per second, and cache counters exposed at `/health`. Done when: a staging report shows p95 under 30 ms on cache hits, a content-cache hit ratio of at least 95%, and the pointer-miss path measured too (DESIGN section 12, item 8). Live, not offline.

### Stage 7.1: Counters at /health and the hit-ratio arithmetic
1. **Goal:** `/health` reports the content and pointer hit ratios separately, and the learner has the expected numbers by hand before the load test.
2. **Files the learner creates or edits:** `app/main.py` (the health route), `app/lesson_service.py` (a small accessor if needed).
3. **Reference:** `code/app/cache.py:28-29` (counters) and `65-67` (`hit_ratio`); `code/app/lesson_service.py:48-50` (three caches); `code/app/main.py:33-35` (health returns status only). The reference does not expose counters at `/health`; this is new code. Hit-ratio design: `docs/DESIGN.md:181-188`.
4. **Concepts to look up:** `ReadThroughCache.hit_ratio()`, `hits`, `misses`, `request.app.state`, p95 and mean, Locust `HttpUser` or k6.
5. **Concept questions before coding, with hand maths:**
   a. Work out by hand: 10,000,000 lesson reads a day, average and peak (x3). Why does the test target 350?
   <details><summary>Answer key (tutor only)</summary>10,000,000 / 86,400 = 115.7 per second; peak x3 = 347. The test rounds up to 350 for headroom (DESIGN section 11).</details>
   b. Work out the floor on the content hit ratio: 6,000 keys, at most 24 misses a day per key per replica, 4 replicas.
   <details><summary>Answer key (tutor only)</summary>6,000 x 24 x 4 = 576,000 misses. 1 - 576,000 / 10,000,000 = 94.24%. That is below the 95% target, so the target has to be measured, not assumed.</details>
   c. Pointer loads a day: 6,000 keys x 4 replicas x 288 loads each (300 s TTL). Why does the hit ratio not count them?
   <details><summary>Answer key (tutor only)</summary>6,000 x 4 x 288 = 6.9 million, about 80 a second. The content ratio counts content lookups only. Pointer misses still reach PostgreSQL (DESIGN section 12, item 8).</details>
6. **Pseudocode:**
   1. Expose hits, misses and hit ratio for both the pointer cache and the content cache in the health payload.
   2. Read the counters from `request.app.state.container.lesson_service` inside the health route.
   3. Keep `status: ok` as the first key so the existing contract holds.
   4. Make no DB call in the health route.
7. **Learner writes:** the health route with `status`, `content_hit_ratio` and `pointer_hit_ratio`, plus hit and miss counts; the accessor in `lesson_service.py` if the route needs it.
8. **Review checklist (tutor):**
   - `/health` still returns `status: ok` and makes no DB call.
   - Both ratios are reported separately, from `hit_ratio()`.
   - The payload says the counters are per process (or includes a process id).
   - `hit_ratio()` returns 0.0 before any reads.
   - The 94.24% floor is written next to the measured numbers in the report.
9. **Common mistakes:**
   - Reporting only the content ratio and calling it the 30 ms path. Spot: the pointer ratio is missing from the report.
   - Averaging the ratios across replicas. Spot: the average of ratios is not the ratio of sums. Add the counts first.
   - Resetting the counters on each health call. Spot: values drop between calls.
10. **Verify:** offline, `pytest tests/test_cache.py::test_hit_and_miss_are_counted -q` (`1 passed`). Live: after 1,000 GETs of one approved lesson, `curl -s localhost:8000/health` should show one content miss and 999 content hits (0.999), and one pointer miss.
11. **Known reference issues:** `code/app/main.py:33-35` returns status only, so counters at `/health` are new work. The hit ratio counts content-cache lookups only. The pointer cache has its own counters (`lesson_service.py:48`), and DESIGN section 12, item 8 requires both to be reported.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why measure the pointer-miss path? Points: a pointer miss still hits PostgreSQL, and that path can be up to 69% of reads (DESIGN section 11).
2. Why not average the ratios? Points: the weights differ; sum the counts, then divide.
3. What does 94.24% mean? Points: the worst case from the stated assumptions, not a measured result.
</details>
13. **Done when:** `/health` shows both ratios, and the counters match the hand maths on a known run.

### Stage 7.2: Load script and the staging run
1. **Goal:** a load test runs `GET /lessons` at 350 requests per second on staging and records p95 on hits, p95 on misses, and both hit ratios.
2. **Files the learner creates or edits:** `load/lessons_load.py` (Locust) or `load/lessons.js` (k6), outside `app/`.
3. **Reference:** no load script exists in `code/`. Use `docs/PHASES.md` row 7, and `docs/DESIGN.md:158-163` (evals and load target) with `docs/DESIGN.md:166-200` (budget).
4. **Concepts to look up:** Locust `HttpUser`, `@task`, `constant_throughput` or k6 `constant-arrival-rate`, p95, coordinated omission, warm-up.
5. **Concept questions before coding:**
   a. Why an open model (arrival rate) and not a fixed number of users?
   <details><summary>Answer key (tutor only)</summary>A fixed-user model slows down when the server slows, so the measured latency looks better than users would see. This is coordinated omission. An arrival rate keeps sending requests.</details>
   b. Why warm the cache before measuring hits?
   <details><summary>Answer key (tutor only)</summary>A cold cache measures the miss path, not the hit path.</details>
   c. Why measure misses separately?
   <details><summary>Answer key (tutor only)</summary>DESIGN section 12, item 8: the 30 ms target covers only reads where both caches hit.</details>
6. **Pseudocode:**
   1. Build a list of approved lesson ids and levels from the staging catalogue.
   2. Warm-up: request each key once. Exclude these from the reported numbers.
   3. Hit phase: run at a constant arrival rate of 350 per second for a fixed duration.
   4. Miss phase: after a restart or after the TTLs expire, run the same rate and record latency separately.
   5. Read `/health` before and after each phase. Record p95 per phase and both hit ratios.
   6. Write the numbers with their source: the command, the date, and the replica count.
7. **Learner writes:** the load script with two phases and the `/health` reads.
8. **Review checklist (tutor):**
   - The rate is requests per second, not users.
   - Warm-up is excluded from the reported percentiles.
   - The report shows p95, not only the mean.
   - Both ratios come from `/health` before and after each phase.
   - The run uses staging PostgreSQL, not SQLite.
   - The replica count is stated. The 4 in DESIGN is an assumption.
9. **Common mistakes:**
   - Running against SQLite. Spot: latency far below anything PostgreSQL would show.
   - Including warm-up requests. Spot: p95 looks better than it is.
   - Sampling `/health` from one replica and reporting it for all. Spot: the counters are per process.
10. **Verify:** live only. Pass means p95 under 30 ms on the hit phase, content hit ratio at least 0.95, and a pointer-miss p95 recorded. Until the run, mark it Untested.
11. **Known reference issues:** no load script in the reference. The 30 ms target covers only reads where both caches hit (DESIGN section 12, item 8).
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why p95? Points: the tail is what learners feel; the mean hides it.
2. What is coordinated omission? Points: a closed load model slows its own arrivals when the server is slow, so latency looks better.
3. Why keep the miss phase separate? Points: the miss path has its own latency and reaches PostgreSQL.
</details>
13. **Done when:** a staging report exists with p95 for hits and misses, and both hit ratios, with the command and date.

**Phase 7 end**
- **Evidence Ledger prompt:** *Ran & Passed* (the offline counter test), *Read statically* (the counter wiring), *Untested* (the staging load run until it is done).
- **Senior interview questions:**
  1. Why report p95 and not the average? <details><summary>Hint (tutor only)</summary>Tail latency is what the learner feels.</details>
  2. Why is 94.24% the floor, and what would move it? <details><summary>Hint (tutor only)</summary>A longer content TTL is safe because versions are immutable (DESIGN section 11). A shared cache removes the per-replica misses.</details>
  3. What is coordinated omission, and how does an open-model load avoid it? <details><summary>Hint (tutor only)</summary>Closed-model load slows its own arrivals when the server is slow. An arrival rate keeps sending.</details>
  4. How do you combine hit ratios across four replicas? <details><summary>Hint (tutor only)</summary>Sum the hits and the misses, then divide. Do not average the ratios.</details>

## Phase 8: Live evals and reviewer loop (extra)
Delivers: a 50-objective schema eval per level, a first-pass approval rate, and a factual spot check of 30 lessons. Done when: schema-valid output is at least 99%, and first-pass approval is at least 80%, or the prompt is reworked before more spend.

### Stage 8.1: Schema-valid eval and its cost
1. **Goal:** an eval script calls the real LLM on 50 objectives per level, counts schema-valid JSON using the production parser, and computes the cost from usage in plain Python.
2. **Files the learner creates or edits:** `evals/schema_eval.py` (outside `app/`), and a list of 50 objectives per level that the learner or the product lead writes.
3. **Reference:** no eval file in `code/`. Reuse `code/app/schemas.py:61-64` (GeneratedLesson), `code/app/generator.py:36-46` (strip_fences and parse), `code/app/generator.py:49-60` (text_of and usage_of), and `code/app/cost_cap.py:38-43` (cost_paise). Spec: `docs/DESIGN.md:158-159`.
4. **Concepts to look up:** `pydantic.ValidationError`, `GeneratedLesson.model_validate_json`, `get_llm` (`app/core/llminfo.py`), `enquire_llm`, `asyncio.run`, `collections.Counter`.
5. **Concept questions before coding, with hand maths:**
   a. Work out by hand: 50 objectives x 3 levels = 150 calls at 35 paise each. What does one run cost?
   <details><summary>Answer key (tutor only)</summary>150 x 35 = 5,250 paise = 52.50 INR (at the assumed prices).</details>
   b. Why is the schema rate an LLM eval but the cost a Python sum?
   <details><summary>Answer key (tutor only)</summary>Architecture invariant: money is plain Python, never LLM output. The LLM only produces the text.</details>
   c. Why use the production parser in the eval?
   <details><summary>Answer key (tutor only)</summary>The eval must measure the production path. A copied check can pass while production fails.</details>
6. **Pseudocode:**
   1. Load 50 objectives per level from the learner's own list (not the test fixtures).
   2. For each objective and level, build the prompt with the same builder the generator uses.
   3. Call `enquire_llm`. Read usage. Compute the cost with `cost_paise`.
   4. Run `parse_generated_lesson` on the text. Count valid and invalid per level. Keep the first failing raw text per level for review.
   5. Print the rate per level, the total paise, and the average cost per call.
7. **Learner writes:** `evals/schema_eval.py` with `run_eval(level, objectives)` returning counts and the sum of paise.
8. **Review checklist (tutor):**
   - The eval uses `parse_generated_lesson`, not its own JSON check.
   - Cost comes from `cost_paise` and the usage returned by the call, not from a price the model reports.
   - The objectives are written by a person, not generated by the LLM under test.
   - The rate is valid divided by total, per level.
   - Failing raw text is saved for review, not only counted.
   - The key is read through `get_llm` from the environment, and the script prints no secret.
9. **Common mistakes:**
   - Counting an empty body as valid. Spot: `min_length=40` in `schemas.py:64` must hold.
   - One count for all levels. Spot: the levels are not reported separately.
   - Running against the fake LLM and calling it a live result. Spot: the output names the model as "fake-model".
10. **Verify:** `python evals/schema_eval.py --level beginner` (the learner's CLI) prints the rate and the paise. Target: at least 99% valid across 50 calls, per level. This is live, and it needs a real key in the environment.
11. **Known reference issues:** no eval code exists in the reference, and PHASES row 8 is the only spec. `schemas.py:64` allows up to 8,000 characters, while the prompt asks for under 400 words (`generator.py:32`). Check both limits in the eval.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why 99% and not 100%? Points: the target allows for rare malformed output; the failures are kept for review.
2. Why use the production parser? Points: the eval measures what production does.
3. Why is cost not from the model? Points: money is computed in Python from usage and config.
</details>
13. **Done when:** the per-level rate and total cost print, and either the 99% target is met or the prompt is reworked (Evidence Ledger).

### Stage 8.2: First-pass approval and cost per approved variant
1. **Goal:** from the database, compute the first-pass approval rate and the cost per approved variant, and check both against the budget by hand.
2. **Files the learner creates or edits:** `evals/review_metrics.py`.
3. **Reference:** `code/app/models.py:39-56` (variant status and `cost_paise`), `code/app/models.py:71-79` (review decisions), `code/app/reviews.py:31-45` (one audit row per status change). Budget: `docs/DESIGN.md:190-199`.
4. **Concepts to look up:** `func.count`, `func.sum`, `group_by`, `filter`, integer paise divided to INR (÷100), `Decimal`.
5. **Concept questions before coding, with hand maths:**
   a. At 35 paise per generated variant and 80% approval, what does an approved variant cost?
   <details><summary>Answer key (tutor only)</summary>Total spend includes rejected generations. 35 / 0.8 = 43.75 paise = 0.4375 INR, shown as 0.44 INR. That is under N4's 0.45 INR, if the assumptions hold.</details>
   b. How many generations does the default 500 INR daily cap allow?
   <details><summary>Answer key (tutor only)</summary>500 INR = 50,000 paise. 50,000 / 35 = 1,428.6, so 1,428 full generations.</details>
   c. One full pass over 6,000 approved variants: total cost and days at the cap.
   <details><summary>Answer key (tutor only)</summary>6,000 / 0.8 = 7,500 generations x 35 = 262,500 paise = 2,625 INR. At 500 INR a day that is 5.25 days.</details>
   d. Why does counting decision rows give the first-pass rate?
   <details><summary>Answer key (tutor only)</summary>Only an actual change writes a row (`reviews.py:31-45`). Each variant has at most one row, so approved rows divided by all rows is the first-pass rate. Nothing in the schema enforces this, so the code is the guarantee.</details>
6. **Pseudocode:**
   1. First-pass rate: count decision rows with decision approved; divide by the total count of decision rows.
   2. Cost per approved variant: sum `cost_paise` over all variants, including rejected ones; divide by the count of approved variants; convert paise to INR by dividing by 100.
   3. Compare the cost to N4 (0.45 INR) and the daily cap. Print the numbers with two decimals for INR.
7. **Learner writes:** `evals/review_metrics.py` with one function per metric.
8. **Review checklist (tutor):**
   - The cost numerator covers all variants, including rejected ones. The denominator is approved variants only.
   - The first-pass rate uses decision rows, not the variant status.
   - Money stays in integer paise until the final division.
   - The database URL comes from environment names, never a literal.
   - The printed numbers match the hand maths within rounding.
9. **Common mistakes:**
   - Summing only approved costs. Spot: the cost per approved variant comes out too low.
   - Counting repeat decisions as extra rows. Spot: the first-pass rate drops below the true value.
   - Mixing paise and INR. Spot: a value 100 times off.
10. **Verify:** run the metrics against the staging database. Check the printed cost against 0.44 INR and the first-pass rate against the reviewer's own count. Hand check: 1,428 generations per cap day and 2,625 INR per full pass.
11. **Known reference issues:** prices are assumptions (`code/app/config.py:18-19`; DESIGN section 11; open question 6). `code/app/models.py:71-79` has an index on `variant_id` but no unique constraint, so the one-row-per-variant rule rests only on `reviews.py:31-45`. A future change could break the metric without any error.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why include rejected generations in the cost? Points: they were paid for; excluding them understates the real cost per approved variant.
2. Why is the first-pass rate a proxy? Points: it measures reviewer agreement on first sight, not accuracy.
3. Why keep money in paise until the last step? Points: exact integer arithmetic, then one conversion.
</details>
13. **Done when:** both metrics print, and the cost figure is checked against the hand maths.

**Phase 8 end**
- **Evidence Ledger prompt:** *Ran & Passed* (only the metrics that were run against a real database), *Read statically* (the formulas), *Untested* (live eval results until they are run).
- **Senior interview questions:**
  1. Why can an LLM judge not replace the first-version human review? <details><summary>Hint (tutor only)</summary>ADR-002, option 4. There is no offline evidence the judge is accurate. Use it later as a live check.</details>
  2. What does a high first-pass approval rate prove, and what does it not prove? <details><summary>Hint (tutor only)</summary>It shows reviewer agreement on first sight. It does not prove factual accuracy, which needs the spot check.</details>
  3. First-pass approval is 65%. What do you do before spending more? <details><summary>Hint (tutor only)</summary>DESIGN section 10: rework the prompt and rerun the schema eval before more generation.</details>
  4. Why compute cost from the database and not from the provider's price? <details><summary>Hint (tutor only)</summary>Prices change and the provider's reported price may not match your contract. The cost is computed from config and usage, as an architecture invariant.</details>

## Phase 9: Ship and retro
Delivers: a Dockerfile, env names in the deploy config, an ADR review, and a retro with measured numbers. Done when: the app is deployed behind a health check, and the retro records the measured p95, the hit ratio and the cost per approved variant.

### Stage 9.1: Container, env names and the health check
1. **Goal:** the API runs in a container, takes its settings only from environment names, and the platform health check calls `/health`.
2. **Files the learner creates or edits:** `Dockerfile`, `.dockerignore`, and a deploy file that lists env names only (the host is the learner's choice).
3. **Reference:** no Dockerfile in `code/`. Use `code/.env.example:1-24` (names only), `code/app/main.py:33-35` (health), `code/app/main.py:16-24` (lifespan builds and disposes the container), and `code/requirements.txt:1-12`.
4. **Concepts to look up:** Docker `FROM`, `COPY`, `RUN pip install -r`, `CMD`, `EXPOSE`, `.dockerignore`, runtime env injection, health probe, lifespan shutdown.
5. **Concept questions before coding:**
   a. Why must `.env` be excluded from the image?
   <details><summary>Answer key (tutor only)</summary>A secret baked into an image sits in every layer and every registry copy. Inject secrets at run time.</details>
   b. Why should the health probe not check the database?
   <details><summary>Answer key (tutor only)</summary>A liveness probe that fails on a DB outage makes the platform restart a healthy process. A readiness check is a separate choice.</details>
   c. Why one worker per container when the caches are per process?
   <details><summary>Answer key (tutor only)</summary>Scale by replicas knowing the cross-replica limit (DESIGN section 12, item 7). Multiple workers inside one container have the same per-process limit with less visibility.</details>
6. **Pseudocode:**
   1. Base image: Python 3.11 or newer. Set the working directory. Copy the requirements file and install it.
   2. Copy the app code. In `.dockerignore`, exclude `.env` and its variants, `tests/`, and the learner's `load/` and `evals/` folders.
   3. Start uvicorn on the app object, binding to all interfaces, on a port set by the platform.
   4. Point the platform health probe at `/health`.
   5. In the deploy file, list the names from `.env.example` with placeholder values. Put the real values in the platform's secret store.
7. **Learner writes:** `Dockerfile`, `.dockerignore`, the deploy file with names only.
8. **Review checklist (tutor):**
   - `.dockerignore` excludes `.env` and its variants.
   - No secret is set in the Dockerfile (`ENV LLM_API_KEY=...` is a failure).
   - The base image is Python 3.11 or newer, as the code README says.
   - CMD runs `uvicorn app.main:app` on all interfaces.
   - The probe path is `/health`, which returns 200 (`main.py:33-35`).
   - The deploy file lists only the names in `.env.example`.
9. **Common mistakes:**
   - `COPY . .` with no `.dockerignore`. Spot: `.env` is in the image.
   - `DATABASE_URL` pointing at localhost. Spot: connection refused inside the container.
   - A missing setting. Spot: the container crash-loops, and the log names the missing variables (the lifespan builds the container at startup, `main.py:19`). That is the intended fail-fast behaviour.
10. **Verify:** `docker build -t p14-api .`, then `docker run --env-file <an env file outside the repo> -p 8000:8000 p14-api`, then `curl -s localhost:8000/health`. Pass returns `{"status":"ok"}`.
11. **Known reference issues:** no Dockerfile exists in the reference. `code/app/main.py:40` builds the app object at import, but the container is built only in the lifespan (`main.py:16-19`), so a missing setting shows up as a crash at start-up. The reference `DATABASE_URL` example uses the psycopg driver, and `psycopg[binary]` is in `code/requirements.txt:9`.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why keep `.env` out of the image? Points: secrets in layers are copied everywhere.
2. Why a health probe without a DB check? Points: liveness versus readiness.
3. Why replicas and not workers? Points: per-process caches; the cross-replica limit must be stated.
</details>
13. **Done when:** the container returns `{"status":"ok"}` on `/health` locally, and the deploy file contains names only.

### Stage 9.2: ADR review and the retro with measured numbers
1. **Goal:** a short retro that quotes only measured numbers, each with its source, and checks each ADR against what the code does.
2. **Files the learner creates or edits:** one retro file in the learner folder, only if the learner wants one. Do not create it unless asked.
3. **Reference:** `excersices/AWS-Capstone-Projects/p14-adaptive-learning-design/docs/adr/ADR-001-read-through-cache-single-flight.md:16-31`, `docs/adr/ADR-002-pregenerate-with-human-review.md:16-29`, `docs/adr/ADR-003-append-only-progress-and-capped-generation.md:21-32`; `docs/DESIGN.md:166-221` (budget, assumptions, open questions 1 to 8).
4. **Concepts to look up:** ADR structure (context, options, decision, consequences); percentiles; "measured versus assumed"; evidence ledger.
5. **Concept questions before coding:**
   a. Which ADR claim is arithmetic, not a measurement?
   <details><summary>Answer key (tutor only)</summary>The 94.2% hit-ratio floor in ADR-001 and DESIGN section 11 is arithmetic from assumptions (6,000 keys, 4 replicas, 24 misses a day). Label it that way.</details>
   b. What is the difference between a measured number and an assumption?
   <details><summary>Answer key (tutor only)</summary>An assumption (prices, tokens, 4 replicas, 80% approval) needs replacing with the measured value. Until then, it stays labelled as assumed.</details>
   c. Which DESIGN number would you distrust most?
   <details><summary>Answer key (tutor only)</summary>The 300 reviewer hours and 80% approval rest on assumptions, and reviewer capacity is the real bottleneck (ADR-002).</details>
6. **Pseudocode:**
   1. For each ADR, read the decision and the consequences. Check each claim against the code in one line.
   2. Collect the measured numbers: p95 and hit ratios (Stage 7.2), schema-valid rate (8.1), first-pass rate and cost per approved variant (8.2).
   3. For each DESIGN value marked assumption, write the measured value or "still assumed".
   4. Write the retro: what held, what broke, and which DESIGN open questions the run answered.
7. **Learner writes:** the retro notes, with a table of measured versus assumed values and a source for each measured value.
8. **Review checklist (tutor):**
   - Every measured number has a source: a command, a report, or a query.
   - Assumed values are labelled as assumed.
   - The 94.2% floor is labelled as arithmetic and checked against the measured hit ratio.
   - Untested consequences (cross-replica invalidation, crash between reserve and settle) are stated as untested.
   - The retro names at least one point where the design breaks as traffic grows, as the project brief asks.
   - No `.env` value appears in any file (AGENTS.md session-end rule).
9. **Common mistakes:**
   - Quoting the 0.44 INR figure as measured. Spot: the retro has no source line for it.
   - Averaging p95 across runs. Spot: p95 needs the raw samples of each run.
   - Writing "tested across replicas". Spot: the open items table says this is untested.
10. **Verify:** `grep -rn "LLM_API_KEY=" <learner folder>` should show placeholder names only, never a real value. The learner runs it.
11. **Known reference issues:** DESIGN section 12 items 1 to 8 remain open. The code README "Review pass" lists the untested items: cross-replica invalidation and duplicate generation, the pointer-miss path not in the hit ratio, the crash between reserve and settle, and assumed prices. The P14 row of the open items table says cross-replica invalidation is untested.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Which consequence is most likely to surprise in production? Points: the cross-replica pointer delay, up to 300 s, and duplicate pending variants.
2. What changes between one replica and four? Points: invalidation, duplicate generation, and the shared cap still bounding spend.
3. Which open question would you answer first, and why? Points: reviewer capacity (item 1), because it decides the operating model.
</details>
13. **Done when:** the retro lists every measured number with its source, and labels the rest as assumed or untested.

**Phase 9 end**
- **Evidence Ledger prompt:** *Ran & Passed* (the container health check, the metrics that were run), *Read statically* (ADR claims), *Untested* (cross-replica behaviour and the crash path).
- **Senior interview questions:**
  1. A crash lands between reserve and settle. What does it cost, and is that acceptable? <details><summary>Hint (tutor only)</summary>The reservation stays until the UTC day rolls over. It fails closed, which is the safe direction (ADR-003; DESIGN section 9).</details>
  2. What changes when you go from one replica to four? <details><summary>Hint (tutor only)</summary>Invalidation, duplicate generation, and the pointer delay. The shared cap still bounds spend (DESIGN section 12, item 7).</details>
  3. Which DESIGN open question would you answer first? <details><summary>Hint (tutor only)</summary>Reviewer capacity (item 1), because it sets the operating model and the cost of review.</details>
  4. What did this project teach that Trip Buddy did not? <details><summary>Hint (tutor only)</summary>Per-key single flight, reserve and settle for money, and the append-only log. Ask for a concrete example from the learner's code.</details>
