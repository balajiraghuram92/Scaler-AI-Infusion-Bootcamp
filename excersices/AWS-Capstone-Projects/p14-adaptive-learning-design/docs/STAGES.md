# p14 Adaptive learning app: tutoring stages

Rewritten 27 Nov 2026 (fix pass). Line numbers are from the reference `code/` as it stands after the fix pass. The learner's file will differ, so the tutor matches by function name first and uses the line only as a pointer.

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist".
Learner folder: `excersices/Capstone-Practice/p14-adaptive-learning-design/`. Reference: `excersices/AWS-Capstone-Projects/p14-adaptive-learning-design/code/`. Design: `excersices/AWS-Capstone-Projects/p14-adaptive-learning-design/docs/`.

Test rules for every stage:
- The files in reference `code/tests/` are the spec. Copy a test file unchanged into the learner's `tests/` when a Verify step says so. Never edit a test to make it pass.
- Copy `tests/conftest.py`, `tests/fakes.py`, `tests/helpers.py` and `tests/fixtures/` at Stage 1.2. They import later-phase code only inside fixtures, so each phase's tests collect on their own.
- `app/main.py` gets one `include_router` line per phase (Stage 5.2, 6.1, 7.2, 9.3, 10.2, 11.2). Until then, a test that needs the API is not run.

## Module warm-up (once, before Phase 0)
Ask these one at a time. Wait for the learner's answer before the answer key.

1. Why does `load_settings` raise at startup instead of at the first request?
<details><summary>Answer key (tutor only)</summary>A missing DATABASE_URL or LLM setting is a deploy failure, not a 500 on a learner's first read. Fail fast, and name the missing variables but never their values.</details>

2. Why is the daily spend cap computed with `Decimal` and rounded up, not with float?
<details><summary>Answer key (tutor only)</summary>Float rounding can under-charge (34.5 can become 34.4999...). Decimal gives exact decimal arithmetic. Rounding up means the cap is never exceeded because of rounding.</details>

3. Why does `latest_approved_version` filter `status == 'approved'` in SQL, when the cache already holds only approved versions?
<details><summary>Answer key (tutor only)</summary>A cache bug or a stale pointer must not leak pending text. The SQL filter is the last line of defence, and it is the test that proves it (DESIGN section 9, "Pending text served").</details>

4. Why does the LLM never choose a learner id, a cost, or the question to grade?
<details><summary>Answer key (tutor only)</summary>Anything the model writes is text, and text can be wrong or hostile. Ids come from the request header or the server's own data, costs from plain Python, and the grader's verdict from a deterministic check. The model may only write words.</details>

## Phase 0: Scaffold and config (extra)
Delivers: `Settings` with fail-fast validation, and `get_llm`. Done when: `pytest tests/test_config.py` passes (9 tests).

### Stage 0.1: Fail-fast settings
1. **Goal:** `load_settings` raises `ValueError` naming each missing or bad variable, and never a value.
2. **Files the learner creates or edits:** `app/config.py`.
3. **Reference:** `code/app/config.py:13-34` (REQUIRED at 13 and POSITIVE_SETTINGS at 16-32, which now name the breaker window, minimum calls and the call timeout), `36-72` (`Settings` and `__post_init__` at 63-72), `106-140` (`load_settings`).
4. **Concepts to look up:** `dataclasses.dataclass(frozen=True)`, `Decimal`, `InvalidOperation`, `dotenv.load_dotenv`, `Mapping`.
5. **Concept questions before coding:**
   a. Why map each field to its environment name (POSITIVE_SETTINGS) instead of using the field name in the error?
   <details><summary>Answer key (tutor only)</summary>The operator edits `.env`, so the error must name the variable they type. The field name is for code readers.</details>
   b. Why is `Settings` frozen, and why does it hold no API key?
   <details><summary>Answer key (tutor only)</summary>A frozen value cannot change after startup. Keeping keys out means `repr(settings)` is safe in a log.</details>
   c. What should happen when `PLAYLIST_MIN_ITEMS` is larger than `PLAYLIST_MAX_ITEMS`?
   <details><summary>Answer key (tutor only)</summary>Fail at startup with a message naming both variables. A playlist that can never be valid is a deploy error.</details>
6. **Pseudocode:**
   1. Define the required names as a tuple.
   2. Define a map from each positive field to its environment name.
   3. In `__post_init__`, loop over the map and raise `ValueError` with the environment name when a value is not positive.
   4. Check that prices are not negative and that the playlist minimum does not exceed the maximum.
   5. `load_settings`: load `.env` when no mapping is passed; collect the missing required names; raise one error listing them; read each optional value with a typed helper that names the variable on a bad parse.
7. **Learner writes:** the `REQUIRED` tuple; `POSITIVE_SETTINGS`; the `Settings` dataclass with its defaults; `__post_init__`; the `_get`, `_int`, `_float` and `_dec` helpers; `load_settings`.
8. **Review checklist (tutor):**
   - Every error message names an environment variable, never a value.
   - `load_settings({})` raises with `DATABASE_URL` in the message.
   - `_int` and `_float` return the default for an empty string and raise `ValueError` for junk.
   - The dataclass is `frozen=True`, and no API key field exists.
   - `playlist_min_items > playlist_max_items` is rejected.
   - `retry_base_seconds` is allowed to be 0 (the tests depend on it).
9. **Common mistakes:**
   - Printing the value in an error message. Spot: a key or a URL with a password appears in the message.
   - Checking required names with `os.environ` instead of the passed mapping. Spot: the tests cannot pass a mapping.
   - Using `float(raw or 0)`. Spot: an empty value silently becomes zero, which for a cap means "block everything".
10. **Verify:** from the learner folder, `pytest tests/test_config.py -q` should pass the settings tests. The `get_llm` tests need Stage 0.2.
11. **Known reference issues:** none for this stage.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why fail fast? Points: a deploy error must not become a request error.
2. Why map to env names? Points: the operator edits the env file, not the code.
3. Why no key in Settings? Points: `repr` is logged; a key must never reach a log.
</details>
13. **Done when:** `test_missing_required_settings_fail_fast`, `test_zero_daily_cap_is_rejected` and `test_non_numeric_price_is_rejected` pass.

### Stage 0.2: The LLM factory
1. **Goal:** `get_llm` returns a chat model for the named prefix, or raises `ValueError` with the names of the missing variables.
2. **Files the learner creates or edits:** `app/core/llminfo.py`.
3. **Reference:** `code/app/core/llminfo.py:24-43` (`get_llm`), `46-48` (`enquire_llm`).
4. **Concepts to look up:** `langchain_anthropic.ChatAnthropic`, `langchain_openai.ChatOpenAI`, `str.removesuffix`, `os.getenv`, `BaseChatModel`.
5. **Concept questions before coding:**
   a. Why does `get_llm` take a `prefix` argument instead of reading only `LLM_*`?
   <details><summary>Answer key (tutor only)</summary>The backup provider (`LLM_BACKUP_*`) uses the same code with another prefix. One factory, two configurations, no copy-paste.</details>
   b. Why does a missing value raise, rather than return a stub model?
   <details><summary>Answer key (tutor only)</summary>A stub answer looks like a real generation and gets reviewed as one. AGENTS.md forbids hard-coded fallbacks for LLM calls.</details>
6. **Pseudocode:**
   1. Read `{prefix}_PROVIDER`, `_BASE_URL`, `_API_KEY`, and the model from the argument or `{prefix}_MODEL`.
   2. If any is empty, raise `ValueError` naming all four variables for that prefix.
   3. Branch on the provider name (lower-cased): build the Anthropic or OpenAI-compatible client.
   4. Otherwise raise `ValueError` naming the unknown provider.
7. **Learner writes:** `_env`, `get_llm(max_tokens, prefix, model)`, `enquire_llm`.
8. **Review checklist (tutor):**
   - The error lists all four variables for the chosen prefix.
   - The Anthropic branch strips a trailing `/v1/messages` from the base URL.
   - The unknown-provider error says `Unknown LLM_PROVIDER` for the default prefix (the test matches that text).
   - `enquire_llm` returns the whole message, so the caller can read `usage_metadata`.
9. **Common mistakes:**
   - Forgetting `.rstrip("/")` on the base URL. Spot: double slashes in the request path.
   - Reading the API key into a module constant at import time. Spot: a test that sets the env later sees the old value.
10. **Verify:** `pytest tests/test_config.py -q`. All nine tests pass, including `test_get_llm_fails_fast_without_config` and `test_unknown_provider_is_rejected`.
11. **Known reference issues:** `llminfo.py` calls `load_dotenv()` at import. It does not override variables that are already set, so a test that sets `""` keeps its value. This is intended.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why one prefix argument? Points: one factory serves the primary and the backup.
2. Why raise instead of stub? Points: a stub reads like a real generation and gets reviewed.
3. What does `enquire_llm` return and why? Points: the whole message, for usage metadata and the retry count.
</details>
13. **Done when:** all of `tests/test_config.py` passes.

**Phase 0 end**
- **Evidence Ledger prompt:** *Ran & Passed* (`test_config.py`, all nine tests), *Read statically* (the error messages name variables and never values), *Untested* (a live LLM call through the real provider).
- **Senior interview questions:**
  1. How would you rotate an API key without a deploy? <details><summary>Hint (tutor only)</summary>`Settings` is read once at startup and is frozen, so a new key needs a new process. A design with live rotation needs a secret store and a reload path, which Phase 0 does not have.</details>
  2. Why would a zero price be a bug, even though the code accepts it? <details><summary>Hint (tutor only)</summary>A zero price makes every estimate cost nothing, so the daily cap never counts that spend and cannot block it.</details>
  3. An app starts, then every call fails with `LLM config missing`. Where do you look first? <details><summary>Hint (tutor only)</summary>The `{prefix}_*` variables for the default prefix in the env file. The error names the variables, so the fix is a value, not a code change.</details>
  4. Which settings should be optional, and how does the code know a group is complete? <details><summary>Hint (tutor only)</summary>Optional settings have defaults. A group such as the backup provider is only read when its own prefix is set, so the group is validated as a whole.</details>

## Phase 1: Data model and catalogue (extra)
Delivers: the SQLAlchemy tables and the seed loader. Done when: `pytest tests/test_models.py` passes (seed loads 3 lessons and 2 learners; a duplicate version key raises).

### Stage 1.1: Constants, exceptions and the core tables
1. **Goal:** the tables exist on SQLite, and the constants and exceptions the rest of the code imports are defined.
2. **Files the learner creates or edits:** `app/db.py`, `app/domain.py`, `app/models.py`.
3. **Reference:** `code/app/domain.py:6-18` (states), `21-23` (`utc_now`), `26-43` (`LessonBrief`, the exceptions); `code/app/models.py:12-57` (learners, concepts, lessons, `LessonVariant`), `60-89` (progress, reviews, spend); `code/app/db.py` (whole file).
4. **Concepts to look up:** `DeclarativeBase`, `Mapped`, `mapped_column`, `UniqueConstraint`, `Index`, `sessionmaker(expire_on_commit=False)`.
5. **Concept questions before coding:**
   a. Why does the variant table have a unique key on `(lesson_id, level, version)`?
   <details><summary>Answer key (tutor only)</summary>Two writers (the batch and the API on a miss) must not both take the same version number. The database refuses the second insert, so no duplicate version can exist.</details>
   b. Why is `progress_events` written but never updated?
   <details><summary>Answer key (tutor only)</summary>An append-only log keeps the history and avoids lost updates. "Completed" is derived by query.</details>
   c. Why `expire_on_commit=False`?
   <details><summary>Answer key (tutor only)</summary>The code reads attributes after the session closes (for example the progress event id). Without it, those reads would fail.</details>
6. **Pseudocode:**
   1. In `domain.py`, define the level and status constants, the batch states, and `MAX_BATCH_ATTEMPTS`.
   2. Define `LessonBrief` as a frozen dataclass and the three domain exceptions as subclasses of the built-in base each one maps to.
   3. In `models.py`, define each table as a class with a `__tablename__`, typed columns and the unique and index constraints.
   4. In `db.py`, build the engine with `check_same_thread=False` for SQLite, and a session factory with `expire_on_commit=False`.
7. **Learner writes:** the constants and exceptions; the `Learner`, `Concept`, `Lesson`, `LessonVariant`, `ProgressEvent`, `ReviewDecision` and `LlmSpendDaily` classes; the engine and session factory.
8. **Review checklist (tutor):**
   - `LessonVariant` has `UniqueConstraint("lesson_id", "level", "version")`.
   - `ProgressEvent` has no update path anywhere in the code.
   - `LlmSpendDaily` uses the date as its primary key (one row per UTC day).
   - `NothingToGenerate` subclasses `ValueError`, and the route maps it to 422.
   - `make_engine` adds `check_same_thread=False` only for SQLite.
9. **Common mistakes:**
   - A unique key on `variant_id` alone. Spot: two versions of one lesson can exist.
   - Timezone-naive datetimes. Spot: the daily cap rolls over at the wrong hour.
   - Forgetting `Base.metadata` registration (the models module must be imported). Spot: `create_all` makes no tables.
10. **Verify:** in the learner folder, `python -c "from app import models; from app.db import Base; print(sorted(Base.metadata.tables))"` lists the 7 core tables (the quiz table comes in Stage 10.2).
11. **Known reference issues:** `lesson_variants.job_id` was added in the fix pass. A database created before that change needs its file deleted, because there are no migrations (README, verify step 6).
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why a unique key on the version triple? Points: no duplicate version under a race.
2. Why append-only progress? Points: history, no lost updates, derived state.
3. Why one spend row per day? Points: the cap resets by date with no cron job.
</details>
13. **Done when:** the table list matches the 7 core tables, and `tests/test_models.py` collects.

