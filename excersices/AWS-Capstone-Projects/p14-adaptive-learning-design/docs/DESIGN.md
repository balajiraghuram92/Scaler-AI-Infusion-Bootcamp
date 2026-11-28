# p14 Adaptive learning app: system design

Course: Project 14, LLM System Design, Chapter 4. Site text: "Personalised lessons for millions of learners at once. Fast answers by generating content ahead of time. Low LLM costs and accurate content, with human review. Build: the APIs, data model and caching for an adaptive learning app."

Numbers marked **(assumption)** are placeholders to check against real traffic and the current provider price list before you quote them. Site figures are quoted as the site gives them.

## Scope from the site page

Every deliverable, lab, metric, table and rubric item on the site page (`AWS-Capstone/adaptive-learning-case-study/index.html`) has a row. **Covered** means code and an offline test exist. **Design only** means a design row and a stage, with the code README saying "reference code not written". **Out of scope** gives the reason.

| Site item | Where we cover it | Status |
|---|---|---|
| Learner app screens (home, lesson, streak) | not built: UI | Out of scope (UI) |
| Starter kit, 16 concepts | reading material; terms are defined in STAGES concept lists | Out of scope (reading, not a build item) |
| Lesson generation for every language and level | `generator.py` (phase 3), batch CLI `batch.py` (phase 3) | Covered |
| Adaptive curation | playlists, warm and cold paths, refill (phase 9) | Covered |
| P99 under 500 ms, end to end | N2 targets; load test at site scale (phase 12) | Design + live (phase 12) |
| High accuracy: no wrong answers | human review (phase 4), exact grading (phase 10) | Covered |
| High availability: LLM outage must not take the app down | gateway, retry, breaker, reroute (phase 8); reads served from approved content | Covered |
| Personalised lessons | sequencing with validation (phase 9) | Covered |
| Cost-effective LLM use | daily cap (phase 3), model router (phase 8), sequencing budget (section 11) | Covered |
| Scalable to peaks across time zones | section 11 scale path; load test (phase 12) | Design + live |
| Back-of-envelope: 50M DAU, 17,400 q/s, 52K RPS, 260K peak, 350K with extras, 90K writes/s | section 1 and section 11, site figures restored | Covered (arithmetic) |
| Interactive numbers calculator | UI | Out of scope (UI) |
| Admin: sync generation for 5 or fewer | `POST /admin/generation` (phase 7) | Covered |
| Admin: async generation job, 202 + job_id | `POST /admin/generation-jobs` (phase 7) | Covered |
| Admin: job status (poll) | `GET /admin/generation-jobs/{job_id}` (phase 7) | Covered |
| Admin: a job's questions (paged) | `GET /admin/generation-jobs/{job_id}/variants` (phase 7); lessons, not questions | Covered (unit is a lesson) |
| Admin: review one item in detail | `GET /reviews/{variant_id}` (phase 4) | Covered |
| Admin: batch approve or reject | `POST /reviews/batch` (phase 4) | Covered |
| Admin: fix a generated item (PATCH) | `PATCH /reviews/{variant_id}` makes a new pending version (phase 4) | Covered |
| Learner: start a lesson session (`POST /lesson-sessions`) | `POST /me/lesson-sessions` (phase 9); one lesson per session, not 10 to 20 questions | Covered, with the unit changed to a lesson |
| Answers never sent to the client | quiz list has no answer field; `test_grading.py` checks the response text | Covered |
| Item statuses NEW, IN_REVIEW, ACCEPTED, REJECTED, LIVE | `pending_review`, `approved`, `rejected`; approved is live. No nightly ingestion | Partly: nightly ingest out of scope (ADR-004) |
| Two systems: offline factory and online tutor | phases 3 and 9; section 5 | Covered |
| Orchestrator: model router (simple, complex, premium) | `model_router.py`, 3 rules (phase 8) | Covered; premium uses the primary model until a top model is configured |
| Prompt layer with guardrails per level | `build_prompt` and `LEVEL_GUIDE` (phase 3) | Covered (guardrail per level, not slang rules) |
| Resilience: retry, backoff, breaker, reroute, tiered fallback | `resilience.py`, `llm_gateway.py` (phase 8) | Covered |
| Breaker: 5 failures in a row, 30 s cooldown, half-open probe | The 5-in-a-row trigger is now a special case of the window rule (5 of 5 calls fail); 30 s cooldown and half-open probe kept | Covered (27 Nov) |
| Breaker: 20% error rate within 60 s | `resilience.py` `CircuitBreaker` (`failure_rate` 0.20, `window_seconds` 60, `min_calls` 5); tests in `test_resilience.py` | Covered (27 Nov). Learner decision: `min_calls` is our choice |
| Per-call provider timeout | `llm_call_timeout_seconds` (30 s), `asyncio.wait_for` in `llm_gateway.py` | Covered (27 Nov) |
| Stuck `running` batch on cancellation | `jobs.py` `run_claimed` hands the batch back on `BaseException` | Covered for cancellation (27 Nov). A crashed process is still open (open item 11) |
| Safety and validation of every LLM reply | `parse_generated_lesson`, `validate_playlist` (no invented ids) | Covered; content moderation out of scope (needs a classifier) |
| Data lake: events to Parquet on S3 | progress events exist; lake and Firehose not built | Out of scope (ADR-004) |
| Warm path: atomic LPOP from a playlist | `playlist.py` `PlaylistStore.pop` (phase 9) | Covered in process; Redis form in ADR-006 |
| Cold path: rule-based query, then refill | `repository_learning.cold_candidates`, `adaptive.pick_session` | Covered |
| Refill: event trigger, buffer check, context, LLM sequencing | `routes_learning` background task, `adaptive.refill_if_low`, `sequencer.py` | Covered |
| Five-minute safety scan | `adaptive.scan()` function (`adaptive.py:116`) | Partly: the code exists, but no offline test calls it yet (code gap); the scheduler is out of scope |
| Per-learner refill lock (`SET NX EX`) | `RefillLocks` in process | Covered in process; Redis form in ADR-006 |
| Stale playlists: version or expiry | playlists expire as a whole (`PLAYLIST_TTL_SECONDS`), keyed by level | Covered (expiry) |
| Redis cluster and RDB snapshots | not built | Out of scope (ADR-004) |
| Playlist memory: 54 GB raw | section 11 | Covered (arithmetic) |
| DynamoDB lesson_history with 90-day TTL, Streams, Firehose | progress events in one plain PostgreSQL table; monthly partitioning, TTL and archive are designed in section 7 and not built | Design only; the store swap is in ADR-004 |
| skill_strength table | no skill model in the catalogue; scores live in progress events | Out of scope (no skills in our catalogue) |
| questions_staging and question_bank with pgvector | `lesson_variants` (pending and approved) | Covered for staging and bank |
| Semantic de-duplication with pgvector | design in section 7 | Design only (needs pgvector and embeddings; SQLite cannot run it) |
| Worker idempotency, dead-letter, PARTIAL and FAILED, atomic counting | `jobs.py` claim, dead state, status derived from batch rows | Covered (no counter race: status is a query over batch rows) |
| Exact grading with a tool | `grading.py`, `feedback.py`, `quiz.py`, quiz routes (phase 10) | Covered |
| Load test with k6, 10K to 100K virtual users, then site scale | phase 12 | Design only (live infrastructure) |
| AI quality regression set on every prompt change | section 10, live evals | Design only (needs a live model) |
| Chaos experiments | phase 12 table | Design only (live infrastructure) |
| Monitoring signals: P99, cache hit rate, queue depth, job duration, dependency health, traffic, 5xx, saturation | `metrics.py` and `GET /metrics` (phase 11); job duration is design only | Covered except job duration |
| Observability platform (Grafana, Datadog) | out of scope: infrastructure | Out of scope |
| Learning-quality metrics: completion, return rate, accuracy trend, rejection rate | cold-path share counter only | Partly; the rest needs an analytics store |
| Interview framework (45 minutes) and quiz | rehearsal: section 13 and phase-end questions in STAGES | Out of scope as a build item |
| Trade-offs to say aloud | sections 4 and 12 | Covered |
| CEFR levels A1 to C2 | three levels (beginner, intermediate, advanced) | Out of scope (decision: open item 10) |
| Admin token | reviewer allow-list (`REVIEWER_IDS`) | Covered with a stand-in (section 8) |
| Tiered models (small, mid, top) | small via `LLM_SMALL_MODEL`; top tier not configured | Partly |
| Several LLM providers | primary plus backup via `LLM_BACKUP_*` | Covered |
| Queue service (SQS) | `JobQueue` in process | Out of scope (ADR-004) |
| Hosting (containers, Kubernetes, autoscaling on queue depth) | phase 13 | Design only (infrastructure) |

