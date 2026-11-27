# p14 Adaptive learning API (code)

FastAPI service for the adaptive learning design in `../docs/DESIGN.md`. Lessons are generated ahead of time, reviewed by a human, and served from a read-through cache. Progress is an append-only log. An LLM daily cap fails closed. Sessions come from per-learner playlists, the LLM runs only in the background, and grading is exact on the server.

**Status:** written but not run. Nothing in this folder has been executed yet. The tests are written to run offline.

## What it does

| Endpoint | Auth header | Notes |
|---|---|---|
| `GET /lessons/{lesson_id}?level=` | none | 200 approved body; 202 while in review; 503 when unavailable; 404 unknown lesson |
| `GET /me/next-lesson` | `X-User-Id` | first uncompleted lesson with approved content at the learner's level |
| `POST /me/lesson-sessions` | `X-User-Id` | 201; warm path pops the playlist, cold path runs one query; never calls the LLM |
| `POST /progress` | `X-User-Id` | append-only event; body has no `learner_id` field; `completed` schedules a refill |
| `GET /lessons/{id}/quiz` | `X-User-Id` | choices only, no answer field; lesson must be approved |
| `POST /lessons/{id}/quiz/{question_id}/answer` | `X-User-Id` | server-side grading; feedback from the LLM tool path, or a fallback line |
| `GET /reviews/pending` | `X-Reviewer-Id` | reviewer allow-list from `REVIEWER_IDS` |
| `GET /reviews/{variant_id}` | `X-Reviewer-Id` | detail of one variant, any status |
| `POST /reviews/{variant_id}` | `X-Reviewer-Id` | approve or reject; idempotent for the same decision |
| `POST /reviews/batch` | `X-Reviewer-Id` | up to 100 variants; reports changed, unchanged, conflicts, missing |
| `PATCH /reviews/{variant_id}` | `X-Reviewer-Id` | edit a pending variant; creates a new pending version |
| `POST /admin/generation` | `X-Reviewer-Id` | sync, at most `SYNC_GENERATION_MAX` (5) |
| `POST /admin/generation-jobs` | `X-Reviewer-Id` | 202 with `job_id`; poll the status URL |
| `GET /admin/generation-jobs/{job_id}` | `X-Reviewer-Id` | PENDING, PROCESSING, COMPLETED, PARTIAL or FAILED |
| `GET /admin/generation-jobs/{job_id}/variants` | `X-Reviewer-Id` | pending variants from that job |
| `GET /metrics` | `X-Reviewer-Id` | cache hit ratios, queue depth, breakers, spend, alerts |
| `GET /health` | none | liveness |

Batch pre-generation: `python -m app.batch --level beginner --limit 50` writes `pending_review` variants and stops when the daily cap is reached.

## Layout

```
app/
  main.py               app factory, routers, latency middleware, job worker in the lifespan
  config.py             Settings, load_settings (fail-fast ValueError, names the env variable)
  core/llminfo.py       get_llm(prefix=, model=) for primary, backup and small models; enquire_llm
  db.py, models.py      SQLAlchemy 2.0 engine and the core tables (incl. quiz_questions)
  models_jobs.py        generation_jobs and generation_batches
  domain.py             constants, batch states, LessonBrief, domain exceptions
  schemas.py            learner and LLM-output contracts
  schemas_admin.py      admin contracts: jobs, batch review, edit, sync generation
  cache.py              ReadThroughCache: TTL, per-key lock, epoch, counters
  cost_cap.py           DailyCostCap (reserve and settle), Decimal paise maths
  generator.py          VariantGenerator.generate (the one code path)
  batch.py              pre-generation CLI
  lesson_service.py     read-through logic, single-flight generation, next-lesson scan
  resilience.py         retry classification, backoff, CircuitBreaker
  llm_gateway.py        retries, breakers, reroutes; copies failed_attempts for the cap
  model_router.py       three task-tier rules and provider order
  counters.py           thread-safe named counters
  jobs.py               async generation: create, claim, run, drain, derived status
  job_queue.py          in-process queue of batch ids (stands in for SQS)
  repository.py         content reads and variant writes (approved filter in SQL)
  repository_admin.py   job rows, batch claims, pending lists, variant detail
  repository_learning.py  cold and refill pools, recent history, quiz items
  playlist.py           per-learner playlists: atomic pop, expiry; RefillLocks
  sequencer.py          sequencing prompt, validate_playlist, rule-based order
  adaptive.py           AdaptiveService: pick_session, refill, scan
  grading.py            deterministic check (normalise, is_correct)
  feedback.py           check_answer tool path, fallbacks, no answer leak
  quiz.py               grade_answer: verdict, feedback, progress event
  reviews.py            approve or reject, batch, edit into a new version
  progress.py           append-only progress writes
  metrics.py            latency window, snapshot, six alert rules
  container.py          builds the shared objects once
  deps.py               X-User-Id and X-Reviewer-Id dependencies
  routes_*.py           HTTP only
tests/
  conftest.py           fixtures; later-phase imports happen inside fixtures
  fakes.py              CountingFakeLLM, FailingLLM, ScriptedToolLLM (offline chat models)
  helpers.py            seed_catalogue, seed_quiz, generate_pending, publish
  fixtures/             FICTIONAL catalogue, learners and quiz items (JSON)
```