### Stage 1.2: Seed loader and test fixtures
1. **Goal:** the fixture catalogue and learners load into a fresh database, and the `sf` fixture gives a session factory with all tables.
2. **Files the learner creates or edits:** `tests/helpers.py` (`seed_catalogue`), `tests/conftest.py` (`sf` fixture and `settings`), `tests/fixtures/catalog.json`, `tests/fixtures/learners.json`.
3. **Reference:** `code/tests/helpers.py:14-20` (constants), `23-29` (`seed_catalogue`); `code/tests/conftest.py:26-38` (`settings`), `56-63` (`sf`); `code/tests/fixtures/catalog.json`, `learners.json` (fictional).
4. **Concepts to look up:** `pytest` fixtures and `tmp_path`, `Path.read_text(encoding=...)`, `session.add_all`, `pytest_asyncio.fixture`.
5. **Concept questions before coding:**
   a. Why are fixture files fictional and in JSON, not hard-coded in Python?
   <details><summary>Answer key (tutor only)</summary>Seed data belongs in fixtures (AGENTS.md). Fictional names prevent real personal data entering a repo, and JSON can be edited without touching code.</details>
   b. Why does each test get its own SQLite file in `tmp_path`?
   <details><summary>Answer key (tutor only)</summary>Tests must not share state. A shared file lets one test's cache or spend leak into another.</details>
6. **Pseudocode:**
   1. Read the catalogue JSON and the learners JSON from the fixtures folder.
   2. In one transaction, add the concept, lesson and learner rows.
   3. The `sf` fixture: make an engine on a file in `tmp_path`, create all tables, yield the session factory, dispose the engine.
7. **Learner writes:** `seed_catalogue`; `settings` and `sf` fixtures in `conftest.py`; the two fixture files (copy them from the reference, then check the fictional labels).
8. **Review checklist (tutor):**
   - The seed uses one `session.begin()` block.
   - The fixture files say "FICTIONAL" in `_note`.
   - `sf` disposes the engine after the test.
   - `conftest.py` imports later-phase modules only inside fixtures (no `app.container` or `app.main` at the top).
9. **Common mistakes:**
   - A module-level engine shared by all tests. Spot: the second test sees the first test's rows.
   - Importing `app.container` at the top of `conftest.py`. Spot: Phase 1 tests fail to collect.
10. **Verify:** `pytest tests/test_models.py -q` passes.
11. **Known reference issues:** none.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why fictional fixtures? Points: no real personal data in the repo.
2. Why a file per test? Points: isolation.
3. Why keep imports lazy in conftest? Points: each phase's tests collect on their own.
</details>
13. **Done when:** `test_seed_and_unique_version_key` passes.

**Phase 1 end**
- **Evidence Ledger prompt:** *Ran & Passed* (the Phase 1 test), *Read statically* (the unique key and the seed), *Untested* (migrations, which do not exist yet).
- **Senior interview questions:**
  1. Why is a unique key a better guard against a race than a `SELECT max + 1` check? <details><summary>Hint (tutor only)</summary>The check is racy; the constraint is enforced by the database for every writer.</details>
  2. Why not use one table for all statuses and events? <details><summary>Hint (tutor only)</summary>Different write patterns: versions are immutable and rare; events are append-only and frequent.</details>
  3. What breaks when you add a column to a live table with `create_all`? <details><summary>Hint (tutor only)</summary>Nothing is added to an existing table. You need a migration. The README verify step explains the workaround.</details>
  4. Why store money as paise, not rupees as a float? <details><summary>Hint (tutor only)</summary>Exact integer sums; the cap compares integers.</details>

## Phase 2: Read-through cache (extra)
Delivers: `ReadThroughCache` with TTL, per-key lock, epoch check and counters. Done when: `pytest tests/test_cache.py` passes (hit and miss, TTL, failed load not cached, stampede gives one load, invalidation during a load is not stored).

### Stage 2.1: TTL, hits, misses and failed loads
1. **Goal:** a cache that returns fresh values, counts hits and misses, and never stores a failed load.
2. **Files the learner creates or edits:** `app/cache.py`.
3. **Reference:** `code/app/cache.py:19-29` (constructor, counters), `31-39` (`_get_fresh`), `41-59` (`get_or_load`, the first half of the lock logic).
4. **Concepts to look up:** `Generic[V]`, `TypeVar`, `time.monotonic`, `asyncio.Lock`, `dict.get`.
5. **Concept questions before coding:**
   a. Why `time.monotonic` and not `datetime.now()`?
   <details><summary>Answer key (tutor only)</summary>Wall-clock time can jump backwards (clock sync). A TTL needs a clock that only moves forward.</details>
   b. Why does a cached `None` need a tuple wrapper?
   <details><summary>Answer key (tutor only)</summary>`None` means "no value" in `dict.get`. Wrapping it lets "cached None" count as a hit. The pointer cache depends on this for "no approved version".</details>
6. **Pseudocode:**
   1. Store `(expires_at, value)` per key; the TTL comes from the constructor.
   2. `_get_fresh`: if missing or expired, drop it and return None; otherwise return a one-element tuple.
   3. `get_or_load`: on a fresh hit, count a hit and return; otherwise take the key's lock, re-check, count a miss, call the loader, and store only on success.
7. **Learner writes:** the constructor, `_get_fresh`, and the first hit and miss path in `get_or_load`.
8. **Review checklist (tutor):**
   - The expiry check uses `>=`, so the value expires exactly at the TTL (the test checks 10.0).
   - A raising loader stores nothing.
   - Hits and misses are counted, and `hit_ratio` handles zero lookups.
   - The TTL must be positive, or the constructor raises.
9. **Common mistakes:**
   - Storing before the loader returns. Spot: a failed load is cached for the full TTL.
   - Comparing with `>` instead of `>=`. Spot: the boundary test fails by one tick.
10. **Verify:** `pytest tests/test_cache.py -k "hit or ttl or failed" -q`.
11. **Known reference issues:** the lock map grows with the number of keys and is never pruned. That is bounded by the catalogue size, and DESIGN section 13 question 1 names it.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why monotonic? Points: TTL must not run backwards.
2. Why wrap None? Points: cached "no value" must count as a hit.
3. Why not cache failures? Points: a transient error must not last for the TTL.
</details>
13. **Done when:** the hit, TTL and failed-load tests pass.

### Stage 2.2: Per-key lock, single flight and epoch
1. **Goal:** concurrent misses on one key cause one load, and an invalidation during a load is not stored.
2. **Files the learner creates or edits:** `app/cache.py` (the lock, `invalidate`, and `hit_ratio`).
3. **Reference:** `code/app/cache.py:46-59` (lock and epoch inside `get_or_load`), `61-63` (`invalidate`), `65-67` (`hit_ratio`).
4. **Concepts to look up:** `asyncio.Lock`, `async with`, the epoch counter pattern, `asyncio.gather`.
5. **Concept questions before coding:**
   a. Why re-check the cache after taking the lock?
   <details><summary>Answer key (tutor only)</summary>Another waiter may have loaded the value while this one waited. Re-checking turns 20 waiters into 1 load plus 19 hits.</details>
   b. Why is a per-key lock better than one global lock?
   <details><summary>Answer key (tutor only)</summary>A global lock serialises unrelated keys. The per-key lock keeps the catalogue parallel.</details>
   c. What does the epoch protect against?
   <details><summary>Answer key (tutor only)</summary>A load that started before a review decision must not store its stale value after the decision. The epoch changes on invalidation, so the store is skipped.</details>
6. **Pseudocode:**
   1. Get or create the key's lock.
   2. Inside the lock, re-check the cache; on a fresh value, count a hit and return.
   3. Count a miss; remember the epoch; await the loader.
   4. Store only if the epoch is unchanged.
   5. `invalidate`: bump the epoch and drop the stored value.
7. **Learner writes:** the lock creation, the re-check, the epoch check, `invalidate`, and `hit_ratio`.
8. **Review checklist (tutor):**
   - The re-check happens inside `async with lock`.
   - `invalidate` bumps the epoch before removing the value.
   - The epoch is read before the loader runs, not after.
   - `hit_ratio` returns 0.0 with no lookups.
9. **Common mistakes:**
   - Reading the epoch after the loader. Spot: the invalidation test stores the stale value.
   - No re-check after the lock. Spot: the stampede test calls the loader 20 times.
10. **Verify:** `pytest tests/test_cache.py -q` (all five tests).
11. **Known reference issues:** the lock and epoch live in one process. Two replicas do not share them (DESIGN section 12, item 7).
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why re-check after the lock? Points: single flight; a waiter must not load again.
2. Why an epoch and not a flag? Points: a flag can be reset by a second invalidation during the load.
3. What is the cross-replica limit? Points: each process has its own lock and epoch.
</details>
13. **Done when:** `test_stampede_single_load` and `test_invalidation_during_a_load_is_not_stored` pass.

**Phase 2 end**
- **Evidence Ledger prompt:** *Ran & Passed* (`test_cache.py`), *Read statically* (the epoch logic), *Untested* (cross-replica behaviour).
- **Senior interview questions:**
  1. Why a lock per key, not a queue? <details><summary>Hint (tutor only)</summary>Parallel unrelated keys; the lock map is bounded by the keys.</details>
  2. What happens to a waiter when the loader raises? <details><summary>Hint (tutor only)</summary>Each waiter tries again; the failure is not cached. A retry storm needs the outcome cache in LessonService.</details>
  3. Why is `hit_ratio` the metric and not the hit count? <details><summary>Hint (tutor only)</summary>The ratio compares across traffic levels; the count does not.</details>
  4. Name one bug a process-local single flight cannot prevent. <details><summary>Hint (tutor only)</summary>Two replicas generating for the same key at the same moment.</details>

## Phase 3: Generation with cost cap (core)
Delivers: `VariantGenerator.generate` with the gateway-ready `llm`, `DailyCostCap` reserve and settle, and the batch job. Done when: `test_generator.py` and `test_cost_cap.py` pass (except the API test, which is in Phase 5). Bad JSON writes no row but is charged; a failed call settles at worst case.

### Stage 3.1: Cost maths by hand, then the pure functions
1. **Goal:** `cost_paise` rounds up with `Decimal`, and `estimate_tokens` gives a fallback token count.
2. **Files the learner creates or edits:** `app/cost_cap.py` (`Pricing`, `estimate_tokens`, `cost_paise`).
3. **Reference:** `code/app/cost_cap.py:17-19` (`DailyCapExceeded`), `21-35` (`Pricing`, `Reservation`, `estimate_tokens`), `38-43` (`cost_paise`).
4. **Concepts to look up:** `Decimal`, `ROUND_CEILING`, `to_integral_value`, `dataclass(frozen=True)`.
5. **Concept questions before coding:**
   a. By hand: 900 input and 600 output tokens at 9 and 44 paise per 1,000. What is the cost in paise, before and after rounding?
   <details><summary>Answer key (tutor only)</summary>(900 x 9 + 600 x 44) / 1000 = 34.5 paise. Rounded up it is 35 paise. The test asserts 35.</details>
   b. Why round up and not to nearest?
   <details><summary>Answer key (tutor only)</summary>The cap must never be exceeded by rounding. Up is the safe direction for spend.</details>
   c. Why is the estimate `len(text) // 4`?
   <details><summary>Answer key (tutor only)</summary>About four characters per token. It is a fallback for providers that report no usage, and it must never return zero.</details>
6. **Pseudocode:**
   1. `estimate_tokens`: characters divided by 4, at least 1.
   2. `cost_paise`: multiply each token count by its price per 1,000, add, divide by 1,000 as `Decimal`, round up to an integer.
7. **Learner writes:** `Pricing`, `estimate_tokens`, `cost_paise`.
8. **Review checklist (tutor):**
   - Arithmetic uses `Decimal` throughout (no float).
   - `ROUND_CEILING` is used.
   - `estimate_tokens` returns at least 1 for an empty string.
   - The module has no LLM or network call.
9. **Common mistakes:**
   - `int(total)` (truncates). Spot: `cost_paise(900, 600)` gives 34 and the test fails.
   - Float arithmetic. Spot: 34.499999 rounds the wrong way.
10. **Verify:** `pytest tests/test_cost_cap.py -k cost_paise -q`.
11. **Known reference issues:** none.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why 35 and not 34? Points: 34.5 rounds up.
2. Why Decimal? Points: exact decimal arithmetic.
3. Why a fallback estimate? Points: providers without usage must still be charged.
</details>
13. **Done when:** `test_cost_paise_rounds_up` passes.

### Stage 3.2: Reserve and settle, the daily cap
1. **Goal:** `reserve` blocks a call that would pass the cap; `settle` releases the reservation and records the actual cost.
2. **Files the learner creates or edits:** `app/cost_cap.py` (`DailyCostCap`).
3. **Reference:** `code/app/cost_cap.py:46-52` (`_row_for_day`), `55-88` (`DailyCostCap`, with `reserve`, `settle`, `totals`).
4. **Concepts to look up:** `session.get(..., with_for_update=True)`, `threading.Lock`, `session.begin()`, `max(0, ...)`.
5. **Concept questions before coding:**
   a. Why reserve before the call, not after?
   <details><summary>Answer key (tutor only)</summary>Concurrent calls would all pass a check made after the call. Reserving first makes each call see the others' reservations.</details>
   b. What does `settle` do when the call raised?
   <details><summary>Answer key (tutor only)</summary>It charges the full reservation (the worst case), because the provider may have billed a call we did not see return.</details>
   c. Why a threading lock as well as the row lock?
   <details><summary>Answer key (tutor only)</summary>SQLite ignores row locks, so the tests need the threading lock. On PostgreSQL the row lock is the cross-process guard, and that is untested (DESIGN open item 7 area).</details>
6. **Pseudocode:**
   1. `reserve(estimate)`: take the lock; open a transaction; get or create today's row with a row lock; if spent plus reserved plus estimate exceeds the cap, raise `DailyCapExceeded`; otherwise add the estimate to reserved and return a `Reservation`.
   2. `settle(reservation, actual)`: take the lock; reduce reserved by the reservation (not below zero); add the actual to spent.
   3. `totals()`: return (spent, reserved) for today, or (0, 0).
7. **Learner writes:** `_row_for_day`, `DailyCostCap.__init__`, `reserve`, `settle`, `totals`.
8. **Review checklist (tutor):**
   - The cap check and the add happen in one transaction.
   - `settle` uses `max(0, ...)` on reserved.
   - The day comes from `self._today()`, so tests can fix it.
   - Concurrent reserves are serialised by the threading lock.