Count (audit 2, 60 rows): covered 38 (including covered with a stand-in and covered in process), design only 8, out of scope 10, partly 4.

## 1. Problem framing

- **The ask (site):** 50 million daily active users. Each learner does 3 lessons a day, and each lesson has 10 questions. The app teaches 50 languages; the most popular have about 250 lessons each, the less common ones up to 70. Answers must be fast, LLM cost must be low, and every served word must be human-reviewed.
- **Who asks:** a learning-product lead (fictional). Learners read lessons and answer questions. Reviewers approve or reject generated variants.
- **A good result looks like:** a lesson read on a cache hit is fast server-side. Unreviewed text is never shown, not even on a cache miss. Learners start a lesson in under 50 ms (site). Spend per approved lesson is known and capped per day. The doc says where the design breaks as traffic grows (section 11).
- **Scale:** 1.5 billion questions a day is 1,500,000,000 / 86,400 ≈ 17,400 questions a second. The reference build is one process with one PostgreSQL database and cannot serve that. Section 11 states the scale path. The code proves the logic; the load test (phase 12) is where the scale is tested.

## 2. Requirements

**Functional**

- F1. `GET /lessons/{lesson_id}?level=` serves only the latest **approved** variant for that level.
- F2. `GET /me/next-lesson` returns the first lesson the learner has not completed that has approved content at their level. Identity comes from `X-User-Id` only.
- F3. `POST /progress` appends one progress event. Events are never updated or deleted. A `completed` event schedules a playlist refill in the background.
- F4. Batch pre-generation (`python -m app.batch`) and async jobs (`POST /admin/generation-jobs`, 202, polling) write `pending_review` variants with `get_llm` through the gateway.
- F5. Reviewers approve or reject, one at a time or in batches. Each decision is recorded. A pending variant can be edited, which makes a new pending version.
- F6. On a miss with no approved variant, concurrent requests trigger at most one generation per key in each process (single-flight; section 12, item 7). The reply is 202 while content is in review.
- F7. A daily LLM cost cap blocks generation past the limit and fails closed. Retries are charged.
- F8. Adaptive sessions: `POST /me/lesson-sessions` takes the next lesson from the learner's playlist (warm path) or from one rule-based query (cold path). It never calls the LLM.
- F9. Playlists are refilled in the background: the LLM orders 20 to 30 candidate lessons, the reply is validated, and a rule-based order is the fallback.
- F10. Server-side grading: quiz answers are checked on the server with a deterministic check. The LLM writes one line of feedback through a `check_answer` tool. The answer key never reaches the client.
- F11. Provider resilience: transient errors are retried with backoff, a breaker stops calls to a failing provider, and requests reroute to a backup.
- F12. `GET /metrics` (reviewers only) reports cache hit ratios, queue depth, breaker states, spend and the alerts that fire.

**Non-functional**