Modules stay under about 150 lines. One module is over: `app/repository_admin.py` (171 lines). Splitting its review views into their own module is a learner exercise (STAGES 7.1). The web screens are not part of this code and are not tested.

## Setup

1. Create a virtual environment with Python 3.11 or newer.
2. `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and fill in the names listed there. Never commit `.env`.

## Offline tests (no network, no real LLM)

Run from this folder: `pytest`. The fake chat models are `CountingFakeLLM` (counts calls), `FailingLLM` (raises a chosen error) and `ScriptedToolLLM` (plays back scripted messages and accepts `bind_tools`). The tests cover cache, stampedes, cap, bad output, review idempotency, batch and edit, retries and breakers, reroutes, jobs, playlists, sequencing, sessions, grading, feedback fallbacks and metrics.

The test settings use retry delay 0 and playlists of 1 to 3 lessons. Production defaults are 20 to 30.

## Live run (names only)

Set `DATABASE_URL` (PostgreSQL with `psycopg`), `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, and `REVIEWER_IDS`. Optional: `LLM_SMALL_MODEL`, and the `LLM_BACKUP_*` set. Start with `uvicorn app.main:app`. The first start creates tables with `create_all`. Use migrations before production. The job worker starts with the server.

## Known limits

- Caches, playlists, the job queue, the breakers and the single-flight locks are per process. Pointer changes take up to 300 s to reach other replicas.
- Cross-replica invalidation is untested. Two replicas that miss the same key can each generate once, so reviewers may see two pending variants. The shared daily cap still bounds spend. See `../docs/DESIGN.md` section 12, item 7.
- The threading lock in the cost cap covers one process. PostgreSQL row locks should cover several processes, but that is untested.
- A crash between reserve and settle is not tested. The stuck reservation counts against the day's cap, so the cap fails closed.
- A batch stuck in `running` after a worker process crashes stays there (DESIGN open item 11). A cancelled batch is handed back (27 Nov).
- The breaker opens at 20% failures within 60 s, with at least 5 calls in the window (`min_calls` is our choice). The window lives in process memory (27 Nov).
- Each provider call has a 30 s timeout (`LLM_CALL_TIMEOUT_SECONDS`). It is tested with a fake that never answers, not with a real provider (27 Nov).
- Quiz grading is exact after normalisation. It is only right for choice and fill-in-the-blank items.
- The `REVIEWER_IDS` allow-list stands in for admin roles, and it also guards `/metrics` and job control.
- The hit ratio counts content-cache lookups only. Pointer misses still query PostgreSQL. See DESIGN section 12, item 8.
- Prices in `.env.example` are assumptions. Check the provider's current price list.

## Reference code not written (design and phase rows only)

These need live infrastructure or a UI. Each has a row in `../docs/DESIGN.md` (scope table) and a phase in `../docs/PHASES.md`.

- Load test scripts (k6 or Locust) at 10K to site peak, and the chaos runs in PHASES phase 12.
- Redis playlists and Redis `SET NX EX` refill locks (ADR-004 and ADR-006 name the contracts).
- SQS queues, DynamoDB progress store, Kinesis Firehose, S3 data lake and the archive job.
- Nightly ingestion from staging to the bank.
- pgvector semantic de-duplication.
- Learning-quality metrics (completion, return rate, accuracy trend, rejection rate).
- Five-minute scan scheduler (the scan function exists in `adaptive.py`).
- Job duration metric.
- AI quality regression set, sequencer quality eval and schema-validity live eval.
- Dockerfile, deploy configuration and migrations.
- The learner app screens and the admin review portal.

## Verify on first install (when the learner runs it)

