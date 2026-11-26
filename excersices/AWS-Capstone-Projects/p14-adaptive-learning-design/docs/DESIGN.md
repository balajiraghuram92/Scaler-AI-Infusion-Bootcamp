# p14 Adaptive learning app: system design

Course: Project 14, LLM System Design, Chapter 4. Site text: "Personalised lessons for millions of learners at once. Fast answers by generating content ahead of time. Low LLM costs and accurate content, with human review. Build: the APIs, data model and caching for an adaptive learning app."

Numbers marked **(assumption)** are placeholders to check against real traffic and the current provider price list before you quote them.

## 1. Problem framing

- **The ask:** serve personalised lessons to about 2 million learners, each doing about 5 lessons a day. Answers must be fast, LLM cost must be low, and every served word must be human-reviewed.
- **Who asks:** a learning-product lead (fictional). Learners read lessons. Reviewers approve or reject generated variants.
- **A good result looks like:** a cached lesson read in under 30 ms server-side. Unreviewed text is never shown, not even on a cache miss. Spend per approved lesson is known and capped per day. The doc says where the design breaks as traffic grows.

## 2. Requirements

**Functional**

- F1. `GET /lessons/{lesson_id}?level=` serves only the latest **approved** variant for that level.
- F2. `GET /me/next-lesson` returns the first lesson the learner has not completed that has approved content at their level. Identity comes from `X-User-Id` only.
- F3. `POST /progress` appends one progress event. Events are never updated or deleted.
- F4. A batch job pre-generates variants into `pending_review` with `get_llm`.
- F5. Reviewers approve or reject pending variants. Each decision is recorded.
- F6. On a miss with no approved variant, concurrent requests trigger at most one generation per key in each process (single-flight; section 12, item 7). The reply is 202 while content is in review.
- F7. A daily LLM cost cap blocks generation past the limit and fails closed.

**Non-functional**

- N1. Traffic: 2,000,000 learners x 5 lessons a day.
- N2. Server-side p95: lesson read on cache hit 30 ms; cache miss 60 ms; next-lesson 150 ms; progress write 100 ms.
- N3. Content cache hit ratio on `GET /lessons` at least 95%, measured from the cache counters.
- N4. LLM cost at most about 0.45 INR per approved variant **(assumption, see section 11)**. Default daily cap 500 INR.
- N5. 100% of served text is human-approved. Generated output is schema-valid at least 99% of the time (live eval).
- N6. Reads survive LLM and reviewer outages. Generation failure gives 503 or 202, never unreviewed text.
- N7. Progress events kept 2 years. Personal data limited to `display_name`. Erasure is an open question (section 12).

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Here | Why |
|---|---|---|
| `core/llminfo.py` `get_llm` / `enquire_llm`, fail-fast `ValueError` | **changed**: one function for Anthropic or an OpenAI-compatible endpoint | Provider-agnostic; the config check stays |
| `X-User-Id` header + `Depends(get_current_user)` | **reused**: `deps.get_current_learner` | Identity never comes from the body |
| `store.py` integer money maths | **reused idea**: `Decimal` and integer paise in `cost_cap.py` | Money is plain Python, never LLM output |
| `store.py` payload hash with `hmac.compare_digest` | not used | No booking approval here |
| Async pool + `app.state` lifespan | **changed**: sync SQLAlchemy engine, `asyncio.to_thread` for DB calls | Simpler; the single-flight logic is the teaching point |
| LangGraph checkpointer and `interrupt()` | not used | Review is a DB state machine, not a conversation |
| SSE streaming | not used | Lesson reads are whole documents |
| Hybrid RAG and RRF | not used | No retrieval in this project |
| (none) | **new here**: read-through cache with per-key single-flight, daily reserve/settle cost cap, append-only progress log | Core of this project |

## 4. Decisions and trade-offs