- N1. Traffic (site): 50,000,000 DAU x 3 lessons x 10 questions = 1.5 billion questions a day. Average about 17,400 questions a second. Peak with extras about 350,000 RPS (section 11).
- N2. End to end (site): P99 under 500 ms from submit to feedback or next question. Server-side p95 targets for this code: lesson read on cache hit 30 ms; cache miss 60 ms; session start 50 ms (warm path, one playlist pop and one cache read); progress write 100 ms; grading 150 ms; the feedback line has its own 2-second target **(assumption)**.
- N3. Content cache hit ratio on `GET /lessons` at least 95%, measured from the cache counters and the metrics alert (`content_hit_ratio_below_floor`).
- N4. LLM cost at most about 0.45 INR per approved variant **(assumption, see section 11)**. Default daily cap 500 INR.
- N5. 100% of served text is human-approved. Generated output is schema-valid at least 99% of the time (live eval).
- N6. Reads survive LLM and reviewer outages. Generation failure gives 503 or 202, never unreviewed text. Session start never waits for the LLM.
- N7. Progress events kept 2 years. Personal data limited to `display_name`. Erasure is an open question (section 12).

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Here | Why |
|---|---|---|
| `core/llminfo.py` `get_llm` / `enquire_llm`, fail-fast `ValueError` | **changed**: `get_llm(prefix=, model=)` builds primary, backup (`LLM_BACKUP_*`) and small (`LLM_SMALL_MODEL`) models | Provider-agnostic; the config check stays |
| `X-User-Id` header + `Depends(get_current_user)` | **reused**: `deps.get_current_learner` | Identity never comes from the body |
| `store.py` integer money maths | **reused idea**: `Decimal` and integer paise in `cost_cap.py` | Money is plain Python, never LLM output |
| `store.py` payload hash with `hmac.compare_digest` | not used | No booking approval here |
| Async pool + `app.state` lifespan | **changed**: sync SQLAlchemy engine, `asyncio.to_thread` for DB calls; the job worker runs from the lifespan | Simpler; the single-flight logic is the teaching point |
| LangGraph checkpointer and `interrupt()` | not used | Review is a DB state machine, not a conversation |
| SSE streaming | not used | Lesson reads are whole documents |
| Hybrid RAG and RRF | not used | No retrieval in this project |
| (none) | **new here**: read-through cache with per-key single-flight, daily reserve/settle cost cap, append-only progress log | Core of this project |
| (none) | **new here**: LLM gateway with retries, breakers and reroutes; model router; async jobs; playlists; sequencer validation; tool-based grading; metrics | Site scope (section 0 table) |

## 4. Decisions and trade-offs

| Decision | Alternatives | Chosen | Why (ADR) |
|---|---|---|---|
| Read path | Write-through; CDN only; read-through | **Read-through** with TTL and per-key lock | ADR-001 |
| Content versioning | Edit in place; immutable versions | **Immutable versions**, key `(lesson_id, level, version)`; an edit makes a new pending version | Cache never needs invalidating on content change |
| Generation timing | On-demand only; batch only; both | **Batch pre-generation, async jobs, and a capped on-miss fallback** | ADR-002 |
| Review | Auto-approve; sampled review; full review | **Full review** for the first catalogue version, then sampling as an option | Accuracy is the requirement |
| Storage | Redis for cache; DynamoDB for progress; async engine; sync engine | **PostgreSQL** plus in-process caches and playlists. Redis and a sharded progress store are the scale path | ADR-004 |
| Progress | Mutable counters; event log | **Append-only event log**; "completed" derived from it | ADR-003 |
| Cost cap | Sum after the fact; reserve then settle | **Reserve worst case for all attempts, settle to actual, charge failed attempts** | ADR-003, ADR-005 |
| Retries and breakers | none; retry only; retry plus breaker plus reroute | **Retry 3 times with backoff, breaker per provider (20% failures within 60 s, at least 5 calls, 30 s cooldown), a 30 s timeout on each call, reroute** | ADR-005 |
| Model choice | one model; router by task | **Router by task tier** (simple, standard, premium) | ADR-005 |
| Job queue | SQS; in-process queue | **In-process queue with batch rows as the truth** | ADR-004 |
| Playlists | Redis lists with LPOP; in-process deque | **In-process deque with atomic pop**; Redis lists are the scale path | ADR-006 |
| Sequencing | rule-based only; LLM only | **LLM orders, validated; rule-based on any failure** | ADR-006 |
| Grading | LLM judges; deterministic only; deterministic plus LLM text | **Deterministic verdict; LLM writes words through a tool** | ADR-006 |
| LLM output | `with_structured_output`; JSON text into Pydantic | **JSON text into Pydantic** | Runs offline with a fake chat model |

## 5. Architecture

```mermaid
flowchart LR
  LA[Learner app] -->|GET /lessons, POST /me/lesson-sessions, POST /progress, quiz| API[FastAPI api]
  RV[Reviewer tool] -->|review, batch, edit, admin jobs, /metrics| API
  API --> PC[(Pointer cache: 300 s)]
  API --> CC[(Content cache: 3600 s)]
  API --> DB[(PostgreSQL)]
  API --> PL[(Playlists: in process)]
  API --> Q[(Job queue: in process)]
  API -->|miss, no approved version, capped| GEN[VariantGenerator]
  Q --> JW[Job worker: claim, generate, finish]
  JW --> GEN
  BJ[Batch CLI] --> GEN
  API -->|refill after a completed lesson| AD[AdaptiveService]
  AD --> SEQ[Sequencer: prompt, validate, rule-based fallback]
  AD --> PL
  GEN --> GW[LlmGateway: retry, breaker, reroute]
  SEQ --> GW
  FB[Feedback: check_answer tool] --> GW
  GW --> P1[primary] & P2[small] & P3[backup]
  GEN --> CAP[DailyCostCap: reserve and settle]
```

Components:

- `routes_lessons.py`, `routes_learning.py`, `routes_sessions.py`, `routes_quiz.py`: learner HTTP only.
- `routes_review.py`, `routes_jobs.py`, `routes_metrics.py`: reviewer and admin HTTP only.
- `deps.py`: `get_current_learner` (from `X-User-Id`), `get_reviewer` (from `X-Reviewer-Id`, allow-listed).
- `lesson_service.py`: read-through logic, single-flight on generation, next-lesson scan.
- `cache.py`: `ReadThroughCache` with TTL, per-key lock, epoch check and counters.
- `generator.py`: `VariantGenerator.generate(lesson_id, level, job_id=None)`, the one function every path calls.
- `cost_cap.py`: `DailyCostCap.reserve` and `settle`, `cost_paise`, `Pricing`.
- `llm_gateway.py`, `resilience.py`, `model_router.py`, `counters.py`: retries, breakers, reroutes, task tiers and counters.
- `jobs.py`, `job_queue.py`, `repository_admin.py`, `models_jobs.py`: async generation.
- `playlist.py`, `sequencer.py`, `adaptive.py`, `repository_learning.py`: adaptive curation.
- `grading.py`, `feedback.py`, `quiz.py`: server-side grading.
- `metrics.py`: latency window, snapshot, alert rules.
- `reviews.py`, `progress.py`, `repository.py`: database functions, all sync, run through `to_thread`.
- `core/llminfo.py`: `get_llm`, `enquire_llm`.
- `container.py`: builds the objects once and stores them on `app.state`.

## 6. State and contracts

**Variant state machine:** `pending_review` goes to `approved` or `rejected`. Both are terminal. An edit of a pending variant rejects it (reason: superseded) and inserts a new `pending_review` version. Only `approved` is ever read by `GET /lessons`.

**Batch state machine:** `queued` goes to `running`, then `done`, or back to `queued` (attempt below 3), or `dead` (attempt 3, or the daily cap). A job's status is derived: PENDING (nothing started), PROCESSING (some running or finished), COMPLETED (all done), PARTIAL (some dead), FAILED (all dead).

**API**

| Method and path | Identity | Body or params | Reply |
|---|---|---|---|
| `GET /lessons/{lesson_id}?level=` | none (content is shared) | `level` in beginner, intermediate, advanced | 200 `LessonOut` if approved; 202 `{state: pending_review}`; 503 `{state: unavailable}`; 404 unknown lesson |
| `GET /me/next-lesson` | `X-User-Id` | none | 200 `NextLessonOut`; 404 nothing approved yet |
| `POST /me/lesson-sessions` | `X-User-Id` | none | 201 `LessonSessionOut` (`path` warm or cold); 404 nothing approved yet |
| `POST /progress` | `X-User-Id` | `ProgressIn` (extra fields forbidden) | 201 `ProgressOut`; 401 unknown learner; 404 unknown lesson; 422 bad body |
| `GET /lessons/{lesson_id}/quiz` | `X-User-Id` | none | 200 list of `QuizQuestionOut` (no answer field); 404 not approved for this learner's level |
| `POST /lessons/{lesson_id}/quiz/{question_id}/answer` | `X-User-Id` | `AnswerIn {answer}` | 200 `AnswerOut {is_correct, feedback, feedback_source}`; 404 question not in this lesson |
| `GET /reviews/pending?limit=` | `X-Reviewer-Id` | none | 200 list of `PendingReviewOut` |
| `GET /reviews/{variant_id}` | `X-Reviewer-Id` | none | 200 `VariantDetailOut`; 404 unknown |
| `POST /reviews/{variant_id}` | `X-Reviewer-Id` | `ReviewIn {decision, reason}` | 200 `ReviewOut {changed}`; 409 already decided differently; 403 not a reviewer; 404 unknown variant |
| `POST /reviews/batch` | `X-Reviewer-Id` | `BatchReviewIn {variant_ids (max 100), decision}` | 200 `{updated, unchanged, conflicts, missing}` |
| `PATCH /reviews/{variant_id}` | `X-Reviewer-Id` | `VariantEditIn {body_md, reason}` | 200 `{variant_id (new), superseded_id, status}`; 409 not pending |
| `POST /admin/generation` | `X-Reviewer-Id` | `SyncGenerateIn {level, count}`, count at most 5 | 200 `GenerateOut`; 422 too many or nothing to do; 503 cap or failure |
| `POST /admin/generation-jobs` | `X-Reviewer-Id` | `JobIn {level, count 1 to 500}` | 202 `JobOut` with `status_url`; 422 nothing to generate |
| `GET /admin/generation-jobs/{job_id}` | `X-Reviewer-Id` | none | 200 `JobOut` (`results_url` when COMPLETED or PARTIAL); 404 |
| `GET /admin/generation-jobs/{job_id}/variants` | `X-Reviewer-Id` | `limit` | 200 list of `PendingReviewOut`; 404 |
| `GET /metrics` | `X-Reviewer-Id` | none | 200 snapshot plus `alerts` |
| `GET /health` | none | none | 200 liveness |

**Typed internal contracts:** `GeneratedLesson(body_md)` is what the LLM must return as JSON for a lesson. The sequencer reply has no named class: `validate_playlist` (`code/app/sequencer.py:28-47`) parses raw text of the form `{"lesson_ids": [...]}`. `CHECK_TOOL` takes no arguments. `ServeResult`, `SessionPick`, `GradeResult`, `Feedback` and `JobView` are the service outputs.

## 7. Data and memory