1. `pytest tests/test_config.py tests/test_models.py tests/test_cache.py` should pass before anything else (phases 0 to 2).
2. `pytest tests/test_generator.py tests/test_cost_cap.py` (phase 3), then `tests/test_review.py` (phase 4).
3. `pytest tests/test_lessons_api.py tests/test_app.py tests/test_progress_api.py` (phases 5 and 6).
4. `pytest tests/test_jobs.py tests/test_jobs_cancel.py` (phase 7), `tests/test_resilience.py tests/test_model_router.py tests/test_gateway_faults.py` (phase 8), `tests/test_playlist.py tests/test_adaptive.py tests/test_sessions_api.py` (phase 9), `tests/test_grading.py` (phase 10), `tests/test_metrics.py` (phase 11).
5. Watch for: `ImportError` from `langchain_core.language_models.fake_chat_models` (GenericFakeChatModel path), `ScriptedToolLLM` not returning from `bind_tools`, and SQLite `random()` ordering in `repository_learning.cold_candidates`.
6. Delete `app.db` or the SQLite test files after a model change: there are no migrations yet, so `create_all` does not add new columns to an existing table (for example `lesson_variants.job_id`).

## Fix pass (27 Nov 2026, static read and edits only; nothing run)

- Phase order: human review (phase 4) now precedes serving (phase 5). Serving tests approve through the review API. Tests import only their phase's modules; `conftest.py` imports the container and app inside fixtures.
- `batch.py`: `run_batch(sf, generator, level, limit)`; the container is built inside `main()`.
- `deps.py`: `Container` is a real import (FastAPI resolves annotations at import time); `learner_level` is imported inside `get_current_learner`.
- `config.py`: every positive check names its env variable; new settings for retries, breakers, jobs and playlists.
- `core/llminfo.py`: `get_llm(prefix=, model=)`; backup and small models.
- `generator.py`: `attempts` (worst case for the cap), `job_id`, and charging of `failed_attempts`.
- `lesson_service.py`: corrected module docstring (it said a rejected variant gives pending_review).
- `models.py`: `lesson_variants.job_id`, `quiz_questions`. `models_jobs.py` (new): generation jobs and batches.
- `repository.py`: `insert_pending_variant` takes `job_id`.
- New modules: `resilience.py`, `counters.py`, `llm_gateway.py`, `model_router.py`, `job_queue.py`, `jobs.py`, `repository_admin.py`, `repository_learning.py`, `playlist.py`, `sequencer.py`, `adaptive.py`, `grading.py`, `feedback.py`, `quiz.py`, `metrics.py`, `schemas_admin.py`, `routes_jobs.py`, `routes_sessions.py`, `routes_quiz.py`, `routes_metrics.py`.
- `reviews.py`: `decide_many` (one commit per variant), `edit_variant` (new pending version; old one rejected with an audit row).
- `routes_review.py`: `/batch`, `GET /{id}`, `PATCH /{id}`; route order documented.
- `routes_learning.py`: `completed` schedules a refill as a background task.
- `main.py`: latency and 5xx middleware; job worker started by the lifespan when the app builds its own container.
- `container.py`: gateway with primary, small and backup providers; the cap reserves for every attempt.
- Tests: `test_models.py` (moved seed test, phase 1); `test_generator.py` batch test now uses `sf`; `test_cost_cap.py` 503 test moved to `test_lessons_api.py`; `test_review.py` uses `generate_pending` and covers batch and edit; new `test_jobs.py`, `test_resilience.py`, `test_model_router.py`, `test_playlist.py`, `test_adaptive.py`, `test_sessions_api.py`, `test_grading.py`, `test_metrics.py`.
- `fakes.py`: `FailingLLM`, `ScriptedToolLLM`. `helpers.py`: `seed_quiz`, `generate_pending`. `conftest.py`: lazy imports; retry delay 0 and small playlists in test settings.
- Fixtures: `tests/fixtures/quiz.json` (fictional).
- `.env.example`: new names for the small model, backup, retries, breaker, jobs and playlists.
- Docs: `DESIGN.md` (scope table, site scale restored, sequencing cost, new sections), `PHASES.md` (reordered, phases 7 to 13), ADR-004 (stack swaps), ADR-005 (retries, breakers, charging), ADR-006 (playlists and grading).

## Closed in the 27 Nov open-items pass

Static edits and tests written. Nothing was run.