| Decision | Alternatives | Chosen | Why (ADR) |
|---|---|---|---|
| Read path | Write-through; CDN only; read-through | **Read-through** with TTL and per-key lock | ADR-001 |
| Content versioning | Edit in place; immutable versions | **Immutable versions**, key `(lesson_id, level, version)` | Cache never needs invalidating on content change |
| Generation timing | On-demand only; batch only; both | **Batch pre-generation plus capped on-miss fallback** | ADR-002 |
| Review | Auto-approve; sampled review; full review | **Full review** for the first catalogue version, then sampling as an option | Accuracy is the requirement |
| Storage | Redis for cache; async engine; sync engine | **PostgreSQL** plus in-process cache. Redis is the next step at 2+ replicas | Fewer moving parts first |
| Progress | Mutable counters; event log | **Append-only event log**; "completed" derived from it | ADR-003 |
| Cost cap | Sum after the fact; reserve then settle | **Reserve worst case, settle to actual** in the DB | ADR-003 |
| LLM output | `with_structured_output`; JSON text into Pydantic | **JSON text into Pydantic** | Runs offline with a fake chat model |

## 5. Architecture

```mermaid
flowchart LR
  LA[Learner app] -->|GET /lessons?level=| API[FastAPI api]
  LA -->|GET /me/next-lesson, POST /progress| API
  RV[Reviewer tool] -->|GET /reviews/pending, POST /reviews/id| API
  API --> PC[(Pointer cache: lesson, level to version, TTL 300 s)]
  API --> CC[(Content cache: lesson, level, version to body, TTL 3600 s)]
  API --> DB[(PostgreSQL)]
  API -->|miss with no approved version, capped| GEN[VariantGenerator]
  BJ[Batch job: python -m app.batch] --> GEN
  GEN --> CAP[DailyCostCap: reserve and settle]
  GEN --> LLM[get_llm: Anthropic or OpenAI-compatible]
  GEN --> DB
```

Components:

- `routes_lessons.py`, `routes_learning.py`, `routes_review.py`: HTTP only.
- `deps.py`: `get_current_learner` (from `X-User-Id`), `get_reviewer` (from `X-Reviewer-Id`, allow-listed).
- `lesson_service.py`: read-through logic, single-flight on generation, next-lesson scan.
- `cache.py`: `ReadThroughCache` with TTL, per-key lock, epoch check and counters.
- `generator.py`: `VariantGenerator.generate(lesson_id, level)`, the one function both the batch job and the API call.
- `cost_cap.py`: `DailyCostCap.reserve` and `settle`, `cost_paise`, `Pricing`.
- `reviews.py`, `progress.py`, `repository.py`: database functions, all sync, run through `to_thread`.
- `core/llminfo.py`: `get_llm`, `enquire_llm`.
- `container.py`: builds the objects once and stores them on `app.state`.

## 6. State and contracts

**Variant state machine:** `pending_review` goes to `approved` or `rejected`. Both are terminal. Only `approved` is ever read by `GET /lessons`.

**API**

| Method and path | Identity | Body or params | Reply |
|---|---|---|---|
| `GET /lessons/{lesson_id}?level=` | none (content is shared) | `level` in beginner, intermediate, advanced | 200 `LessonOut` if approved; 202 `{state: pending_review}`; 503 `{state: unavailable}`; 404 unknown lesson |
| `GET /me/next-lesson` | `X-User-Id` | none | 200 `NextLessonOut`; 404 nothing approved yet |
| `POST /progress` | `X-User-Id` | `ProgressIn` (extra fields forbidden) | 201 `ProgressOut`; 401 unknown learner; 404 unknown lesson; 422 bad body |
| `GET /reviews/pending?limit=` | `X-Reviewer-Id` | none | 200 list of `PendingReviewOut` |
| `POST /reviews/{variant_id}` | `X-Reviewer-Id` | `ReviewIn {decision, reason}` | 200 `ReviewOut {changed}`; 409 already decided differently; 403 not a reviewer; 404 unknown variant |

**Typed internal contracts:** `GeneratedLesson(body_md)` is what the LLM must return as JSON. `ServeResult(state, lesson)` is what the service returns. `ReviewResult` is what the review write returns.

## 7. Data and memory

