# p14 Adaptive learning app: phases

| Phase | Build | Done when (testable) | Concepts | Time |
|---|---|---|---|---|
| 0. Scaffold and config (extra) | FastAPI app factory, `config.py` with fail-fast `ValueError`, `llminfo.get_llm`, empty tables | `pytest tests/test_config.py` passes. `load_settings({})` raises `ValueError` naming `DATABASE_URL`. `GET /health` returns 200 | fail-fast config, env names, app factory | 0.5 day |
| 1. Data model and catalogue (extra) | SQLAlchemy 2.0 models for the 7 tables; fixture seed for concepts, lessons, learners | `build_container` creates tables on SQLite. Seed loads 3 lessons and 2 learners. A unique key blocks a duplicate `(lesson_id, level, version)` (`test_generator.py::test_seed_and_unique_version_key`) | `Mapped`, unique constraints, indexes, sync engine vs async | 1 day |
| 2. Read-through cache (extra) | `ReadThroughCache` with TTL, per-key lock, epoch check, counters | `test_cache.py`: hit and miss, TTL expiry, failed load not cached, stampede of 20 gives 1 load | single-flight, `asyncio.Lock`, epoch to avoid stale stores | 1 day |
| 3. Serve approved content (core) | `GET /lessons/{id}` with pointer and content caches; 200, 202, 503 mapping | `test_lessons_api.py::test_unapproved_variant_is_never_served` passes; 200 only after approval | SQL status filter, cache invalidation on decision | 1 day |
| 4. Generation with cost cap (core) | `VariantGenerator.generate` with `enquire_llm`; `DailyCostCap` reserve and settle; `batch.py` | `test_cost_cap.py` and `test_generator.py` pass. Bad JSON writes no row but is charged. A stampede of 20 causes 1 LLM call (`test_lessons_api.py::test_generation_stampede`). A failed call settles at worst case (`test_cost_cap.py`) | reserve and settle, `Decimal` and paise, JSON into Pydantic | 1.5 days |
| 5. Learner APIs (core) | `GET /me/next-lesson` and `POST /progress`, both from `X-User-Id` | `test_progress_api.py` passes: isolation, header required (422), body `learner_id` rejected (422), unknown learner (401) | append-only log, `NOT IN` subquery, dependency injection | 1 day |
| 6. Human review (core) | `GET /reviews/pending`, `POST /reviews/{id}`, reviewer allow-list | `test_review.py` passes: 403 for non-reviewer, idempotent repeat, 409 on conflict, 404 unknown | state machine, idempotency, audit rows | 0.5 day |
| 7. Load and cache evidence (extra) | Locust or k6 script for `GET /lessons` at 350 QPS (347 peak, rounded up); cache counters exposed at `/health` | Staging report shows p95 under 30 ms on hits, content-cache hit ratio at least 95%, and the pointer-miss path measured too (DESIGN section 12, item 8). Live, not offline | load testing, hit ratio as a metric | 1 day |
| 8. Live evals and reviewer loop (extra) | 50-objective schema-valid run per level; first-pass approval rate; factual spot-check of 30 lessons | Schema-valid at least 99%; first-pass approval at least 80%, or prompt reworked before more spend | LLM-as-judge vs human review, eval sets | 1.5 days |
| 9. Ship and retro | Dockerfile, `.env` names in deploy config, ADR review, retro with measured numbers | Deployed behind a health check. Retro records measured p95, hit ratio and cost per approved variant | container hosting, cost per approved output, retro | 1 day |

**Notes**

- Phases 0 to 6 are the core build. Phases marked (extra) are not in the Trip Buddy build.
- Every phase ends with an offline test (phases 0 to 6) or a named live check (7 and 8).
- Failure-mode tests added by phase: phase 2 (stampede), phase 3 (unapproved never served), phase 4 (cap blocks, bad JSON charged), phase 5 (progress isolation), phase 6 (double-click idempotency).