- Stuck `running` batch on cancellation: `jobs.py` `run_claimed` now hands a cancelled batch back to `queued` (and the queue), or marks it `dead` at the attempt cap, before the cancellation continues. Test: `tests/test_jobs_cancel.py`.
- Half-open probe on cancellation: `llm_gateway.py` calls `CircuitBreaker.release_probe()` on `CancelledError`, so the next caller may probe. Test: `tests/test_gateway_faults.py::test_a_cancelled_probe_frees_the_half_open_slot`.
- Per-call provider timeout: `llm_gateway.py` wraps each `ainvoke` in `asyncio.wait_for(..., call_timeout_s)`; `is_transient` counts `asyncio.TimeoutError`. Config `LLM_CALL_TIMEOUT_SECONDS` (30). Test: `test_a_call_that_never_answers_times_out_and_counts_as_a_failure`.
- Breaker rule changed to the site's 20% in 60 s: `resilience.py` `CircuitBreaker(failure_rate, window_seconds, min_calls, cooldown_seconds)`; config `BREAKER_FAILURE_RATE`, `BREAKER_WINDOW_SECONDS`, `BREAKER_MIN_CALLS` replace `BREAKER_FAILURE_THRESHOLD`. Tests: `tests/test_resilience.py` (five in a row, 20% opens, 10% does not, old failures leave the window).
- Scale path and sequencing cost: DESIGN section 11 has a six-step scale path table and the sampled-share arithmetic (10% of refills is about 0.25 million INR a day; 1% about 25,000 INR a day, on the same placeholder prices).
- `.env.example` names updated to the new breaker and timeout variables.

**Still open after this pass:** a crashed worker leaves a batch `running` (lease and sweeper, DESIGN open item 11); `min_calls` and the timeout value are our choices to confirm against real traffic; the sequencing sample rate is a learner decision (DESIGN open item 12); a cancelled non-probe call in half-open can clear a real probe's flag (rare, noted in `release_probe`); nothing has been run.

## Review pass (26 Nov 2026, static read only; nothing run)

- DESIGN section 12: items 7 (cross-replica limit) and 8 (what the hit ratio covers) added.
- `app/cache.py`, `app/lesson_service.py`, `app/cost_cap.py`: comments say the locks and single-flight are per process.
- DESIGN section 11: prices marked as assumptions; cost per approved variant 0.44 INR; daily cap about 1,430 generations.
- `tests/test_cost_cap.py`: concurrent reserves, reservation held during the call, failed call settled at worst case.
- `tests/test_lessons_api.py`: stampede asserts 1 outcome miss and 19 hits.
- `tests/test_app.py`: `/health` returns 200.

Open issues carried forward: cross-replica invalidation and duplicate generation (untested); pointer-miss path not in the hit ratio; crash between reserve and settle (untested); prices are assumptions.

Test run 27 Nov: 110 passed. Fixed 4 failures: 2 test bugs (warm-path test pushed the playlist under "asha" not the X-User-Id "learner-asha", and its cold-path check raced the background refill, now checked with learner-ravi; quiz test asserted "5/6" absent though it is a choice, now asserts it appears once; duplicate-delivery test queued only one message, now queues the duplicate) and 1 code gap (variant list lacked "status": added to PendingReviewOut, default pending_review).

## Closed in the 28 Nov build pass

Written and run offline: `python -m pytest -q` in `code/` (114 passed; 110 before this pass).

- Worker lease: `claim_batch` stamps `lease_expires_at` (`BATCH_LEASE_SECONDS` = 600 in `domain.py`). `reclaim_expired` and `reap_expired` in the new `app/leases.py` requeue a batch whose lease ran out, or mark it dead after `MAX_BATCH_ATTEMPTS`. `JobService` takes `clock` and `lease_seconds`; `drain` sweeps first. Tests: `tests/test_leases.py` (fake clock; a crashed worker returns the batch at the lease end, a live lease is never reclaimed, a batch that keeps dying goes dead, a finished batch is never swept).
- Module moves to keep files under about 150 lines: batch claims and finishes moved from `repository_admin.py` to `leases.py`; `JobView` and `job_status` moved from `jobs.py` to `job_status.py`. Imports unchanged for callers that use `app.jobs.job_status`.
- DESIGN section 12: "Decided 28 Nov" block (breaker `min_calls=5`, 30 s provider timeout, sequencing sample rate 10%); item 11 closed for dead workers.

**Still open after this pass:** the sequencing sampler (10%) is decided but not wired in `sequencer.py`; a live batch that runs past its lease is handed out twice (renew the lease per lesson to fix); two real worker processes are untested; prices and `min_calls` still need real traffic.