| Table | Key | Notes | Index |
|---|---|---|---|
| `learners` | `learner_id` | `level`, `display_name` (label only) | PK |
| `concepts` | `concept_id` | `position` | PK |
| `lessons` | `lesson_id` | `concept_id`, `title`, `objective`, global `position` | `position` |
| `lesson_variants` | `variant_id` | `(lesson_id, level, version)` unique; `status`; `body_md`; model name; tokens; `cost_paise` | `(lesson_id, level, status)` |
| `progress_events` | `event_id` (UUID) | append-only; `learner_id`, `lesson_id`, `event_type`, `score` | `(learner_id, event_type)` |
| `review_decisions` | `decision_id` | audit row per decision, with `reviewer_id` and `reason` | `variant_id` |
| `llm_spend_daily` | `spend_date` | `spent_paise`, `reserved_paise` | PK |

- Lessons and variants are shared by all learners. There is no `user_id` on them.
- Progress is the only per-learner table. Every progress query filters on `learner_id` from the header.
- At 2M learners the progress table grows by about 3.6 GB a day (30M events x about 120 bytes). Partition by month.

## 8. Security and isolation

- `learner_id` comes only from the `X-User-Id` header through `get_current_learner`. `ProgressIn` has `extra="forbid"`, so a body field called `learner_id` gives 422.
- The LLM never chooses ids, levels or costs. The generator takes ids from the catalogue and the cost from plain Python.
- Unapproved text is filtered in SQL (`status = 'approved'`), not only in the cache. A cache bug alone cannot leak a pending variant.
- Reviewers are an allow-list (`REVIEWER_IDS`) in this dummy build. Replace with Entra ID app roles later.
- `GET /lessons` is public on purpose: content is not per-user and can move to a CDN later. Open question in section 12.
- Secrets are env names only (`.env.example`). `Settings` does not hold the API key. Its `repr` is never logged.

## 9. Failure modes

| Failure | Handling | Test that proves it |
|---|---|---|
| Restart | Caches go cold; reads fall back to PostgreSQL. Stuck reservations count against today's cap, so the cap fails closed | Read statically. No test simulates a crash between reserve and settle |
| Stampede on a cold content key | Per-key lock: one DB load | `test_cache.py::test_stampede_single_load` |
| Stampede on a missing approved version | Pointer lock plus outcome cache: one generation per process (section 12, item 7) | `test_lessons_api.py::test_generation_stampede` |
| Generation keeps failing | Outcome cached 30 s as `unavailable`, so no retry storm on the LLM | Read statically; add a persistent-failure test in phase 4 |
| Bad LLM JSON | `ValidationError` (a `ValueError`); no row written; the spend is still settled | `test_generator.py::test_bad_json_writes_nothing_and_is_charged` |
| LLM timeout or provider down | Reservation settles at worst case (fail closed); route returns 503 | `test_cost_cap.py::test_failed_call_settles_at_worst_case_and_releases_the_reservation` |
| Daily cap reached | `DailyCapExceeded` maps to 503 on misses; approved reads unaffected | `test_cost_cap.py::test_reads_return_503_when_the_cap_is_reached` and `test_generation_is_blocked_before_any_llm_call` |
| Double-click approve | Same decision returns `changed: false`; opposite decision gives 409 | `test_review.py::test_repeat_decision_is_idempotent` |
| Cross-learner progress | Learner from header only; events filtered by `learner_id` | `test_progress_api.py::test_progress_is_isolated_between_learners` |
| Pending text served | SQL status filter; pointer only ever points at approved rows | `test_lessons_api.py::test_unapproved_variant_is_never_served` |
| Load in flight during approval | Epoch check: a stale load is not stored | `test_cache.py::test_invalidation_during_a_load_is_not_stored` |
| Two replicas approve | Other replicas see the change within 300 s (pointer TTL) | Untested; accepted and documented (section 12, item 7) |
| Two replicas miss the same key | Each process has its own lock; the shared cap bounds spend; reviewers may see two pending variants | Untested (section 12, item 7) |
| Duplicate version insert (batch and API race) | Unique constraint; the loser fails and is logged; the read then returns 503 unavailable for 30 s | Key tested: `test_generator.py::test_seed_and_unique_version_key`. The race itself is untested |
| Multi-process cost cap | `SELECT ... FOR UPDATE` on PostgreSQL gives cross-process correctness. SQLite tests are single-process | Untested on PostgreSQL |