9. **Common mistakes:**
   - Checking the cap after adding. Spot: the cap is passed by one call.
   - Settling without releasing the reservation. Spot: reserved grows until the cap blocks everything.
10. **Verify:** `pytest tests/test_cost_cap.py -k "reserve or settle or cap" -q`. Then `test_concurrent_reserves_do_not_overshoot`.
11. **Known reference issues:** the threading lock covers one process. The PostgreSQL row lock is the multi-process guard and is untested (README known limits).
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why reserve first? Points: concurrent calls must see each other.
2. What is charged on failure? Points: the worst case, since the provider may have billed.
3. What is the multi-process guard? Points: the PostgreSQL row lock, untested here.
</details>
13. **Done when:** `test_reserve_blocks_past_the_cap`, `test_settle_releases_the_reservation`, `test_cap_resets_on_a_new_day` and `test_concurrent_reserves_do_not_overshoot` pass.

### Stage 3.3: Generator, batch job and the on-miss path
1. **Goal:** `generate` writes one pending variant or raises, and charges every path; the batch fills each lesson once.
2. **Files the learner creates or edits:** `app/generator.py`, `app/batch.py`.
3. **Reference:** `code/app/generator.py:27-35` (`build_prompt`), `46-48` (`parse_generated_lesson`), `65-122` (`VariantGenerator`, the reserve, the call, the failed-attempt charge, the settle); `code/app/batch.py:32-52` (`run_batch`), `55-67` (`main`, which builds the container lazily).
4. **Concepts to look up:** `asyncio.to_thread`, `pydantic.BaseModel.model_validate_json`, `try/finally`, `AIMessage.usage_metadata`, `response_metadata`.
5. **Concept questions before coding:**
   a. Why does bad JSON raise after the call but before the insert?
   <details><summary>Answer key (tutor only)</summary>Nothing unreviewed or malformed is stored. The spend is still real, so the `finally` still settles it.</details>
   b. Why does `run_batch` take `sf` and `generator`, not the whole container?
   <details><summary>Answer key (tutor only)</summary>So this phase's module does not import the container, which imports later phases. That keeps the Phase 3 test collecting.</details>
   c. What is `failed_attempts` for?
   <details><summary>Answer key (tutor only)</summary>The gateway retries. Each failed attempt may have been billed, so the generator adds one single-call estimate per failed attempt to the charge.</details>
6. **Pseudocode:**
   1. `generate(lesson, level, job_id=None)`: load the brief (404 if missing); build the prompt; reserve `single estimate x attempts`.
   2. Call the model; read the text and usage; charge the actual cost plus failed attempts; parse the JSON (a bad reply raises here).
   3. Insert the pending variant in a thread; in `finally`, settle the reservation.
   4. `run_batch`: for each catalogue lesson with no approved and no open variant, generate; stop on the cap; count failures and continue.
7. **Learner writes:** `build_prompt`, `parse_generated_lesson`, `VariantGenerator.__init__` and `generate`, `run_batch`, `main`.
8. **Review checklist (tutor):**
   - The reservation is made before the call, and the settle is in `finally`.
   - A bad reply writes nothing and is still charged.
   - `run_batch` stops on `DailyCapExceeded` and continues on other exceptions.
   - `main` imports the container inside the function.
9. **Common mistakes:**
   - Settling only on success. Spot: a timeout leaves the reservation stuck until midnight.
   - Inserting before parsing. Spot: a malformed variant is stored and reviewed.
10. **Verify:** `pytest tests/test_generator.py tests/test_cost_cap.py -q` (skip the one API test marked for Phase 5 if your `test_cost_cap.py` still has it).
11. **Known reference issues:** `generator.py` takes `llm: Any` because it is given the gateway in Phase 8. The reference tests pass a plain fake model, which has the same `ainvoke` shape.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why is the settle in finally? Points: every path must release the reservation.
2. Why parse after the call, before the insert? Points: nothing malformed is stored.
3. Why does the batch continue on a generic error? Points: one bad lesson must not stop the others.
</details>
13. **Done when:** `test_bad_json_writes_nothing_and_is_charged`, `test_batch_generates_each_lesson_once` and `test_generation_is_blocked_before_any_llm_call` pass.

**Phase 3 end**
- **Evidence Ledger prompt:** *Ran & Passed* (the Phase 3 tests), *Read statically* (the settle path), *Untested* (the PostgreSQL cap under concurrency).
- **Senior interview questions:**
  1. How does the cap stay correct when a provider times out after billing you? <details><summary>Hint (tutor only)</summary>Reserve the worst case; on exception settle the full reservation. Stuck reservations fail closed until the day rolls over.</details>
  2. Why is the LLM output parsed into a Pydantic model and not used raw? <details><summary>Hint (tutor only)</summary>Schema checks before anything is stored; the failure is a `ValueError` the caller handles.</details>
  3. Why does the batch skip lessons that already have a pending variant? <details><summary>Hint (tutor only)</summary>Idempotent reruns; no second paid call for the same lesson.</details>
  4. What would you change first if a single generation cost 10 times more? <details><summary>Hint (tutor only)</summary>The estimate and the cap; then the batch size and the reviewer load. Expect the daily cap to bind.</details>

## Phase 4: Human review (core)
Delivers: decisions, batch decisions, detail, and edit into a new version, all behind the reviewer allow-list. Done when: `pytest tests/test_review.py` passes.

### Stage 4.1: Decisions, idempotency and batches
1. **Goal:** one decision commits per variant; a repeat is a no-op; a conflict is reported, not raised, in a batch.
2. **Files the learner creates or edits:** `app/reviews.py` (`ReviewResult`, `BatchResult`, `decide_variant`, `decide_many`).
3. **Reference:** `code/app/reviews.py:41-66` (`decide_variant`), `69-86` (`decide_many`).
4. **Concepts to look up:** `session.get(..., with_for_update=True)`, `dataclass` with `field(default_factory=list)`, `ReviewConflict`.
5. **Concept questions before coding:**
   a. Why is a repeat of the same decision not an error?
   <details><summary>Answer key (tutor only)</summary>A double click or a retry must be safe. The second call returns the same state and writes nothing.</details>
   b. Why does a batch commit each variant separately?
   <details><summary>Answer key (tutor only)</summary>One conflict must not undo 99 valid decisions. The batch reports the conflicts; it does not roll back.</details>
6. **Pseudocode:**
   1. `decide_variant`: lock the row; missing raises `LookupError`; same decision returns unchanged; a non-pending variant raises `ReviewConflict`; otherwise set the status and add an audit row.
   2. `decide_many`: for each id, call `decide_variant`; sort the outcome into changed, unchanged, conflicts or missing.
7. **Learner writes:** `ReviewResult`, `BatchResult`, `decide_variant`, `decide_many`.
8. **Review checklist (tutor):**
   - The idempotent branch returns before any write.
   - Every decision writes a `ReviewDecision` row.
   - `decide_many` catches `LookupError` and `ReviewConflict` separately.
   - The batch lists are appended with `if/else`, not a clever conditional expression.
9. **Common mistakes:**
   - Raising on a repeat. Spot: the double-click test gets a 409.
   - One transaction around the whole batch. Spot: one conflict rolls back everything.
10. **Verify:** `pytest tests/test_review.py -k "idempotent or conflicting or batch" -q`.
11. **Known reference issues:** `with_for_update` is ignored by SQLite, so the single-writer guarantee holds only on PostgreSQL.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why idempotent? Points: retries and double clicks.
2. Why per-variant commits? Points: partial success is correct for a batch.
3. Why a row lock? Points: two reviewers deciding one variant at the same moment.
</details>
13. **Done when:** the idempotent, conflict and batch tests pass.

### Stage 4.2: Edit into a new version, and the routes
1. **Goal:** a pending variant can be edited into a new pending version; the old one is rejected with an audit row; and the routes map errors to 403, 404 and 409.
2. **Files the learner creates or edits:** `app/reviews.py` (`edit_variant`), `app/routes_review.py`, `app/deps.py` (`get_reviewer`).
3. **Reference:** `code/app/reviews.py:89-127` (`edit_variant`); `code/app/routes_review.py:31-47` (`/batch`), `50-67` (`GET /{id}`), `70-86` (`POST /{id}`), `89-106` (`PATCH /{id}`); `code/app/deps.py:40-47` (`get_reviewer`).
4. **Concepts to look up:** `APIRouter(prefix=...)`, path parameter types, route order, `Header(...)`, `HTTPException`.
5. **Concept questions before coding:**
   a. Why are approved variants immutable?
   <details><summary>Answer key (tutor only)</summary>The cache holds approved text by version. An in-place edit would serve text no reviewer approved, and a cached copy would go stale.</details>
   b. Why must `/batch` be registered before `/{variant_id}`?
   <details><summary>Answer key (tutor only)</summary>FastAPI matches in order. Otherwise `batch` is read as an integer id and returns 422.</details>
6. **Pseudocode:**
   1. `edit_variant`: lock the old row; missing raises; a non-pending variant raises a conflict; take the next version number; reject the old row and add an audit row; insert the new pending row with the new body.
   2. Routes: each route takes the reviewer dependency; map `LookupError` to 404 and `ReviewConflict` to 409; call `lesson_service.invalidate` after a decision.
7. **Learner writes:** `edit_variant`; the four routes; `get_reviewer`.
8. **Review checklist (tutor):**
   - The old row's status changes, and the new row is pending.
   - The edit does not invalidate the cache (pending text is never served).
   - `get_reviewer` checks the allow-list and returns 403, not 401.
   - Route order is `/pending`, `/batch`, `/{id}` GET, `/{id}` POST, `/{id}` PATCH.
9. **Common mistakes:**
   - Editing the row in place. Spot: `GET /reviews/{id}` shows the new text under the old version.
   - An allow-list check that returns 401. Spot: the client cannot tell "not a reviewer" from "not logged in".
10. **Verify:** `pytest tests/test_review.py -q` (all tests, including the edit test). The routes need `app/main.py` to include the review router; add that line in Stage 5.2 if you are still in Phase 4.
11. **Known reference issues:** the allow-list is a stand-in for admin roles (DESIGN section 8).
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why is an edit a new version? Points: immutability; the audit trail.
2. Why route order matters? Points: path matching is in order.
3. Why 403 for a non-reviewer? Points: the identity is known; the permission is not.
</details>
13. **Done when:** `test_detail_and_edit_create_a_new_pending_version` and `test_non_reviewer_is_forbidden` pass.

**Phase 4 end**
- **Evidence Ledger prompt:** *Ran & Passed* (`test_review.py`), *Read statically* (route order), *Untested* (concurrent decisions on PostgreSQL).
- **Senior interview questions:**
  1. Why is "approved" a terminal state? <details><summary>Hint (tutor only)</summary>Approved text is cached by version; a change would need invalidation everywhere.</details>
  2. How would you let a reviewer undo an approval? <details><summary>Hint (tutor only)</summary>A new decision row and a new version, never an update.</details>
  3. What does the audit table let you answer in an incident? <details><summary>Hint (tutor only)</summary>Who approved what, when, and why. Without it you cannot explain a bad lesson.</details>
  4. Why not auto-approve with a second LLM judge? <details><summary>Hint (tutor only)</summary>No offline evidence the judge is accurate (ADR-002, option 4).</details>

## Phase 5: Serve approved content (core)
Delivers: `GET /lessons/{id}` with the pointer and content caches, the 200, 202 and 503 mapping, and the health route. Done when: `pytest tests/test_lessons_api.py tests/test_app.py` passes, including `test_unapproved_variant_is_never_served`.

### Stage 5.1: Approved-only queries and the pointer
1. **Goal:** the latest approved version is read through SQL filters and a pointer cache; an unknown lesson is 404 and is never cached.
2. **Files the learner creates or edits:** `app/repository.py` (`latest_approved_version`, `get_lesson_brief`), `app/lesson_service.py` (`ServeResult`, `_pointer_or_404`, `LessonService.__init__`, `approved_version`).
3. **Reference:** `code/app/repository.py:27-35` (`latest_approved_version`); `code/app/lesson_service.py:29-37` (`ServeResult`, `_pointer_or_404`), `40-56` (`LessonService.__init__`, `approved_version`).
4. **Concepts to look up:** `select(func.max(...)).where(...)`, `session.scalar`, `dataclass(frozen=True)`, `ReadThroughCache[int | None]`, `asyncio.to_thread`.
5. **Concept questions before coding:**
   a. Why put `status == 'approved'` in the SQL?
   <details><summary>Answer key (tutor only)</summary>The only path to a version number goes through approved rows. A cache bug cannot leak pending text.</details>
   b. Why raise `LessonNotFound` instead of caching None?
   <details><summary>Answer key (tutor only)</summary>A cached "no version" would hide a newly added lesson for 300 s.</details>
   c. Why cache None at all?
   <details><summary>Answer key (tutor only)</summary>A lesson still in review would otherwise hit PostgreSQL on every read.</details>
6. **Pseudocode:**
   1. `latest_approved_version`: select the max version where lesson, level and status are approved; return the scalar.
   2. `_pointer_or_404`: if the brief is missing, raise; otherwise return the latest approved version.
   3. `LessonService.__init__`: build the pointer, content and outcome caches with the TTLs from settings.
   4. `approved_version`: read the pointer cache with a loader that runs `_pointer_or_404` in a thread.
7. **Learner writes:** the two repository functions, `ServeResult`, `_pointer_or_404`, `LessonService.__init__`, `approved_version`.
8. **Review checklist (tutor):**
   - The status filter is in SQL, not in Python.
   - `_pointer_or_404` raises before the cache stores anything.
   - TTLs come from `Settings`.
   - The sync query runs in `asyncio.to_thread`.
9. **Common mistakes:**
   - `status != 'rejected'` in the filter. Spot: a pending variant is served.
   - Caching the 404. Spot: a new lesson returns 404 for 300 s.