| Table | Key | Notes | Index |
|---|---|---|---|
| `learners` | `learner_id` | `level`, `display_name` (label only) | PK |
| `concepts` | `concept_id` | `position` | PK |
| `lessons` | `lesson_id` | `concept_id`, `title`, `objective`, global `position` | `position` |
| `lesson_variants` | `variant_id` | `(lesson_id, level, version)` unique; `status`; `body_md`; model name; tokens; `cost_paise`; `job_id` (nullable) | `(lesson_id, level, status)`, `job_id` |
| `progress_events` | `event_id` (UUID) | append-only; `learner_id`, `lesson_id`, `event_type`, `score` | `(learner_id, event_type)` |
| `review_decisions` | `decision_id` | audit row per decision, with `reviewer_id` and `reason` | `variant_id` |
| `llm_spend_daily` | `spend_date` | `spent_paise`, `reserved_paise` | PK |
| `quiz_questions` | `question_id` | `lesson_id`, `level`, `prompt`, `choices_json`, `answer` (server side only) | `(lesson_id, level)` |
| `generation_jobs` | `job_id` | `level`, `requested`, `accepted`; no status column | PK |
| `generation_batches` | `batch_id` | `job_id`, `lesson_ids` (comma list, at most 10), `status`, `attempts`, `last_error` | `job_id` |

- Lessons and variants are shared by all learners. There is no `user_id` on them.
- Progress is the only per-learner table. Every progress query filters on `learner_id` from the header.
- **Scale of progress (site figures):** 150 million lesson views a day, 3 progress events each, is 450 million events a day at about 120 bytes, or 54 GB a day raw. Two years raw is about 39 TB. The design keeps 90 days hot in a partitioned table and archives older partitions to cheap object storage (site: DynamoDB with TTL and Streams to S3 as Parquet). The reference build has only the table; the archive job is design only.
- **Not built, by design:** `skill_strength` (no skill model in our catalogue; scores live in events). Semantic de-duplication with pgvector (needs pgvector; design only, see the scope table).
- **Playlists (site figures):** 50 million learners with 30 ids each at about 36 bytes is 54 GB raw before Redis overhead. Playlists are kept only for recently active learners, with a TTL.

## 8. Security and isolation

- `learner_id` comes only from the `X-User-Id` header through `get_current_learner`. `ProgressIn` has `extra="forbid"`, so a body field called `learner_id` gives 422.
- The LLM never chooses ids, levels, costs or the question to grade. The sequencer may only order ids from the candidate list it was given, and the reply is checked. The feedback tool takes no arguments, so the model cannot choose which answer is graded.
- The learner's answer is data in the feedback prompt. The verdict does not depend on the model, so a prompt injection can change the words of the feedback line but not whether the answer counts. A line that would reveal the answer key is replaced by a fallback.
- Unapproved text is filtered in SQL (`status = 'approved'`), not only in the cache. A cache bug alone cannot leak a pending variant. Quizzes are served only for approved lessons.
- Reviewers and admins are an allow-list (`REVIEWER_IDS`) in this build, and this includes job control and `/metrics`. Replace with Entra ID app roles later.
- `GET /lessons` is public on purpose: content is not per-user and can move to a CDN later. Open question in section 12.
- Secrets are env names only (`.env.example`). `Settings` does not hold API keys, and its `repr` is safe to log.

## 9. Failure modes