## 10. Evaluation plan

**Offline pytest (in `code/tests/`, no network):** cache hit and miss; TTL expiry; cache stampede (20 requests, 1 load); generation stampede (20 requests, 1 LLM call); unapproved never served; progress isolation; cap blocks generation; cap resets by day; reservation held during the call and settled to actual; failed call settled at worst case; concurrent reserves do not overshoot; bad JSON charged and not stored; batch skips existing; review idempotency; config fails fast.

**Live evals (not in this code yet):**

- Schema-valid generation rate on 50 objectives per level. Target at least 99%.
- Reviewer first-pass approval rate. Target at least 80%. Below that, rework the prompt before paying for more generation.
- Factual spot-check of 30 approved lessons against the source notes. Target zero critical errors.
- Reading-level rubric per level (manual).
- Load test on `GET /lessons` at 350 QPS (the 347 QPS peak from section 11, rounded up). Target p95 under 30 ms on a cache hit. Measure the pointer-miss path too (section 12, item 8).
- Content-cache hit ratio from `LessonService.contents.hit_ratio()` on staging. Target at least 95%.
- Cost per approved variant, from `lesson_variants.cost_paise` divided by approved count.

## 11. Cost and latency budget

**Capacity (assumptions in brackets)**

| Quantity | Working | Result |
|---|---|---|
| Lesson views per day | 2,000,000 x 5 | 10,000,000 |
| `GET /lessons` per day | one per view | 10,000,000 (115.7 QPS average) |
| `GET /me/next-lesson` per day | one per view [assumption] | 10,000,000 (115.7 QPS average) |
| `POST /progress` per day | 3 events per view (started, completed, quiz_passed) [assumption] | 30,000,000 (347.2 QPS average) |
| Peak factor | evening peak [assumption] | x3 |
| Peak QPS | 3 x average | lessons 347; next-lesson 347; progress 1,042 |
| Progress storage | 30M x 120 bytes | 3.6 GB a day; 2.6 TB for 2 years (raw) |
| Content working set | 2,000 lessons x 3 levels x 1 approved body, about 6 KB each [assumption; a 400-word body is about 2.5 KB, so this is conservative] | 36 MB, fits in each replica |

**Cache hit ratio target**

- Content keys: 6,000 (2,000 lessons x 3 levels) with TTL 3600 s.
- Upper bound on misses: a key can miss at most once per replica per hour (TTL 3600 s), so at most 24 a day per key per replica. With 4 replicas (assumption) that is at most 576,000 misses a day.
- Floor on hit ratio: 1 - 576,000 / 10,000,000 = **94.2%** (worst case). This assumes all 10M reads find an approved version, so all of them reach the content cache. Real traffic is skewed, so the target is **at least 95%**, measured. If it is missed, raise the TTL (content is immutable per version, so this is safe) or add a shared cache.
- Review note (26 Nov): the 94.2% counts content-cache lookups only, and pointer misses are not counted (section 12, item 8).

**Pointer cache load:** TTL 300 s means at most 288 loads per key per replica per day. That is 6,000 x 4 x 288 = 6.9M pointer loads a day, at most 69% of the 10M reads, about 80 QPS average on primary-key reads. PostgreSQL handles this easily. Each load is a pointer miss, which the hit ratio does not count (section 12, item 8).

**LLM cost per variant (all prices are assumptions, not a quoted list; check the current list)**