10. **Verify:** by hand, in a temp DB from Phase 1: insert one `pending_review` variant for L-001 at beginner and call `latest_approved_version`, expecting None. Change that row to approved in SQL and expect 1.
11. **Known reference issues:** none (the docstring was corrected in the fix pass).
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why the SQL filter? Points: a guard that does not depend on the cache.
2. Why not cache 404s? Points: a new lesson must appear within the TTL.
3. Why cache None? Points: a lesson in review must not hit the database on every read.
</details>
13. **Done when:** the by-hand check returns None, then 1.

### Stage 5.2: Content cache, the HTTP mapping and the health route
1. **Goal:** `GET /lessons/{id}` returns 200 with the approved body, and 202 or 503 with no body text for the other states; `GET /health` returns 200.
2. **Files the learner creates or edits:** `app/lesson_service.py` (`get_lesson`, `_ensure_in_review`, `invalidate`), `app/routes_lessons.py` (`get_lesson`), `app/main.py` (`create_app`, the lesson router include, `/health`).
3. **Reference:** `code/app/lesson_service.py:58-66` (`get_lesson`), `68-83` (`_ensure_in_review`, the single-flight outcome), `94-97` (`invalidate`); `code/app/routes_lessons.py:14-30` (`get_lesson`); `code/app/main.py:25-64` (`create_app`, which the reference also uses for the middleware; for this stage only the router include and `/health` matter).
4. **Concepts to look up:** `JSONResponse(status_code=...)`, `response_model`, `httpx.ASGITransport`, `pytest-asyncio` auto mode.
5. **Concept questions before coding:**
   a. Why does a pending state return no body text?
   <details><summary>Answer key (tutor only)</summary>The text is not approved, so it must not reach the client, even in a 202 body.</details>
   b. Why does a generation failure return 503, not 500?
   <details><summary>Answer key (tutor only)</summary>503 says "try later" and does not expose the failure. The learner app shows a retry message, not a stack trace.</details>
   c. Why does `invalidate` also clear the outcome cache?
   <details><summary>Answer key (tutor only)</summary>A cached "pending_review" outcome must not hide a newly approved version for 30 s.</details>
6. **Pseudocode:**
   1. `get_lesson`: get the approved version; if none, return the outcome from `_ensure_in_review`; otherwise load the content through the content cache.
   2. `_ensure_in_review`: inside the outcome cache, if an open variant exists return pending; otherwise generate once; map the cap to `unavailable`; map any other exception to `unavailable` and log it.
   3. The route: map `LessonNotFound` to 404; 200 for ready; 202 for pending; 503 otherwise, with only the state and ids in the body.
   4. `create_app`: include the lesson router and add `/health`.
7. **Learner writes:** `get_lesson`, `_ensure_in_review`, `invalidate`, the route function, and the router include and `/health` in `main.py`.
8. **Review checklist (tutor):**
   - The body of a 202 or 503 has no `body_md`.
   - The generation loader catches `DailyCapExceeded` and `Exception` separately.
   - The outcome is cached for `outcome_ttl_seconds`.
   - `invalidate` clears both the pointer and the outcome.
9. **Common mistakes:**
   - Returning the generation error text. Spot: an internal message reaches the learner.
   - No outcome cache. Spot: the stampede test sees 20 LLM calls.
10. **Verify:** `pytest tests/test_lessons_api.py tests/test_app.py -q`. The stampede test must show `fake_llm.calls == 1`.
11. **Known reference issues:** `test_unapproved_variant_is_never_served` depends on the review API from Phase 4 and the generator from Phase 3. Both are complete at this point.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why no body on 202? Points: unapproved text never leaves the server.
2. Why 503 and not 500? Points: a retry is the right client action; no internals exposed.
3. Why clear the outcome on invalidate? Points: otherwise a fresh approval is hidden for 30 s.
</details>
13. **Done when:** `test_unapproved_variant_is_never_served`, `test_generation_stampede` and `test_health_is_200` pass.

**Phase 5 end**
- **Evidence Ledger prompt:** *Ran & Passed* (`test_lessons_api.py`, `test_app.py`), *Read statically* (the 202 and 503 bodies), *Untested* (a live provider).
- **Senior interview questions:**
  1. Why are there two caches with different TTLs? <details><summary>Hint (tutor only)</summary>Pointers change on approval (300 s). Content is immutable per version (3600 s).</details>
  2. Which of 202, 404 and 503 can a client retry, and when? <details><summary>Hint (tutor only)</summary>202: poll later. 503: retry later. 404: do not retry.</details>
  3. After an approval, what can another replica serve, and for how long? <details><summary>Hint (tutor only)</summary>The old version for up to 300 s (DESIGN section 12, item 7).</details>
  4. What happens to a learner when the cap is reached at noon? <details><summary>Hint (tutor only)</summary>Approved reads still work; misses get 503 until midnight UTC.</details>

## Phase 6: Learner progress and next lesson (core)
Delivers: the identity dependency, the append-only progress write, and the next-lesson scan. Done when: `pytest tests/test_progress_api.py` passes.

### Stage 6.1: Identity and the append-only progress write
1. **Goal:** the learner comes from `X-User-Id`; a body cannot name a learner; each event is one insert.
2. **Files the learner creates or edits:** `app/deps.py` (`CurrentLearner`, `get_current_learner`), `app/progress.py` (`learner_level`, `record_progress`), `app/routes_learning.py` (`post_progress`), `app/schemas.py` (`ProgressIn`, `ProgressOut`).
3. **Reference:** `code/app/deps.py:25-37` (`get_current_learner`, with the local import of `learner_level`); `code/app/progress.py:13-32`; `code/app/routes_learning.py:21-33` (the route, including the completed-event refill hook from Stage 9.3); `code/app/schemas.py:10-22` (`ProgressIn`, `ProgressOut`).
4. **Concepts to look up:** `Header(...)`, `ConfigDict(extra="forbid")`, `BackgroundTasks`, `asyncio.to_thread`, `uuid.uuid4`.
5. **Concept questions before coding:**
   a. Why does `extra="forbid"` turn a body `learner_id` into a 422?
   <details><summary>Answer key (tutor only)</summary>Pydantic rejects unknown fields, so a forged id in the body cannot be silently ignored or trusted.</details>
   b. Why does `get_current_learner` check the learner exists?
   <details><summary>Answer key (tutor only)</summary>A header that names no learner must not write progress. It gets 401.</details>
   c. Why is `record_progress` insert-only?
   <details><summary>Answer key (tutor only)</summary>Append-only progress keeps history and avoids lost updates (ADR-003).</details>
6. **Pseudocode:**
   1. `get_current_learner`: strip and check the header length; look up the learner's level in a thread; 401 if missing.
   2. `record_progress`: in one transaction, check the lesson exists (raise otherwise); add one event with a new UUID and the learner from the header.
   3. The route: call `record_progress`; map `LessonNotFound` to 404.
7. **Learner writes:** `CurrentLearner`, `get_current_learner`, `learner_level`, `record_progress`, `ProgressIn`, `ProgressOut`, the route (without the refill hook yet).
8. **Review checklist (tutor):**
   - `learner_id` comes only from the header.
   - `ProgressIn` forbids extra fields.
   - `record_progress` has no update or delete.
   - The header is length-checked (64 characters).
9. **Common mistakes:**
   - Reading `learner_id` from the body. Spot: the isolation test fails.
   - Updating an existing event. Spot: the history is lost.
10. **Verify:** `pytest tests/test_progress_api.py -k "header or body or unknown" -q`.
11. **Known reference issues:** the local import in `get_current_learner` exists because `progress.py` is a Phase 6 module. A Phase 4 route imports `deps.py`, so the local import keeps Phase 4 collecting.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why extra forbid? Points: a forged field is rejected, not ignored.
2. Why 401 for an unknown learner? Points: the caller is not authenticated as anyone in our records.
3. Why insert-only? Points: history and no lost updates.
</details>
13. **Done when:** the isolation, header-required and body-rejected tests pass.

### Stage 6.2: Next-lesson scan
1. **Goal:** `GET /me/next-lesson` returns the first uncompleted lesson with approved content at the learner's level.
2. **Files the learner creates or edits:** `app/repository.py` (`next_candidates`), `app/lesson_service.py` (`next_lesson`, `NEXT_SCAN_LIMIT`), `app/routes_lessons.py` (`next_lesson`).
3. **Reference:** `code/app/repository.py:130-143` (`next_candidates`); `code/app/lesson_service.py:25` (`NEXT_SCAN_LIMIT`), `LessonService.next_lesson` inside `40-99`; `code/app/routes_lessons.py:34-41`.
4. **Concepts to look up:** `select(...).where(col.not_in(subquery))`, `order_by`, `limit`.
5. **Concept questions before coding:**
   a. Why scan at most 20 candidates?
   <details><summary>Answer key (tutor only)</summary>The scan runs on the request path; an unbounded scan is a latency risk. Learners far behind need a precomputed queue (DESIGN open item 3).</details>
   b. Why does the scan check approval after the SQL query, not in it?
   <details><summary>Answer key (tutor only)</summary>The pointer cache already answers approval cheaply. The SQL returns lessons; the cache decides which one is approved at this level.</details>
6. **Pseudocode:**
   1. `next_candidates`: build the subquery of completed lesson ids for the learner; select lessons not in it, by position, limited.
   2. `next_lesson`: for each candidate, check the pointer for this level; return the first approved one; else None.
   3. The route: 404 when None.
7. **Learner writes:** `next_candidates`, `next_lesson`, the route.
8. **Review checklist (tutor):**
   - The subquery filters on `learner_id` and `event_type == "completed"`.
   - The scan is bounded by `NEXT_SCAN_LIMIT`.
   - The route depends on `get_current_learner`, not a body field.
9. **Common mistakes:**
   - Counting `started` as completed. Spot: the next lesson skips one the learner has not finished.
   - Unbounded candidate list. Spot: latency grows with the catalogue.
10. **Verify:** `pytest tests/test_progress_api.py -q` (the whole file, including the isolation test that completes L-001 for Asha and leaves Ravi unchanged).
11. **Known reference issues:** the scan does not look past 20 lessons. A learner whose next approved lesson is 21st gets 404 (DESIGN open item 3).
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why a NOT IN subquery? Points: the filter stays in SQL and in one round trip.
2. Why cap the scan? Points: latency on the request path.
3. What would break with `started` counted? Points: learners skip lessons.
</details>
13. **Done when:** `test_progress_is_isolated_between_learners` passes.

**Phase 6 end**
- **Evidence Ledger prompt:** *Ran & Passed* (`test_progress_api.py`), *Read statically* (the event filter), *Untested* (the scan beyond 20 lessons).
- **Senior interview questions:**
  1. Why is identity a header and not a field the client can edit? <details><summary>Hint (tutor only)</summary>Identity must come from something the server verified. Production replaces the header with a validated token.</details>
  2. Why is "completed" derived from events and not stored as a flag? <details><summary>Hint (tutor only)</summary>No lost updates; the history explains the state.</details>
  3. What does the scan cost at 350,000 RPS? <details><summary>Hint (tutor only)</summary>A NOT IN per request is too much at that scale; the playlist in Phase 9 removes it from the request path.</details>
  4. How would you serve this to 50 million learners? <details><summary>Hint (tutor only)</summary>Sharded progress store, precomputed queues per learner (DESIGN section 11).</details>

## Phase 7: Async generation jobs (extra, site scope)
Delivers: the sync route for 5 or fewer, and async jobs that return 202, with batches on a queue. Done when: `pytest tests/test_jobs.py` passes.

### Stage 7.1: Job rows, batch claims and the queue
1. **Goal:** a job is written as one job row and its batch rows; a batch is claimed by a conditional update, so a duplicate message does nothing.
2. **Files the learner creates or edits:** `app/models_jobs.py`, `app/job_queue.py`, `app/repository_admin.py` (`lessons_needing_variant`, `already_covered`, `create_job_rows`), `app/leases.py` (`claim_batch`, `finish_batch`).
3. **Reference:** `code/app/models_jobs.py:16-37` (`GenerationJob`, `GenerationBatch`); `code/app/job_queue.py:11-26` (`JobQueue`); `code/app/repository_admin.py:28-43` (`lessons_needing_variant`), `45-58` (`already_covered`), `60-81` (`create_job_rows`); `code/app/leases.py:30-53` (`claim_batch`, now with the lease argument), `55-62` (`finish_batch`).
4. **Concepts to look up:** `update(...).where(...).values(status=..., attempts=Model.attempts + 1)`, `result.rowcount`, `threading.Lock`, `collections.deque`, `str.split(",")`.
5. **Concept questions before coding:**
   a. Why is a claim a conditional UPDATE and not a read followed by a write?
   <details><summary>Answer key (tutor only)</summary>Two workers read "queued" and both write "running". A conditional update lets exactly one see rowcount 1.</details>
   b. Why does a queue message carry only the batch id?
   <details><summary>Answer key (tutor only)</summary>The batch row is the truth. A duplicate or stale message is harmless because the claim refuses a batch that is not queued.</details>
   c. Why no status column on the job?
   <details><summary>Answer key (tutor only)</summary>Two copies of a status drift apart. The job status is derived from the batch rows (Stage 7.2).</details>
6. **Pseudocode:**
   1. `lessons_needing_variant`: select lessons not in the set of lessons with an approved or pending variant at this level, by position, limited.
   2. `create_job_rows`: split the lesson ids into chunks of the batch size; in one transaction add the job and its batches; return the batch ids.
   3. `claim_batch`: in one transaction, run the conditional update from queued to running and add one attempt; if rowcount is not 1 return None; otherwise load the batch and job and return a claim.
   4. `finish_batch`: update the status and the last error (truncated).
7. **Learner writes:** the two models; `JobQueue` with put, get and depth; the five repository functions.
8. **Review checklist (tutor):**
   - `claim_batch` checks rowcount, not a prior read.
   - `create_job_rows` writes the job and batches in one transaction.
   - `JobQueue` locks around every access.
   - `lessons_needing_variant` excludes both approved and pending.
9. **Common mistakes:**
   - Reading the status then updating it. Spot: two workers both process one batch.
   - Storing the job status in a column. Spot: the status and the batches disagree after a crash.