| Failure | Handling | Test that proves it |
|---|---|---|
| Restart | Caches and playlists go cold; reads fall back to PostgreSQL; queued jobs in memory are lost, but batch rows remain `queued` and a restart can requeue them (open item 11). Stuck reservations count against today's cap, so the cap fails closed | Read statically. No test simulates a crash between reserve and settle |
| Stampede on a cold content key | Per-key lock: one DB load | `test_cache.py::test_stampede_single_load` |
| Stampede on a missing approved version | Pointer lock plus outcome cache: one generation per process (section 12, item 7) | `test_lessons_api.py::test_generation_stampede` |
| Generation keeps failing | Outcome cached 30 s as `unavailable`, so no retry storm on the LLM | Read statically; add a persistent-failure test in phase 5 |
| Bad LLM JSON | `ValidationError` (a `ValueError`); no row written; the spend is still settled | `test_generator.py::test_bad_json_writes_nothing_and_is_charged` |
| LLM timeout or provider down | Retry 3 times with backoff; breaker opens at 20% failures within 60 s (at least 5 calls); reroute to backup; if all fail, reservation settles at the worst case and the route returns 503 | `test_model_router.py::test_all_attempts_failing_reroutes_to_the_backup`, `test_every_provider_down_raises_all_providers_down`, `test_cost_cap.py::test_failed_call_settles_at_worst_case_and_releases_the_reservation`, `test_resilience.py::test_twenty_percent_failures_in_the_window_open_the_breaker` |
| Provider call that never answers | `asyncio.wait_for` with `llm_call_timeout_seconds` (30 s); the timeout is a transient failure | `test_gateway_faults.py::test_a_call_that_never_answers_times_out_and_counts_as_a_failure` (27 Nov) |
| Half-open probe cancelled (client gone, shutdown) | The probe slot is released on `CancelledError`, so the next caller may probe | `test_gateway_faults.py::test_a_cancelled_probe_frees_the_half_open_slot` (27 Nov) |
| Failures spread over time | Calls older than 60 s leave the window; 10% failures never open the breaker | `test_resilience.py::test_failures_older_than_the_window_do_not_count`, `test_ten_percent_failures_never_open_the_breaker` (27 Nov) |
| Open breaker | Calls skip the provider until the cooldown; one probe after 30 s | `test_resilience.py::test_half_open_lets_one_probe_through_then_closes_on_success`, `test_model_router.py::test_open_breaker_skips_the_provider_without_calling_it` |
| Non-transient error (bad request) | Raised, not retried, not rerouted; the provider counts as healthy | `test_model_router.py::test_non_transient_error_is_raised_and_not_rerouted` |
| Daily cap reached | `DailyCapExceeded` maps to 503 on misses and sync generation; approved reads unaffected; jobs mark the batch dead | `test_cost_cap.py::test_generation_is_blocked_before_any_llm_call`, `test_lessons_api.py::test_reads_return_503_when_the_cap_is_reached` |
| Retries overspend | The reservation covers every attempt; failed attempts are charged at the single-call estimate | `test_model_router.py::test_all_attempts_failing_reroutes_to_the_backup` (asserts `failed_attempts == 3`) |
| Double-click approve | Same decision returns `changed: false`; opposite decision gives 409 | `test_review.py::test_repeat_decision_is_idempotent` |
| Batch review with one conflict | Each variant commits alone; the rest still change | `test_review.py::test_batch_decision_reports_changed_unchanged_and_conflicts` |
| Edit of a decided variant | 409; the old text is kept, never edited in place | `test_review.py::test_detail_and_edit_create_a_new_pending_version` |
| Duplicate queue delivery | `claim_batch` is a conditional update; the second claim gets nothing | `test_jobs.py::test_duplicate_delivery_of_a_batch_does_nothing` |
| Retried batch after a crash | Lessons with an approved or pending variant are skipped; no second variant | `test_jobs.py::test_a_retried_batch_does_not_write_a_second_variant` |
| Poison batch | Requeued up to 3 attempts, then dead; the job is PARTIAL, not stuck | `test_jobs.py::test_poison_batch_is_retried_then_marked_dead_and_the_job_is_partial` |
| Two workers finish at once | No shared counter: each batch row is its own; status is a query | `test_jobs.py::test_job_status_is_derived_from_batch_counts` |
| Batch cancelled mid-run (`CancelledError`) | Batch goes back to `queued` and onto the queue, or to `dead` at the attempt cap (27 Nov) | `test_jobs_cancel.py::test_a_cancelled_batch_goes_back_to_the_queue` |
| Stuck `running` batch (worker process crashed mid-batch) | Not handled: the job stays PROCESSING until a lease sweeper exists | Untested (open item 11) |
| Same lesson served twice to one learner on two devices | Playlist pop is atomic under a lock | `test_playlist.py::test_concurrent_pops_never_return_the_same_lesson_twice` |
| Expired playlist after a level change | Playlists are keyed by level and expire as a whole | `test_playlist.py::test_an_expired_playlist_is_dropped_as_a_whole` |
| Invented or duplicate ids from the sequencer | Rejected by `validate_playlist`; rule-based order is used | `test_adaptive.py::test_validator_rejects_bad_replies`, `test_refill_falls_back_to_rules_when_the_reply_is_rejected` |
| Two refills for one learner | `RefillLocks` (in process; Redis `SET NX EX` form in ADR-006) | `test_playlist.py::test_refill_lock_allows_one_refill_per_learner_and_level`, `test_adaptive.py::test_a_refill_already_running_is_not_started_twice` |
| Cross-learner progress | Learner from header only; events filtered by `learner_id` | `test_progress_api.py::test_progress_is_isolated_between_learners` |
| Pending text served | SQL status filter; pointer only ever points at approved rows | `test_lessons_api.py::test_unapproved_variant_is_never_served` |
| Quiz answer key leaks | Quiz list has no answer field; the feedback line is replaced if it contains the key | `test_grading.py::test_quiz_list_has_no_answer_key`, `test_grading.py::test_a_line_that_reveals_the_answer_is_replaced` |
| Answer to another lesson's question | 404 | `test_grading.py::test_answer_to_a_question_from_another_lesson_is_404` |
| Feedback provider down | Fixed fallback line; the verdict still counts and is recorded | `test_grading.py::test_gateway_down_uses_the_fallback_line` |
| Load in flight during approval | Epoch check: a stale load is not stored | `test_cache.py::test_invalidation_during_a_load_is_not_stored` |
| Two replicas approve | Other replicas see the change within 300 s (pointer TTL) | Untested; accepted and documented (section 12, item 7) |
| Two replicas miss the same key | Each process has its own lock; the shared cap bounds spend; reviewers may see two pending variants | Untested (section 12, item 7) |
| Multi-process cost cap | `SELECT ... FOR UPDATE` on PostgreSQL gives cross-process correctness. SQLite tests are single-process | Untested on PostgreSQL |
| Error rate or cache collapse in production | `GET /metrics` alerts: 5xx over 1%, hit ratio under 95%, P99 over 500 ms | `test_metrics.py::test_each_threshold_fires_on_its_own_rule` (the rule, not the live system) |

## 10. Evaluation plan

**Offline pytest (in `code/tests/`, no network):** cache hit and miss; TTL expiry; cache stampede (20 requests, 1 load); generation stampede (20 requests, 1 LLM call); unapproved never served; progress isolation; cap blocks generation; cap resets by day; reservation held during the call and settled to actual; failed call settled at worst case; concurrent reserves do not overshoot; bad JSON charged and not stored; batch skips existing; review idempotency; batch and edit review; config fails fast; retries and breakers (closed, open, half-open, probe); reroute and open-breaker skip; job duplicate delivery, retry, poison and derived status; playlist atomic pop and expiry; sequencer checks; warm and cold session paths; background refill; grading without the answer key; feedback fallbacks; metrics thresholds.

**Live evals and load (not in this code):**

- Schema-valid generation rate on 50 objectives per level. Target at least 99%.
- Reviewer first-pass approval rate. Target at least 80%. Below that, rework the prompt before paying for more generation.
- Factual spot-check of 30 approved lessons against the source notes. Target zero critical errors.
- Sequencer quality: for 50 learners, does the LLM order beat the rule-based order on a human rubric? Decides whether LLM sequencing is worth its cost (open item 12).
- Load test on `GET /lessons` and `POST /me/lesson-sessions` in stages: 10K, 50K, 100K virtual users, then the site's peak of about 350,000 RPS across the whole API in a production-like staging cluster. Target P99 under 500 ms end to end (site) and p95 30 ms on a content-cache hit.
- Content-cache hit ratio from `container.lesson_service.contents.hit_ratio()` and `/metrics`, on staging. Target at least 95%.
- Chaos experiments (phase 12): kill an instance; add 200 ms latency to the provider; make the primary return 503 for 60 s; wipe the playlists; pause the job worker. Each has an expected result (PHASES.md, phase 12).
- Cost per approved variant, from `lesson_variants.cost_paise` divided by approved count.