- Prices (assumption): 9 paise per 1,000 input tokens; 44 paise per 1,000 output tokens. These match the `.env.example` defaults. If the list is in dollars, convert it first.
- Tokens (assumption): about 900 input and 600 output per variant. The 600 is the `MAX_OUTPUT_TOKENS` cap. The 900 is conservative: the current prompt is about 360 characters, about 90 tokens by the code's estimate.
- Cost per generated variant: 900/1000 x 9 + 600/1000 x 44 = 8.1 + 26.4 = 34.5 paise. `cost_paise` rounds up, so the recorded cost is **35 paise, about 0.35 INR**.
- At 80% approval (assumption), cost per approved variant: 35 / 0.8 = 43.75 paise, about **0.44 INR**. That is under N4's 0.45 INR.
- One full pass over 6,000 approved variants: 6,000 / 0.8 = 7,500 generations x 35 paise = 262,500 paise, about **2,625 INR**.
- Default daily cap 500 INR (50,000 paise) allows 50,000 / 35 = 1,428 generations a day, about 1,430. A full pass takes 2,625 / 500 = about 5.3 days.
- Review note (26 Nov): 0.43 became 0.44 INR (0.35 / 0.8 is 0.4375), and 1,450 became about 1,430 generations a day, because the code records 35 paise per call.
- Not in INR: reviewer time. 6,000 variants x 3 minutes is 300 reviewer hours per catalogue version. Review, not the LLM, is the bottleneck.

**Latency budget (server-side, p95)**

| Path | Target | Where the time goes |
|---|---|---|
| `GET /lessons` hit | 30 ms | two dict lookups and JSON |
| `GET /lessons` miss | 60 ms | one pointer query, one body query |
| `GET /me/next-lesson` | 150 ms | one candidate query with NOT IN, then pointer checks |
| `POST /progress` | 100 ms | one insert and commit |
| Generation (202 path) | no target; seconds | LLM call; the client polls or waits for review |

## 12. Open questions

1. Reviewer capacity: 300 hours per catalogue version. Move to sampled review after the first two weeks, or keep full review?
2. Erasure: how do we delete a learner's progress on request while keeping an append-only log?
3. Next-lesson scan is capped at 20 candidates. Learners far behind need a precomputed queue per learner, refreshed on each progress event.
4. Multiple replicas: move both caches to Redis, or use PostgreSQL `LISTEN/NOTIFY` for invalidation?
5. Should `GET /lessons` require a learner token to slow scraping of approved content?
6. Prices: confirm the current provider price list before quoting any INR figure.
7. **Cross-replica limit (untested).** Single-flight, the outcome cache and the epoch check run inside one process. Across replicas, a pointer change reaches other replicas only when their 300 s TTL expires, so they can serve the previous approved version, or a stale 202, for up to 300 s. Two replicas that miss the same key at the same moment can each run one generation, so reviewers may see two pending variants for that key. The unique version key stops a duplicate version number, not a second paid call. The shared daily cap (PostgreSQL row lock) still bounds spend. There is no multi-process test. Fix options: shared invalidation (item 4) and a database claim row before each generation.
8. **What the hit ratio and the 30 ms target cover.** The 94.2% and 95% figures count content-cache lookups only. A read whose pointer has expired still reads PostgreSQL, and by the bound in section 11 that is up to 69% of reads. The 30 ms target therefore describes only reads where both caches hit. Phase 7 must measure the pointer-miss path too and report both ratios.

## 13. Four senior interview questions

1. **Why a lock per key instead of one global lock or a queue?** Hint: a global lock serialises unrelated keys. A per-key lock keeps the catalogue parallel. Mention the growth of the lock map (bounded by keys) and the retry storm that the outcome cache prevents.
2. **Why put the version in the cache key instead of invalidating on edit?** Hint: an immutable version never needs invalidation. Only the pointer changes, and the epoch check stops an in-flight load from storing a stale pointer.
3. **How does the cost cap stay correct when a provider call times out after billing you?** Hint: reserve the worst case, settle to actual on success, and settle the worst case on exception. Stuck reservations fail closed until the day rolls over.
4. **Why is progress append-only, and how do you compute "completed" at 347 writes a second?** Hint: the log gives an audit trail and no lost updates. Derive state with an indexed query and partition by month. Mention the costs of NOT IN versus a materialised view.