10. **Verify:** by hand, create a job for 3 lessons with batch size 10 in a temp DB and check there is one batch row with 3 lesson ids; call `claim_batch` twice and expect a claim then None.
11. **Known reference issues:** claims moved from `repository_admin.py` to `leases.py` on 28 Nov, so that file is 132 lines. The lease argument added to `claim_batch` is covered in Stage 7.3.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why a conditional update? Points: exactly one claimer.
2. Why a thin queue message? Points: the row is the truth; duplicates are harmless.
3. Why no status column? Points: a single source of truth.
</details>
13. **Done when:** the by-hand claim check passes.

### Stage 7.2: The worker, derived status and the routes
1. **Goal:** the worker generates each lesson in a claimed batch, requeues on error up to 3 attempts, marks the batch dead after that, and the job status is a query.
2. **Files the learner creates or edits:** `app/jobs.py` (`job_status`, `JobService`, `worker_loop`), `app/routes_jobs.py`, `app/main.py` (the jobs router include).
3. **Reference:** `code/app/job_status.py:8-14` (`JobView`), `17-27` (`job_status`; moved out of `jobs.py` on 28 Nov); `code/app/jobs.py:37-54` (`JobService.__init__`, now with `clock` and `lease_seconds`), `56-67` (`create`), `69-103` (`run_claimed`, with the cancellation clause at 95-100), `105-115` (`drain`), `117-131` (`status`), `133-137` (`worker_loop`); `code/app/routes_jobs.py:23-33` (`_job_out`), `36-57` (`generate_now`, the sync route), `60-71` (`start_job`), `74-95` (job status and variants).
4. **Concepts to look up:** `asyncio.create_task`, `asyncio.sleep(0)`, `HTTPException`, `status_code=202`, `DailyCapExceeded`.
5. **Concept questions before coding:**
   a. What does a batch become when the daily cap stops it?
   <details><summary>Answer key (tutor only)</summary>Dead, with a reason. Retrying would only hit the cap again, so the cap is not a retryable error.</details>
   b. Why does the job status come from the batches?
   <details><summary>Answer key (tutor only)</summary>No shared counter to race on; two workers finishing at once each write their own batch row.</details>
   c. Why does a retried batch skip lessons that already have a variant?
   <details><summary>Answer key (tutor only)</summary>A crash after some lessons were generated must not write a second paid variant for them.</details>
6. **Pseudocode:**
   1. `job_status(counts)`: if every batch is done or dead, COMPLETED (no dead), FAILED (no done), or PARTIAL; if any batch is running, done or dead, PROCESSING; else PENDING.
   2. `run_claimed(batch_id)`: claim (skip if None); for each lesson without coverage, generate with the job id; on cap, mark dead; on other errors requeue below 3 attempts or mark dead; on success mark done.
   3. `drain`: pop batch ids until empty or the limit.
   4. `worker_loop`: drain forever, sleeping only when the queue was empty.
   5. Routes: the sync route checks the count against the setting, then generates each lesson; the job route returns 202 with the status URL; the status route returns 404 for unknown jobs.
7. **Learner writes:** `job_status`, `JobService` (all four methods), `worker_loop`, the four routes, and the router include in `main.py`.
8. **Review checklist (tutor):**
   - `run_claimed` returns after the claim check for a duplicate.
   - The retry branch puts the batch id back on the queue.
   - `drain` has a limit.
   - `job_status` handles the empty counts case.
   - The job route returns 202, not 200.
9. **Common mistakes:**
   - Retrying a cap error. Spot: the batch loops until the attempts run out, wasting queue time.
   - Forgetting to requeue. Spot: a transient error leaves the batch queued forever with no message.
10. **Verify:** `pytest tests/test_jobs.py -q`. The poison-batch test expects `batches_requeued == 2` and `batches_dead == 1`.
11. **Known reference issues:** a worker that crashes during `running` used to leave the job PROCESSING; Stage 7.3 closes that with leases. The in-process queue is still lost on restart, but batch rows survive, so the sweeper requeues them after a restart (ADR-004).
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why is the cap dead, not requeued? Points: a retry hits the same cap.
2. Why derive the status? Points: no drift, no race.
3. What is the stuck-batch risk? Points: a crashed worker leaves `running` forever.
</details>
13. **Done when:** `test_async_job_returns_202_then_completes_after_the_worker_drains` and `test_poison_batch_is_retried_then_marked_dead_and_the_job_is_partial` pass.

### Stage 7.3: Worker leases and the sweeper (added 28 Nov)
1. **Goal:** a batch claimed by a worker that then dies goes back to the queue when its lease ends, and after 3 attempts it is dead, so the job reaches a final state.
2. **Files the learner creates or edits:** `app/leases.py` (`claim_batch` with the lease, `reclaim_expired`, `reap_expired`), `app/models_jobs.py` (`lease_expires_at`), `app/domain.py` (`BATCH_LEASE_SECONDS`), `app/jobs.py` (`clock`, `lease_seconds`, and the sweep at the top of `drain`), `tests/test_leases.py`.
3. **Reference:** `code/app/leases.py:30-53` (`claim_batch`), `64-87` (`reclaim_expired`, the conditional update re-checks `running` and the lease), `89-97` (`reap_expired`); `code/app/models_jobs.py:36-37` (`lease_expires_at`); `code/app/domain.py:19-21` (`BATCH_LEASE_SECONDS`, with the sizing rule in the comment); `code/app/jobs.py:43-50` (the clock and lease parameters), `105-108` (`drain` calls `reap_expired` first); `code/tests/test_leases.py` (`FakeClock`, four tests).
4. **Concepts to look up:** epoch floats versus timezone-aware datetimes on SQLite, `update(...).where(...)` with a `<=` comparison, dependency injection of a clock (a `Callable[[], float]` parameter), `asyncio.to_thread`, `MAX_BATCH_ATTEMPTS`.
5. **Concept questions before coding:**
   a. Why does `reclaim_expired` repeat the `status == running` check inside its update?
   <details><summary>Answer key (tutor only)</summary>Between the read and the write, a live worker can finish the batch. The re-check makes the sweeper lose that race, so a finished batch is never requeued.</details>
   b. Why is the lease a float of epoch seconds and not a datetime?
   <details><summary>Answer key (tutor only)</summary>SQLite drops the timezone from a timezone-aware datetime on the way in. A float compares the same on every backend and needs no conversion.</details>
   c. Why does the sweeper run inside `drain` and not on its own timer?
   <details><summary>Answer key (tutor only)</summary>The worker loop already runs on every pass. One sweep per pass is enough, and it needs no second task to start, stop or fail.</details>
6. **Pseudocode:**
   1. `claim_batch(sf, batch_id, now, lease_seconds)`: in one transaction, run the queued-to-running update and set `lease_expires_at = now + lease_seconds`; return None when rowcount is not 1.
   2. `reclaim_expired(sf, now)`: select running batches whose lease is at or before `now`; for each, pick `queued` if attempts are below the cap, else `dead`; update only if it is still running with an expired lease; collect the (batch id, new status) pairs that changed.
   3. `reap_expired(sf, queue, counters, now)`: for each pair, count `leases_expired`; put queued batch ids back on the queue; return the number requeued.
   4. `drain`: call `reap_expired` with `self.clock()` first, then process the queue as before.
7. **Learner writes:** the lease parameter on `claim_batch`, `reclaim_expired`, `reap_expired`, the column, the constant, the two `JobService` parameters and the sweep call; then the four tests in `tests/test_leases.py`.
8. **Review checklist (tutor):**
   - The lease is set in the same update that moves the batch to running.
   - `reclaim_expired` re-checks status and lease in its update, not only in its select.
   - `reap_expired` puts a batch on the queue only when the new status is queued.
   - The clock is read through `self.clock()`, never `time.time()` directly, so tests can move it.
9. **Common mistakes:**
   - Comparing a timezone-aware datetime with a naive one. Spot: `TypeError` in the sweep on SQLite.
   - A lease shorter than one batch's worst case. Spot: a slow but live batch is handed out twice (the `already_covered` check stops a second variant, not a second paid call).
   - Sleeping in a test to wait for a lease. Spot: slow and flaky tests; use the fake clock.
10. **Verify:** from `code/`, run `python -m pytest -q -p no:cacheprovider tests/test_leases.py`. Expect 4 passed.
11. **Known reference issues:** a live batch that runs past 600 s is handed out a second time (DESIGN section 12, item 11). Renewing the lease per lesson would close it. The sweep reads all expired rows in one query; at site scale add an index on `(status, lease_expires_at)`.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why re-check the status in the update? Points: a finish can land between the select and the update.
2. Why a float for the lease? Points: no timezone loss on SQLite; one comparison on every backend.
3. What does the sweep not protect against? Points: a live batch past its lease is handed out a second time.
</details>
13. **Done when:** `tests/test_leases.py` passes with all four tests, and the full suite passes (120 tests after the Phase 9 `scan` tests were added).

**Phase 7 end**
- **Evidence Ledger prompt:** *Ran & Passed* (`test_jobs.py`, `test_jobs_cancel.py`, and `test_leases.py` after the 28 Nov pass), *Read statically* (the claim and the status), *Untested* (two real worker processes, and a live batch that runs past its lease).
- **Senior interview questions:**
  1. Why is a queue message at-least-once safe here? <details><summary>Hint (tutor only)</summary>The claim is conditional, and a retry skips covered lessons.</details>
  2. What does a PARTIAL job tell the admin? <details><summary>Hint (tutor only)</summary>Some lessons generated; the dead batches need a human look (the last error is stored).</details>
  3. Why is a sync route for 5 lessons still useful? <details><summary>Hint (tutor only)</summary>Instant feedback for small tests; no queue overhead.</details>
  4. What replaces the in-process queue at scale? <details><summary>Hint (tutor only)</summary>SQS with the same message shape (ADR-004).</details>

## Phase 8: LLM resilience and model router (extra, site scope)
Delivers: retry, breaker (20% failures within 60 s), per-call timeout, reroute, and the three model-router rules. Done when: `pytest tests/test_resilience.py tests/test_model_router.py tests/test_gateway_faults.py` passes.

### Stage 8.1: Retry classification, backoff and the breaker
1. **Goal:** only transient errors are retried; the breaker opens when 20% of calls in a rolling 60 s window fail (at least 5 calls), waits 30 s, then lets one probe through.
2. **Files the learner creates or edits:** `app/resilience.py`, `app/counters.py`.
3. **Reference:** `code/app/resilience.py:15-29` (`TRANSIENT_STATUS`, `is_transient` 18-22 with `asyncio.TimeoutError`, `backoff_delays` 25-29), `32-123` (`CircuitBreaker`: `__init__` 37-58, `_advance` 60, `state` 66-69, `allow` 72-80, `record_success` 83-90, `record_failure` 92-100, `release_probe` 102-105, `_record` 107-111, `_tripped` 113-118, `_open` 120-123); `code/app/counters.py:6-21`.
4. **Concepts to look up:** `threading.Lock`, `time.monotonic`, `getattr(exc, "status_code", None)`, the half-open state.
5. **Concept questions before coding:**
   a. Why retry only transient errors?
   <details><summary>Answer key (tutor only)</summary>A bad request fails the same way every time. Retrying it wastes money and time, and a 400 says nothing about the provider's health.</details>
   b. Why does a probe that fails reopen the breaker?
   <details><summary>Answer key (tutor only)</summary>The provider is still failing. Reopening restarts the cooldown instead of flooding it.</details>
   c. Why is `record_success` allowed when the breaker is open?
   <details><summary>Answer key (tutor only)</summary>An in-flight call that succeeds shows the provider is healthy. It closes the breaker.</details>
6. **Pseudocode:**
   1. `is_transient`: timeouts and connection errors, or an HTTP status in the transient set.
   2. `backoff_delays`: base, then double, one fewer than the attempts.
   3. `CircuitBreaker.allow`: advance open to half-open after the cooldown; closed allows; half-open allows one probe.
   4. `record_failure`: in half-open, reopen; otherwise record the failure, drop calls older than the window, and open when the window has at least `min_calls` calls and the failure share is at least `failure_rate`.
   5. `record_success`: in half-open, close and clear the window; otherwise record a success.
   6. `release_probe`: clear the probe flag without changing the state (used when the probe is cancelled).
7. **Learner writes:** `is_transient`, `backoff_delays`, `CircuitBreaker` (with `release_probe`), `Counters`.
8. **Review checklist (tutor):**
   - Every state change happens under the lock.
   - `state` advances the half-open transition before reporting.
   - A failed probe clears the probe flag and reopens.
   - The rate is judged only when the window holds at least `min_calls` calls: 4 failures in a row do not open the breaker, 5 do.
   - Constructor values are validated, including `failure_rate` in (0, 1].
9. **Common mistakes:**
   - Calling `state` inside a locked section. Spot: a deadlock, because the lock is not reentrant.
   - Retrying a 400. Spot: double charges for a bad request.
10. **Verify:** `pytest tests/test_resilience.py -q`. Expect the five-in-a-row, 20%, 10% and window tests to pass (the 27 Nov rule).
11. **Known reference issues:** fixed in the 27 Nov pass. A cancelled probe (CancelledError is a `BaseException`) used to leave the half-open flag set. The gateway now calls `release_probe()` on cancellation, and `test_gateway_faults.py::test_a_cancelled_probe_frees_the_half_open_slot` proves it. `min_calls` (5) is our choice, not the site's.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why only transient? Points: retries should not repeat a bad request.
2. Why reopen on a failed probe? Points: the provider is still down.
3. What is the lock rule? Points: no nested locking; the lock is not reentrant.
</details>
13. **Done when:** the resilience tests pass.