## 11. Cost and latency budget

**Capacity at site scale (site figures, 27 Nov 2026)**

| Quantity | Working | Result |
|---|---|---|
| Learners | 50 million DAU | 50,000,000 |
| Lessons per learner per day | site | 3 |
| Questions per lesson | site | 10 |
| Questions per day | 50M x 3 x 10 | 1,500,000,000 |
| Questions per second | 1.5 billion / 86,400 | about 17,400 |
| API calls per question | site: GET question, POST answer, GET feedback | 3 |
| Average API RPS | 17,400 x 3 | about 52,000 |
| Peak RPS (x5, evening and time-zone overlap) | 52,000 x 5 | about 260,000 |
| Extra features | conversation practice +20%, real-time analytics +15% | x 1.35 |
| Peak RPS with extras | 260,000 x 1.35 | about 350,000 |
| Writes at peak (one call in three) | 260,000 / 3 | about 90,000 writes a second |

Note on our endpoints: our calls are per lesson for reads and per answer for grading, so a real learner makes fewer calls per question than the site's model of three. The site's three-per-question figure is kept as the sizing assumption, which is the conservative choice.

**Cache sizing at site scale**

- Content keys: 12,500 lessons (50 languages x 250, the upper bound) x 3 levels = 37,500 keys (**assumption**: CEFR's six levels would double this, open item 10).
- Misses per replica per day with TTL 3600 s: at most 24 per key, so 37,500 x 24 = 900,000 per replica per day.
- Lesson reads per day: 50M x 3 = 150,000,000.
- Hit ratio floor with R replicas: 1 - 900,000 R / 150,000,000 = 1 - 0.006 R. At least 95% needs R at most 8. A fleet sized for 350,000 RPS (for example 175 instances at 2,000 RPS each **(assumption)**) cannot keep 95% with in-process caches.
- **Finding:** at this scale the in-process content cache must become a shared cache (Redis) or sit behind a CDN. Content is immutable per version, so CDN caching keyed by version is safe. The reference build does not do this (ADR-004).
- Pointer loads: TTL 300 s gives 288 loads per key per replica per day. 37,500 x 288 x R is about 10.8 million x R a day. At R = 8 that is about 86 million a day, or about 1,000 a second on average, on primary-key reads.

**LLM cost per variant (all prices are assumptions; check the current list)**

- Prices (assumption): 9 paise per 1,000 input tokens; 44 paise per 1,000 output tokens. These match the `.env.example` defaults.
- Tokens (assumption): about 900 input and 600 output per variant. The 600 is the `MAX_OUTPUT_TOKENS` cap.
- Cost per generated variant: 900/1000 x 9 + 600/1000 x 44 = 8.1 + 26.4 = 34.5 paise. `cost_paise` rounds up, so the recorded cost is **35 paise, about 0.35 INR**.
- At 80% approval (assumption), cost per approved variant: 35 / 0.8 = 43.75 paise, about **0.44 INR**. That is under N4's 0.45 INR.
- One full catalogue pass at site scale: 37,500 approved variants / 0.8 = 46,875 generations x 35 paise = 1,640,625 paise, about **16,406 INR**. At the default 500 INR a day cap, that is 50,000 / 35 = 1,428 generations a day, so about **33 days**.
- Retries: each failed attempt is charged at the single-call estimate. The reservation covers all attempts, so the worst case is 3 attempts per provider.
- Not in INR: reviewer time. 37,500 variants x 3 minutes is 1,875 reviewer hours per catalogue version (site scale). Review, not the LLM, is the bottleneck.

**Scale path (27 Nov pass): what changes, and when**

| Step | Trigger | What changes | In the reference build |
|---|---|---|---|
| 1. One process | up to one replica, one database | in-process content cache and playlists, PostgreSQL, in-process job queue | Built |
| 2. Shared cache | more than one replica, or the hit ratio below 95% (the finding above) | Redis (or a CDN keyed by content version) for content and pointers; invalidation across replicas (section 12, item 7) | Not built (ADR-004) |
| 3. Playlists in Redis | per-learner playlists outgrow one process (about 54 GB raw at site scale) | Redis lists with `LPOP`, a one-day TTL for active learners, a sharded cluster | Not built (ADR-006) |
| 4. Real queue and leases | more than one worker host | SQS or similar for generation and refill queues; a lease on each batch so a crash requeues it (open item 11) | Not built: in-process queue; cancellation handled (27 Nov) |
| 5. Progress store | about 90,000 writes a second at peak | DynamoDB keyed by `user_id`, 90-day TTL, Streams to S3 Parquet (site design) | Not built: PostgreSQL |
| 6. Sequencing policy | refill volume above the budget below | Rule-based by default; LLM on a sampled share of refills; small model for all refills | Partly: both routes exist, sampling is not built |

**Sequencing cost at site scale (assumption-driven; this is the number that decides the design)**

- A refill fires when fewer than 5 lessons remain, and a refill adds 20 to 30. A learner who does 3 lessons a day refills about every 6 to 7 days, so about 50M / 6.7 = 7.5 million refills a day.
- One refill sends about 50 candidates (about 2,200 input tokens) and gets about 300 output tokens: 2.2 x 9 + 0.3 x 44 = 33 paise per refill.
- 7.5 million x 33 paise is about 2.5 million INR a day. That is far above the content budget, so **LLM sequencing cannot run for every refill at site scale**. Default to the rule-based order, and run the LLM on a sampled share of refills (open item 12), or use the small model (rule 1). The reference build exposes both: `LLM_SMALL_MODEL` and the `task="sequencing"` route.
- Sampled share (arithmetic on the same assumptions): at 10% of refills, 7.5 million x 0.10 x 33 paise is about 0.25 million INR a day; at 1%, about 25,000 INR a day. The sample rate is a learner decision, and the sequencer quality eval (section 10) decides whether the LLM order beats the rule order enough to pay for it.
- Prices are the same placeholders as the variant cost above (assumption; confirm before quoting).

**Latency budget (server-side, p95)**

| Path | Target | Where the time goes |
|---|---|---|
| `GET /lessons` hit | 30 ms | two dict lookups and JSON |
| `GET /lessons` miss | 60 ms | one pointer query, one body query |
| `POST /me/lesson-sessions`, warm | 50 ms | one playlist pop, one pointer read |
| `POST /me/lesson-sessions`, cold | 150 ms | one rule-based SQL query with NOT IN and random order |
| `POST /progress` | 100 ms | one insert and commit; refill is in the background |
| Quiz answer grading | 150 ms plus feedback | deterministic check and insert; feedback call has a 2 s target **(assumption)** |
| Generation (202 path) | no target; seconds | LLM call; the client polls or waits for review |

## 12. Open questions

**Decided 28 Nov: reference default; learner may change.**
- Breaker `min_calls=5` stays (item 9). Confirm it against real provider traffic before any change.
- Provider call timeout of 30 s stays (`LLM_CALL_TIMEOUT_SECONDS`).
- Sequencing sample rate: 10% of refills use the LLM order and 90% use the rule-based order (item 12). The rate is a config value to add when the sampler is wired; the sampler is not in the reference code yet.

1. Reviewer capacity: 1,875 hours per catalogue version at site scale. Move to sampled review after the first two weeks, or keep full review?
2. Erasure: how do we delete a learner's progress on request while keeping an append-only log? Crypto-shredding per learner is one option.
3. Next-lesson scan is capped at 20 candidates. Learners far behind need a precomputed queue per learner. Playlists now address this (section 9, F9); the rule-based fallback still scans 20.
4. Multiple replicas: move both caches and playlists to Redis, or use PostgreSQL `LISTEN/NOTIFY` for invalidation? Section 11 says Redis or a CDN is needed at site scale.
5. Should `GET /lessons` require a learner token to slow scraping of approved content? A CDN with version-keyed URLs would also slow it.
6. Prices: confirm the current provider price list before quoting any INR figure.
7. **Cross-replica limit (untested).** Single-flight, the outcome cache and the epoch check run inside one process. Across replicas, a pointer change reaches other replicas only when their 300 s TTL expires, so they can serve the previous approved version, or a stale 202, for up to 300 s. Two replicas that miss the same key at the same moment can each run one generation, so reviewers may see two pending variants for that key. The unique version key stops a duplicate version number, not a second paid call. The shared daily cap (PostgreSQL row lock) still bounds spend. There is no multi-process test. Fix options: shared invalidation (item 4) and a database claim row before each generation.
8. **What the hit ratio and the 30 ms target cover.** The 94.2% and 95% figures count content-cache lookups only. A read whose pointer has expired still reads PostgreSQL, and by the bound in section 11 that can be most reads at site scale. Measure it. Phase 12 must measure the pointer-miss path too and report both ratios.
9. **Breaker rate rule (closed 27 Nov).** The breaker now opens at 20% failures within a rolling 60 s window, once the window holds at least 5 calls. `min_calls` is our choice: the site does not give one. The site's "5 in a row" trigger is covered only when all 5 calls fail. Confirm `min_calls` against real provider traffic.
10. **CEFR levels.** The site uses six CEFR levels (A1 to C2). We use three. Decide the mapping before the catalogue is loaded, because each level doubles the content keys.
11. **Stuck batches (closed 28 Nov).** A cancelled batch is handed back to the queue (`jobs.py`, tested). A worker that dies mid-batch leaves a lease: `claim_batch` stamps `lease_expires_at` (`BATCH_LEASE_SECONDS` = 600 s), and `reap_expired` (`leases.py`) requeues the batch once the lease ends, or marks it dead after `MAX_BATCH_ATTEMPTS`. Tested with a fake clock in `tests/test_leases.py`. Open: a live batch that runs past its lease is handed out a second time; the `already_covered` check stops a second variant, but a second paid call can still happen. A lease renewal per lesson would close it.
12. **Sequencing budget (decided 28 Nov: 10% sampled LLM share, see the decision above).** Section 11 shows LLM ordering for every refill costs about 2.5 million INR a day at site scale. Measure with the sequencer quality eval in section 10 before the share changes.
13. **Grading open answers.** Free-text answers have no single key. The current check is exact after normalisation, so it is only right for multiple choice and fill-in-the-blank. A rubric-based LLM judge is needed for open answers, and then "100% exact" no longer holds.

## 13. Four senior interview questions

1. **Why a lock per key instead of one global lock or a queue?** Hint: a global lock serialises unrelated keys. A per-key lock keeps the catalogue parallel. Mention the growth of the lock map (bounded by keys) and the retry storm that the outcome cache prevents.
2. **Why put the version in the cache key instead of invalidating on edit?** Hint: an immutable version never needs invalidation. Only the pointer changes, and the epoch check stops an in-flight load from storing a stale pointer.
3. **How does the cost cap stay correct when a provider call times out after billing you, and then retries?** Hint: reserve the worst case for every attempt, settle to actual on success plus the single-call estimate for each failed attempt, and settle the full reservation on exception. Stuck reservations fail closed until the day rolls over.
4. **At 350,000 RPS, why can the LLM never sit on the live path, and what does the playlist change about that?** Hint: one call per request is impossible at this scale. The playlist moves the LLM to a background refill that runs about once a week per learner, and the request path does one atomic pop or one SQL query. Then ask what the sequencing budget in section 11 does to that answer.