### Stage 8.2: The gateway, the router and the provider list
1. **Goal:** `ainvoke` tries the task's provider chain: retry transient errors, reroute when attempts run out or a breaker is open, raise `AllProvidersDown` when none answers, and copy `failed_attempts` into the reply.
2. **Files the learner creates or edits:** `app/model_router.py`, `app/llm_gateway.py`, `app/container.py` (`_providers`, the gateway and the generator's `attempts`).
3. **Reference:** `code/app/model_router.py:10-21` (`TASK_TIER`, `TIER_PROVIDERS`), `24-32` (`tier_for`, `providers_for`); `code/app/llm_gateway.py:22-24` (`AllProvidersDown`), `27-30` (`Provider`), `33-100` (`LlmGateway`: the `call_timeout_s` argument at 42 and its check at 48-49, `ainvoke` 57-100 with the `wait_for` call at 77 and the `CancelledError` clause at 78-80); `code/tests/test_gateway_faults.py:1-56` (timeout and cancelled probe); `code/app/container.py:44-57` (`_providers`), `60-108` (`build_container`, the gateway and the `attempts=retries x providers`).
4. **Concepts to look up:** `dict.get`, `BaseMessage`, `AIMessage.model_copy(update=...)`, `bind_tools`, `try/except/else` order.
5. **Concept questions before coding:**
   a. Why does the cap reserve for `retries x providers`?
   <details><summary>Answer key (tutor only)</summary>That is the worst case the gateway can bill. A reservation below it can be overspent by retries.</details>
   b. Why is a non-transient error raised, not rerouted?
   <details><summary>Answer key (tutor only)</summary>Another provider would reject the same bad request. Rerouting only hides our bug.</details>
   c. Why copy `failed_attempts` into `response_metadata`?
   <details><summary>Answer key (tutor only)</summary>The generator needs to charge the failed calls, and the metadata is the only place that survives the return value.</details>
6. **Pseudocode:**
   1. `providers_for(task)`: tier from the task, then the provider names in order.
   2. For each name: skip if missing; skip if the breaker refuses; for each attempt call the model inside `asyncio.wait_for(..., call_timeout_s)`; on `CancelledError` release the probe and re-raise; on a non-transient error record success and raise; on a transient error (a timeout counts) record failure, break if out of attempts or the breaker opened, else sleep the backoff and retry.
   3. On success: record success; count a reroute if this is not the first provider tried; return a copy with the failure count and provider name in the metadata.
   4. After the loop: raise `AllProvidersDown`.
   5. `_providers`: primary always; small if `LLM_SMALL_MODEL` is set; backup if `LLM_BACKUP_PROVIDER` is set; the test path passes one provider.
7. **Learner writes:** `TASK_TIER`, `TIER_PROVIDERS`, `tier_for`, `providers_for`; `Provider`, `AllProvidersDown`, `LlmGateway.__init__` and `ainvoke`; `_providers` and the gateway and attempts wiring in `build_container`.
8. **Review checklist (tutor):**
   - A non-transient error calls `record_success` before raising.
   - `failed_attempts` counts every failed call, across providers.
   - The loop does not call `allow()` twice for one probe.
   - `attempts` for the generator is `retry_attempts x len(providers)`.
   - The unknown task raises `ValueError` from `tier_for`.
9. **Common mistakes:**
   - Calling `allow()` in the break check. Spot: it consumes the half-open probe.
   - Not copying the message. Spot: the reply's metadata is mutated in place.
10. **Verify:** `pytest tests/test_model_router.py -q`. Expect `failed_attempts == 3` on the reroute test.
11. **Known reference issues:** premium tasks use the same providers as standard tasks (ADR-005). The small model is only used for `feedback`.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why reserve for the worst case? Points: retries bill.
2. Why not reroute a bad request? Points: the same answer from every provider.
3. Why count failures across providers? Points: every failed call may have been billed.
</details>
13. **Done when:** `test_all_attempts_failing_reroutes_to_the_backup` and `test_every_provider_down_raises_all_providers_down` pass.

**Phase 8 end**
- **Evidence Ledger prompt:** *Ran & Passed* (`test_resilience.py`, `test_model_router.py`, `test_gateway_faults.py` after the 27 Nov pass), *Read statically* (the breaker lock rules and the window), *Untested* (a real provider outage, and the 30 s timeout against a live provider; the offline test uses a fake that never answers).
- **Senior interview questions:**
  1. Why retry three times and not ten? <details><summary>Hint (tutor only)</summary>Retry storms amplify an outage; the breaker is the real protection.</details>
  2. Why a breaker per provider? <details><summary>Hint (tutor only)</summary>One provider's outage must not block the others.</details>
  3. What does a reroute cost in quality? <details><summary>Hint (tutor only)</summary>The backup may write differently; the review step still catches it.</details>
  4. Why does the cap, not the breaker, bound your worst-case spend? <details><summary>Hint (tutor only)</summary>The breaker reacts after failures; the cap is checked before every call.</details>

## Phase 9: Adaptive playlists: warm and cold paths (extra, site scope)
Delivers: per-learner playlists, the validated sequencer, the adaptive service, and the sessions route. Done when: `pytest tests/test_playlist.py tests/test_adaptive.py tests/test_sessions_api.py tests/test_scan.py` passes.

### Stage 9.1: The playlist store and the refill lock
1. **Goal:** an atomic pop under concurrency; a playlist per learner and level; expiry as a whole; one refill at a time per learner and level.
2. **Files the learner creates or edits:** `app/playlist.py`.
3. **Reference:** `code/app/playlist.py:17-19` (`_Playlist`), `22-63` (`PlaylistStore`: `_fresh`, `push`, `pop`, `length`), `66-83` (`RefillLocks`).
4. **Concepts to look up:** `collections.deque.popleft`, `threading.Lock`, `dataclasses.field(default_factory=deque)`, the Redis LPOP and RPUSH contract.
5. **Concept questions before coding:**
   a. Why is the pop under a lock, when `deque.popleft` is already atomic in CPython?
   <details><summary>Answer key (tutor only)</summary>Check-then-pop is two steps: the emptiness check and the pop. The lock makes them one step, which is also what Redis LPOP gives us in one command.</details>
   b. Why does expiry drop the whole playlist?
   <details><summary>Answer key (tutor only)</summary>An old playlist may come from a previous level or a stale skill. Dropping it as a whole is safer than serving a partial stale list.</details>
   c. What does `RefillLocks` protect against?
   <details><summary>Answer key (tutor only)</summary>Two refills for one learner: double LLM spend and two competing playlists.</details>
6. **Pseudocode:**
   1. `_fresh(learner, level)`: return the playlist, or drop it and return None if expired.
   2. `push`: get or create the playlist with an expiry; extend it; return the length.
   3. `pop`: under the lock, get the fresh playlist; return None if missing or empty; else pop the left item.
   4. `RefillLocks.try_acquire`: add the key to a set unless present; `release` discards it.
7. **Learner writes:** `_Playlist`, `PlaylistStore` (all four methods), `RefillLocks`.
8. **Review checklist (tutor):**
   - Every method takes the lock once.
   - Expired playlists are deleted, not just ignored.
   - The key is `(learner_id, level)`.
   - `release` is safe to call twice.
9. **Common mistakes:**
   - Checking emptiness outside the lock. Spot: the concurrency test serves one lesson twice.
   - Refreshing the expiry on every pop. Spot: playlists never expire for an active learner.
10. **Verify:** `pytest tests/test_playlist.py -q`. The concurrency test pops 200 items with 400 threads and expects each once.
11. **Known reference issues:** the playlist lives in process. A restart empties it, and the cold path serves until refill (ADR-004, ADR-006).
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why a lock around check and pop? Points: one step, no double serve.
2. Why expire the whole list? Points: no partial stale list.
3. Why a refill lock? Points: one paid call per learner at a time.
</details>
13. **Done when:** `test_concurrent_pops_never_return_the_same_lesson_twice` passes.

### Stage 9.2: The sequencer, its checks and the rule-based order
1. **Goal:** the LLM reply is accepted only if it is JSON with valid ids from the pool, in range, with no duplicates; otherwise the rule-based order is used.
2. **Files the learner creates or edits:** `app/sequencer.py`, `app/repository_learning.py` (`refill_candidates`, `recent_lesson_ids`, `cold_candidates`, `quiz_item` for later).
3. **Reference:** `code/app/sequencer.py:12-13` (`PlaylistRejected`), `16-25` (`build_sequence_prompt`), `28-47` (`validate_playlist`), `50-55` (`rule_based_order`); `code/app/repository_learning.py:39-64` (`cold_candidates`), `67-79` (`refill_candidates`).
4. **Concepts to look up:** `json.loads`, `set` membership, `str.removeprefix`, `func.random()`, `Lesson.lesson_id.in_(...)`.
5. **Concept questions before coding:**
   a. Why reject an invented id instead of dropping it?
   <details><summary>Answer key (tutor only)</summary>A reply that invents one lesson may be wrong elsewhere. Rejecting it sends the whole refill to the rule-based fallback, which is safer than a partial repair.</details>
   b. Why does the cold query use `ORDER BY random()`?
   <details><summary>Answer key (tutor only)</summary>Two new learners should not get the same first lesson. It is fine here because the cold path scans only a bounded set.</details>
   c. Why is the sequencer prompt given only candidates, not the whole catalogue?
   <details><summary>Answer key (tutor only)</summary>The model can only pick from what we offer. A small, approved pool is the first safety layer.</details>
6. **Pseudocode:**
   1. `build_sequence_prompt`: state the rules (only listed ids, no repeats, JSON shape); add the level, the recent ids and the candidate lines.
   2. `validate_playlist`: strip a code fence; parse JSON; require a dict with a list of strings; check the size range; reject duplicates; reject any id outside the candidate set.
   3. `rule_based_order`: unseen lessons first, then recent ones, both in catalogue order.
   4. `cold_candidates`: approved at the level, not completed, not among the last events, random order, limited.
7. **Learner writes:** `PlaylistRejected`, `build_sequence_prompt`, `validate_playlist`, `rule_based_order`, `refill_candidates`, `cold_candidates`.
8. **Review checklist (tutor):**
   - The error for an invented id names only the first three ids.
   - The size check uses the min and max from settings.
   - `rule_based_order` never drops a candidate.
   - `cold_candidates` filters on approved at the level in SQL.
9. **Common mistakes:**
   - Repairing an invented id by dropping it. Spot: the test "rejects invented ids" passes only because it expected a rejection.
   - Forgetting to filter on approval in the cold query. Spot: a cold session serves an unapproved lesson.
10. **Verify:** `pytest tests/test_adaptive.py -k "validator or rule_based" -q`.
11. **Known reference issues:** the sequencer accepts a fenced reply by stripping backticks. A reply that is a fenced non-JSON block still raises `PlaylistRejected`, which is correct.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why reject, not repair? Points: a partial repair hides a bad reply.
2. Why only offer candidates? Points: the first safety layer.
3. Why approval in the cold SQL? Points: unapproved text never leaves the server.
</details>
13. **Done when:** the four validator cases and the rule-based order test pass.

### Stage 9.3: The adaptive service, the sessions route and the refill hook
1. **Goal:** a session pops a still-approved lesson (warm) or runs one cold query; a refill runs in the background after a completed lesson or a low playlist; the sequencer falls back on any failure.
2. **Files the learner creates or edits:** `app/adaptive.py`, `app/routes_sessions.py`, `app/routes_learning.py` (the refill hook), `app/main.py` (the sessions router include).
3. **Reference:** `code/app/adaptive.py:25-34` (constants and `SessionPick`), `37-122` (`AdaptiveService`: `pick_session`, `needs_refill`, `refill_if_low`, `refill`, `_sequence`, `scan`); `code/app/routes_sessions.py:16-33` (`start_session`); `code/app/routes_learning.py:21-33` (the `completed` branch); `code/tests/test_scan.py` (the `scan` tests: fakes only, no network).
4. **Concepts to look up:** `BackgroundTasks.add_task`, `asyncio.to_thread`, `try/finally` for the lock, `logger.exception`, `uuid.uuid4`.
5. **Concept questions before coding:**
   a. Why does the session route never call the LLM?
   <details><summary>Answer key (tutor only)</summary>The LLM adds seconds of latency and a failure mode to a request a learner is waiting on. The refill runs after the response.</details>
   b. Why does `refill` release the lock in `finally`?
   <details><summary>Answer key (tutor only)</summary>A failed refill must not leave the learner locked out of refills forever.</details>
   c. Why does `_sequence` catch a generic `Exception` as well as the named ones?
   <details><summary>Answer key (tutor only)</summary>The refill is background work. An unexpected error must still produce a playlist (the rule-based one), and the stack is logged.</details>
6. **Pseudocode:**
   1. `pick_session`: loop: pop; if None, stop; if the lesson is still approved at the level, return a warm pick; else count a stale drop and loop.
   2. After the loop: run the cold query with limit 1; return None if nothing; else a cold pick.
   3. `refill`: try to take the lock (busy if held); in `try`, load the pool and the history; `_sequence`; push; count the source; in `finally`, release.
   4. `_sequence`: call the gateway with the sequencing task; validate; on the named errors or any other, log and use the rule-based order, truncated to the max.
   5. Route: pick; 404 if none; if the playlist is low, add the refill task; return the session with the title from the brief.
   6. Progress route: after a `completed` event, add the refill task.
7. **Learner writes:** `SessionPick`, `AdaptiveService` (all methods), `start_session`, the `completed` branch in `post_progress`, the router include in `main.py`.
8. **Review checklist (tutor):**
   - `pick_session` returns None when nothing is approved, and the route maps that to 404.
   - The refill releases the lock in `finally`.
   - The sequencer call uses `task="sequencing"`.
   - The route response contains no answer and no body text.
   - `scan` counts only llm and rule_based outcomes.
9. **Common mistakes:**
   - Awaiting the refill inside the request. Spot: the session latency jumps to the LLM's.
   - Not releasing the lock on error. Spot: refills stop for that learner.
10. **Verify:** `pytest tests/test_adaptive.py tests/test_sessions_api.py tests/test_scan.py -q`. Copy `code/tests/test_scan.py` from the reference unchanged, as a spec (never edit it). The background refill test expects the playlist to hold L-002 after L-001 completes. The scan tests expect 6 passed.
11. **Known reference issues:** the test settings use playlists of 1 to 3 lessons, so the production 20-to-30 rule is not exercised. The five-minute scan has no scheduler in this build.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why no LLM on the session path? Points: latency and failure isolation.
2. Why release in finally? Points: no permanent lock-out.
3. Why catch generic errors in the sequencer? Points: background work must still produce a playlist.
</details>
13. **Done when:** `test_warm_path_serves_from_the_playlist_and_cold_path_without_one`, `test_a_completed_lesson_schedules_a_refill_in_the_background` and `test_session_response_has_no_answer_fields` pass, and `tests/test_scan.py` passes (6 tests).

**Phase 9 end**
- **Evidence Ledger prompt:** *Ran & Passed* (the four Phase 9 test files, including `test_scan.py`), *Read statically* (the refill lock release), *Untested* (the 20-to-30 playlist size and the scan scheduler).
- **Senior interview questions:**
  1. Why is LPOP the right primitive for a playlist? <details><summary>Hint (tutor only)</summary>One atomic step: the item leaves the list and cannot be served twice.</details>
  2. What does a cold start cost a new learner? <details><summary>Hint (tutor only)</summary>A less personalised first lesson; the rule-based query is in milliseconds.</details>
  3. Why are LLM sequencing costs the open question? <details><summary>Hint (tutor only)</summary>DESIGN section 11: about 2.5 million INR a day at site scale if every refill calls the LLM.</details>
  4. How would you prove the LLM order beats the rule order? <details><summary>Hint (tutor only)</summary>A human rubric on sampled playlists, against the rule-based baseline (DESIGN section 10).</details>

## Phase 10: Server-side grading (extra, site scope)
Delivers: deterministic grading, the tool-call feedback path with fallbacks, and the quiz routes. Done when: `pytest tests/test_grading.py` passes.

### Stage 10.1: The deterministic check
1. **Goal:** `is_correct` compares normalised text; case, spacing and edge punctuation do not count.
2. **Files the learner creates or edits:** `app/grading.py`.
3. **Reference:** `code/app/grading.py:8-10` (`normalise`), `13-16` (`is_correct`).
4. **Concepts to look up:** `str.casefold`, `str.split`, `str.strip` with a character set.
5. **Concept questions before coding:**
   a. Why `casefold` and not `lower`?
   <details><summary>Answer key (tutor only)</summary>`casefold` handles more languages correctly (for example German sharp s), which matters for a language app.</details>
   b. Why is an empty answer always wrong?
   <details><summary>Answer key (tutor only)</summary>An empty submission is not an answer. Marking it right would be a bug.</details>
6. **Pseudocode:**
   1. `normalise`: casefold; collapse runs of whitespace; strip edge punctuation.
   2. `is_correct`: return False for a blank answer; else compare the normalised answer with the normalised key.
7. **Learner writes:** `normalise`, `is_correct`.
8. **Review checklist (tutor):**
   - The blank check runs before the comparison.
   - Both sides are normalised.
   - No LLM or network call exists in this module.
9. **Common mistakes:**
   - Comparing without normalising. Spot: "Went." is marked wrong.
   - Stripping inner punctuation. Spot: "e.g." becomes "eg".
10. **Verify:** `pytest tests/test_grading.py -k normalise -q` and `-k is_correct` if you split them.
11. **Known reference issues:** grading is exact only for choices and fill-in-the-blank. Free text needs a rubric (DESIGN open item 13).
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why casefold? Points: correct comparison across scripts.
2. Why a blank check? Points: an empty answer is not an answer.
3. What is the limit of exact grading? Points: open answers.
</details>
13. **Done when:** the normalise and is-correct cases pass.

### Stage 10.2: The feedback tool path, the fallbacks and the quiz routes
1. **Goal:** the model may call `check_answer` (no arguments) to read the server's verdict and then writes one line; a skipped tool, an error, or a line that reveals the key falls back to a fixed line; quiz answers are graded and recorded.
2. **Files the learner creates or edits:** `app/feedback.py`, `app/quiz.py`, `app/routes_quiz.py`, `app/repository_learning.py` (`quiz_for_lesson`, `quiz_item`), `app/main.py` (the quiz router include), `tests/helpers.py` (`seed_quiz`).
3. **Reference:** `code/app/feedback.py:21-34` (`CHECK_TOOL`, `SYSTEM`, `FALLBACK`), `37-58` (`Feedback`, `write_feedback`); `code/app/quiz.py:28-49` (`grade_answer`); `code/app/routes_quiz.py:17-24` (`_require_approved`), `27-34` (`list_quiz`), `38-56` (`answer`); `code/app/repository_learning.py:95-108` (`quiz_for_lesson`, `quiz_item`).
4. **Concepts to look up:** `ToolMessage(content=..., tool_call_id=...)`, `AIMessage.tool_calls`, `SystemMessage`, `HumanMessage`, `model.bind_tools`, `ScriptedToolLLM` in the fakes.
5. **Concept questions before coding:**
   a. Why does the tool take no arguments?
   <details><summary>Answer key (tutor only)</summary>If the model passed a question id, it could grade a different question. The server binds the question and answer; the model only asks for the verdict.</details>
   b. Why does the fallback check the answer key in the text?
   <details><summary>Answer key (tutor only)</summary>A line like "the answer is went" gives the answer away. The check catches the leak and uses the fixed line.</details>
   c. Why is the verdict recorded even when the feedback is a fallback?
   <details><summary>Answer key (tutor only)</summary>The learner's progress must not depend on whether the model answered. The verdict and the wording are independent.</details>
6. **Pseudocode:**
   1. `write_feedback`: send the system and question messages with the tool; if no tool call, use the fallback; otherwise send the verdict back as a tool message and ask for the line.
   2. Empty text or a text containing the normalised key: fallback. Any exception: log and fallback.
   3. `grade_answer`: load the item; 404 if the lesson does not match; compute the verdict; get the feedback; record the progress event (score 100 or 0); return the result.
   4. Routes: check the lesson is approved for the learner's level (404 otherwise); list choices without answers; grade and return.
7. **Learner writes:** `CHECK_TOOL`, `FALLBACK`, `write_feedback`, `grade_answer`, `_require_approved`, `list_quiz`, `answer`, `quiz_for_lesson`, `quiz_item`, `seed_quiz`, and the router include.
8. **Review checklist (tutor):**
   - The list response has no answer field.
   - `grade_answer` checks the lesson matches before grading.
   - The fallback runs on every failure path.
   - The progress write happens whether or not the feedback is from the model.
   - The answer key is only read on the server.
9. **Common mistakes:**
   - Letting the model's text decide `is_correct`. Spot: the verdict flips with the model's mood.
   - Returning the answer in a 404 detail. Spot: a wrong-lesson probe reveals the key.
10. **Verify:** `pytest tests/test_grading.py -q` (all). The `test_quiz_list_has_no_answer_key` test asserts `"5/6"` is absent from the response text.
11. **Known reference issues:** the feedback prompt contains the learner's answer, which is data. The verdict does not depend on it, so a prompt injection changes wording only (DESIGN section 8). The quiz does not check the learner's level against the item's level beyond the route filter.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why no tool arguments? Points: the server binds the question.
2. Why a leak check? Points: the key must never reach the learner.
3. Why record the verdict regardless? Points: progress must not depend on the model.
</details>
13. **Done when:** `test_no_tool_call_uses_the_fallback_line`, `test_a_line_that_reveals_the_answer_is_replaced`, `test_answer_is_graded_on_the_server_and_recorded_as_progress` and `test_quiz_is_hidden_until_the_lesson_is_approved` pass.

**Phase 10 end**
- **Evidence Ledger prompt:** *Ran & Passed* (`test_grading.py`), *Read statically* (the list and the leak check), *Untested* (a real tool-calling model).
- **Senior interview questions:**
  1. Why is "the LLM writes, the code decides" the rule here? <details><summary>Hint (tutor only)</summary>A closed question has one right answer. A model guessing on it is a bad experience.</details>
  2. How would you grade a free-text translation? <details><summary>Hint (tutor only)</summary>A rubric and an LLM judge with a stated error rate; exact match is no longer enough (DESIGN open item 13).</details>
  3. What can a prompt injection in the learner's answer do? <details><summary>Hint (tutor only)</summary>Change the wording of the feedback line. It cannot change the verdict or leak the key past the check.</details>
  4. Why keep the answer key out of every response, even the error ones? <details><summary>Hint (tutor only)</summary>Errors are a common leak path: a detail string, a log, or a probe.</details>

## Phase 11: Monitoring and alerts (extra, site scope)
Delivers: the P99 rule, the telemetry, the snapshot, six alert rules, the metrics route and the latency middleware. Done when: `pytest tests/test_metrics.py` passes.

### Stage 11.1: The metric maths and the alert rules
1. **Goal:** P99 uses the nearest rank; each alert fires on its own threshold, and small samples never alert.
2. **Files the learner creates or edits:** `app/metrics.py`.
3. **Reference:** `code/app/metrics.py:16-21` (thresholds), `24-29` (`p99`), `32-43` (`LatencyWindow`), `46-49` (`Telemetry`), `52-70` (`build_snapshot`), `73-74` (`_error_rate`), `ALERT_RULES` (module-level tuple after `_error_rate`), `112-119` (`evaluate`).
4. **Concepts to look up:** `math.ceil`, `collections.deque(maxlen=...)`, `threading.Lock`, `tuple[tuple[str, str, Callable, str], ...]`, `sorted(key=...)`.
5. **Concept questions before coding:**
   a. Why nearest rank for P99 and not an average?
   <details><summary>Answer key (tutor only)</summary>An average hides the slow tail. The 99th percentile is the number the learner feels.</details>
   b. Why does every rule check a minimum sample size?
   <details><summary>Answer key (tutor only)</summary>Ten requests with one error is a 10% error rate and a false alarm. The floor keeps alerts for real trends.</details>
6. **Pseudocode:**
   1. `p99`: sort; take the element at the ceiling of 0.99 times the count, minus one; return 0 for no samples.
   2. `LatencyWindow`: a bounded deque under a lock.
   3. `build_snapshot`: read the caches, queue depth, latency, breakers, the cap totals and the counters off the container.
   4. Each rule: a name, a severity, a predicate on the snapshot, and a message.
   5. `evaluate`: keep the rules that fire; list critical first.
7. **Learner writes:** `p99`, `LatencyWindow`, `Telemetry`, `build_snapshot`, `_error_rate`, `ALERT_RULES`, `evaluate`.
8. **Review checklist (tutor):**
   - `p99` returns 0.0 for an empty list.
   - Each rule checks `MIN_SAMPLES` where a rate is involved.
   - `evaluate` does not call the live system; it only reads the snapshot.
   - Critical alerts sort first.
9. **Common mistakes:**
   - Off-by-one in the nearest rank. Spot: P99 of 1 to 100 gives 100, not 99.
   - Alerting on a rate with no sample floor. Spot: a quiet start-up fires alarms.
10. **Verify:** `pytest tests/test_metrics.py -k "p99 or threshold or small" -q`.
11. **Known reference issues:** the queue-depth threshold (500) is an assumption to tune in a live run.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why nearest rank? Points: the tail, not the mean.
2. Why a sample floor? Points: no false alarms on small counts.
3. Why evaluate a snapshot, not the system? Points: testable offline.
</details>
13. **Done when:** the P99, threshold and small-sample tests pass.

### Stage 11.2: The metrics route and the latency middleware
1. **Goal:** `GET /metrics` returns the snapshot and the alerts to a reviewer only; every request updates the latency window and the request and 5xx counters.
2. **Files the learner creates or edits:** `app/routes_metrics.py`, `app/main.py` (the middleware and the router include).
3. **Reference:** `code/app/routes_metrics.py:12-19` (`metrics`); `code/app/main.py:25-64` (`create_app`, with the `record_telemetry` middleware and the router loop).
4. **Concepts to look up:** `@app.middleware("http")`, `time.perf_counter`, `Depends(get_reviewer)`.
5. **Concept questions before coding:**
   a. Why reviewer-only for `/metrics`?
   <details><summary>Answer key (tutor only)</summary>The snapshot shows spend, breakers and queue state, which is operational detail. Keep it off the public surface.</details>
   b. Why does the middleware count 5xx responses rather than exceptions?
   <details><summary>Answer key (tutor only)</summary>An unhandled exception becomes a 500 response, and the response is what the client and the rate are about.</details>
6. **Pseudocode:**
   1. The route: build the snapshot; add the evaluated alerts; return it.
   2. The middleware: time the call; observe the latency; count one request; count a 5xx if the status is 500 or more.
   3. `create_app`: register the routers in one loop; add the middleware; keep `/health`.
7. **Learner writes:** the route, the middleware, the metrics router include.
8. **Review checklist (tutor):**
   - The metrics route takes `get_reviewer`.
   - The middleware counts every request once.
   - The router loop includes all seven routers.
9. **Common mistakes:**
   - Timing with `time.time`. Spot: the latency goes negative after a clock sync.
   - Forgetting the reviewer dependency. Spot: the snapshot leaks to anyone.
10. **Verify:** `pytest tests/test_metrics.py -k metrics_route -q`.
11. **Known reference issues:** `BaseHTTPMiddleware` (what `@app.middleware("http")` uses) changes how background tasks are awaited in some Starlette versions. Recheck the refill test after a Starlette upgrade.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why reviewer-only? Points: operational detail.
2. Why perf_counter? Points: monotonic timing.
3. What could break the refill test? Points: background task timing in middleware.
</details>
13. **Done when:** `test_metrics_route_needs_a_reviewer_and_reports_alerts` passes.

**Phase 11 end**
- **Evidence Ledger prompt:** *Ran & Passed* (`test_metrics.py`), *Read statically* (the middleware), *Untested* (the alert thresholds on live traffic).
- **Senior interview questions:**
  1. Why is P99 under 500 ms the target and not the mean? <details><summary>Hint (tutor only)</summary>The tail is what learners feel; the site's target is end to end.</details>
  2. Which alert would you page on first? <details><summary>Hint (tutor only)</summary>The content hit ratio and P99: they protect the learner path. The queue depth is a worker problem.</details>
  3. What does the cap warning at 90% protect? <details><summary>Hint (tutor only)</summary>A surprise stop at noon. Operators can raise the cap or slow generation before readers see 503s.</details>
  4. Where would you add a per-route latency breakdown? <details><summary>Hint (tutor only)</summary>Tracing spans per dependency (cache, DB, LLM) rather than more counters.</details>

## Phase 12: Load, chaos and live evals (extra, live)
Delivers: the load ramp and the chaos evidence in staging. Done when: the Phase 12 report in PHASES.md is filled with measured numbers. **Reference code not written.** This phase is run by the learner against a staging cluster.

### Stage 12.1: Load ramp and the ratio readings
1. **Goal:** a load script ramps the learner journey through 10K, 50K and 100K virtual users and then the site peak, and after each stage the measured P99, content hit ratio, pointer-miss ratio and alerts are recorded.
2. **Files the learner creates or edits:** a load script in the learner's `load/` folder (k6 or Locust). None in the reference.
3. **Reference:** `../docs/DESIGN.md` section 10 (live evals) and section 11 (cache sizing); `../docs/PHASES.md` phase 12 load targets. No code reference exists for the script. The readings come from `code/app/routes_metrics.py:12-19` (the `/metrics` route, reviewer only).
4. **Concepts to look up:** k6 `stages`, `check`, `thresholds`; Locust `HttpUser`; `/metrics` for the hit ratio and the alert list.
5. **Concept questions before coding:**
   a. Why ramp the load instead of starting at the peak?
   <details><summary>Answer key (tutor only)</summary>A ramp finds the knee: the point where P99 breaks. A jump only tells you it failed.</details>
   b. Which number tells you the cache is failing before the latency does?
   <details><summary>Answer key (tutor only)</summary>The content-cache hit ratio, and the pointer-miss ratio beside it (DESIGN section 12, item 8).</details>
6. **Pseudocode:**
   1. Script the learner journey: start a session, read a lesson, post progress.
   2. Ramp to 10K, 50K and 100K virtual users, then to the site's peak, in stages.
   3. After each stage, read `/metrics` and record the ratios and the alerts.
7. **Learner writes:** the load script with `stages` for the four targets, `thresholds` for P99 and the hit ratio, and the `X-Reviewer-Id` header on the `/metrics` read.
8. **Review checklist (tutor):**
   - Thresholds in the script match the targets (P99 500 ms, hit ratio 95%).
   - The ramp has the 10K, 50K and 100K stages before the site peak, not a jump to the peak.
   - The journey makes all three calls: session, lesson and progress.
   - Each stage reads `/metrics` after its run, and the reading is recorded with the stage.
9. **Common mistakes:**
   - Load from the same machine as the service. Spot: the client is the bottleneck, so the P99 measures the client.
   - Reading `/metrics` without the reviewer header. Spot: a 403 and no ratios in the record.
10. **Verify:** no test covers the script. By hand: the script's stage list shows 10K, 50K, 100K and then the peak, and one `/metrics` reading is recorded after each stage. Run only in staging, and only as the learner decides.
11. **Known reference issues:** the in-process caches, playlists and queue cannot meet the site's peak with more than 8 replicas (DESIGN section 11). Expect the hit-ratio result to fail unless a shared cache or CDN is in place.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why ramp? Points: find the knee.
2. Which ratio first? Points: the content and pointer hit ratios.
3. Why does the replica count matter for the hit ratio? Points: each replica has its own cache; the floor drops with more replicas.
</details>
13. **Done when:** the ramp has a measured row for 10K, 50K, 100K and the peak, each with P99, content hit ratio and pointer-miss ratio.

### Stage 12.2: Chaos runs and the report
1. **Goal:** each chaos experiment in the PHASES table runs alone, and its observed result is written beside the expected result, with the alerts that fired, in one report that also holds the Stage 12.1 ramp rows.
2. **Files the learner creates or edits:** a short report file in the learner's `load/` folder. None in the reference.
3. **Reference:** `../docs/PHASES.md` phase 12 chaos table (the five experiments and their expected results); `code/app/metrics.py` `ALERT_RULES` (the alert names the table cites: `breaker_open` at line 95 and `queue_depth_high` at line 85).
4. **Concepts to look up:** the chaos table in PHASES.md; the alert names in `ALERT_RULES`; the `/metrics` alert list (reviewer header, from Stage 12.1).
5. **Concept questions before coding:**
   a. Why run one chaos experiment at a time?
   <details><summary>Answer key (tutor only)</summary>A result with two faults has two possible causes. One run, one fault and one expected row keep each observed result readable.</details>
   b. What does a chaos run prove that a load run does not?
   <details><summary>Answer key (tutor only)</summary>A load run shows the system is fast when healthy. A chaos run shows what it does when one part fails: the expected response, the reroute, the alert, and no unreviewed text served.</details>
6. **Pseudocode:**
   1. For each row of the PHASES chaos table, in order: inject the fault in staging, run the load, then clear the fault before the next row.
   2. During each fault, read `/metrics` and note which alerts fired.
   3. Record the observed result beside the expected result from the table.
   4. Write the report: the Stage 12.1 ramp rows, then the five chaos rows, each with its observed result.
7. **Learner writes:** the report file, with the ramp rows from Stage 12.1, the five observed chaos rows, and the pointer-miss ratio beside the content ratio.
8. **Review checklist (tutor):**
   - Every chaos row has an observed result, not an expected one.
   - The report has the pointer-miss ratio as well as the content ratio.
   - Each row says whether its alert fired as predicted.
   - Every fault is cleared before the next row starts.
9. **Common mistakes:**
   - Reporting only the mean latency. Spot: the P99 breach is hidden.
   - Running two faults together. Spot: an unexpected result has two causes, and the report cannot say which.
10. **Verify:** no test covers the report. By hand: the report has the ramp rows and five observed chaos rows, and each chaos row names its alert result (fired or not).
11. **Known reference issues:**
   - The "primary returns 503" row depends on the breaker's minimum of 5 calls, which is our choice and not the site's (Stage 8.1).
   - The "pause the job worker" row depends on the queue-depth threshold of 500, an assumption to tune in a live run (Stage 11.1).
   - The "wipe all playlists" and "kill one API instance" rows depend on playlists living in process, so a restart empties them (Stage 9.1).
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why one fault per run? Points: a single cause for each result.
2. What makes a chaos row pass? Points: the observed result matches the expected one, and the alerts fired as predicted.
3. Why is "no unreviewed text served" a chaos check? Points: a provider failure must not publish pending text. A 202 or 503 carries no body text (Stage 5.2).
</details>
13. **Done when:** the report holds the measured ramp rows and all five observed chaos rows, and each chaos row says whether its alert fired.

**Phase 12 end**
- **Evidence Ledger prompt:** *Ran & Passed* (the staging runs, with their numbers), *Read statically* (the script), *Untested* (anything not run in staging).
- **Senior interview questions:**
  1. What does the hit-ratio floor say about the number of replicas? <details><summary>Hint (tutor only)</summary>DESIGN section 11: R at most 8 for 95% with in-process caches.</details>
  2. How would you know a chaos test passed? <details><summary>Hint (tutor only)</summary>The observed result matches the expected row, and the alerts fired as predicted.</details>
  3. Why measure the pointer-miss path? <details><summary>Hint (tutor only)</summary>It is the dominant read cost once the content cache is warm.</details>
  4. What would make you stop a ramp early? <details><summary>Hint (tutor only)</summary>An error rate over 1%, or P99 over 500 ms for a sustained window.</details>

## Phase 13: Ship and retro (extra)
Delivers: a deployable container, deploy configuration with env names only, ADR review, and a retro with measured numbers. Done when: the container answers `/health` in staging, and the retro records measured P99, hit ratios, cost per approved variant, and the refill source mix. **Reference code not written.**

### Stage 13.1: Container and deploy config
1. **Goal:** the service runs in a container with one worker, `/health` is the health check, and `.env` is not in the image.
2. **Files the learner creates or edits:** a `Dockerfile`, a deploy file and a `.dockerignore` in the learner's folder. Nothing in the reference.
3. **Reference:** `code/.env.example` (names only); `code/app/main.py:60` (the `/health` route in `create_app`).
4. **Concepts to look up:** multi-stage Docker builds, health checks, environment variables from a secret store, `uvicorn --workers`.
5. **Concept questions before coding:**
   a. Why is `.env` never copied into the image?
   <details><summary>Answer key (tutor only)</summary>Secrets baked into an image leak to every registry that holds it. The container gets its config at run time.</details>
   b. Why does more than one worker mean more than one queue and playlist store?
   <details><summary>Answer key (tutor only)</summary>Each worker process has its own in-process structures (ADR-004, ADR-006). Multiple workers need the shared stores first.</details>
6. **Pseudocode:**
   1. Build from a slim Python image; install the pinned requirements; copy the app and not `.env`.
   2. Run `uvicorn app.main:app` with one worker.
   3. Health check on `/health`.
7. **Learner writes:** the Dockerfile, the deploy file (env names only), and the `.dockerignore` that lists `.env`.
8. **Review checklist (tutor):**
   - `.env` is in `.dockerignore`, and the Dockerfile copies the app without it.
   - The health check targets `/health`.
   - The run command starts one worker.
   - The deploy file holds env names only, never a value.
9. **Common mistakes:**
   - Running more than one worker with in-process state. Spot: duplicate playlists and queue loss.
   - Baking `.env` into the image with a broad `COPY .`. Spot: `.env` appears in the image layers.
10. **Verify:** `docker build` and a `curl` to `/health` in staging (the learner runs these, not the tutor). By hand: `.dockerignore` lists `.env`.
11. **Known reference issues:** no migrations exist. The first deploy needs `create_all` or a migration tool (README verify step 6).
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. Why keep `.env` out of the image? Points: secrets in an image leak.
2. Why one worker? Points: in-process state.
3. What does a 200 from `/health` prove, and what does it not? Points: the process answers HTTP. It does not prove the live LLM provider works.
</details>
13. **Done when:** the container answers `/health` in staging.

### Stage 13.2: Retro with measured numbers and the ADR review
1. **Goal:** the retro states the measured P99, hit ratios, cost per approved variant and refill source mix, labels every assumption, and gives each ADR a decision.
2. **Files the learner creates or edits:** the retro file in the learner's folder. Nothing in the reference.
3. **Reference:** `../docs/adr/` (the six ADRs, ADR-001 to ADR-006, for the review list); `../docs/DESIGN.md` section 11 (cost); `code/app/adaptive.py:99` (the `refill_{source}` counter that gives the llm versus rule_based mix); `code/app/cost_cap.py:84` (`DailyCostCap.totals`, which gives the spent figure).
4. **Concepts to look up:** ADR records (context, decision, consequences); `Counters` and the `/metrics` snapshot; `DailyCostCap.totals`.
5. **Concept questions before coding:**
   a. What separates a measured number from an assumed one in the retro?
   <details><summary>Answer key (tutor only)</summary>A measured number has its run, its date and its load. An assumed number is a configured price or a design capacity, and the retro must say so.</details>
   b. Which ADR do you revisit first after the load and chaos runs?
   <details><summary>Answer key (tutor only)</summary>The one whose stated assumption a run contradicted. For example ADR-004 if the shared-state assumption fails with more than one replica, or ADR-001 (the read-through cache) if the content hit ratio falls below 95%.</details>
6. **Pseudocode:**
   1. Copy the measured P99 and the content and pointer hit ratios from the Stage 12.1 report, each with its run date.
   2. Cost per approved variant: divide the spent figure from `DailyCostCap.totals()` by the number of approved variants in the same window.
   3. Refill source mix: read the `refill_llm` and `refill_rule_based` counters and state each share.
   4. Copy the chaos results from the Stage 12.2 report.
   5. Walk each file in `docs/adr/` and mark it kept, revised or superseded, citing the measured number that decided it.
   6. Label every assumption: configured prices, per-instance capacity, and any figure not measured.
7. **Learner writes:** the retro file, with the measured numbers, the chaos summary, the cost per approved variant, the refill mix, and one decision line per ADR.
8. **Review checklist (tutor):**
   - Every number has its run and date.
   - The cost per approved variant comes from the cap's spent total, not from a list price.
   - The refill mix comes from the counters, not an estimate.
   - Each of the six ADRs has a decision line.
   - Every assumption is labelled as an assumption.
9. **Common mistakes:**
   - Quoting an assumed price as measured. Spot: the retro has no run reference beside the number.
   - Averaging P99 across runs. Spot: the retro quotes a mean of P99s, which is not a P99.
10. **Verify:** by hand: each number in the retro appears in the Stage 12.1 or 12.2 report under the same run, and there are six ADR decision lines.
11. **Known reference issues:** none specific to this stage. The cost figures depend on the price settings in `.env`, so the retro calls them configured prices, not invoices.
12. **Recall questions after the stage:**
<details><summary>Answer points (tutor only)</summary>
1. What must the retro label as an assumption? Points: prices and per-instance capacity.
2. Why not average P99 across runs? Points: a percentile of a mixed sample is not the mean of percentiles.
3. Why report the refill source mix? Points: the llm and rule_based shares show how much of the sequencing is the fallback.
</details>
13. **Done when:** the retro records the measured P99, hit ratios, cost per approved variant and refill mix, each with its run, and has one decision line per ADR.

**Phase 13 end**
- **Evidence Ledger prompt:** *Ran & Passed* (the health check in staging), *Read statically* (the Dockerfile), *Untested* (the retro numbers until measured).
- **Senior interview questions:**
  1. What is the first thing you change to run two replicas? <details><summary>Hint (tutor only)</summary>Move the caches, playlists and queue to Redis or a shared store (ADR-004).</details>
  2. How do you roll back a bad lesson already served? <details><summary>Hint (tutor only)</summary>Reject or supersede the variant; the pointer moves within 300 s; the content cache expires within an hour.</details>
  3. What would you put on the first on-call dashboard? <details><summary>Hint (tutor only)</summary>The six alert rules in metrics.py, with P99 and the content hit ratio first.</details>
  4. What did this build not prove? <details><summary>Hint (tutor only)</summary>Scale, multi-process correctness, and any live provider behaviour. Name them in the retro.</details>
