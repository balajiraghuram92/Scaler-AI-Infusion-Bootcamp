# p14 Adaptive learning API (code)

FastAPI service for the adaptive learning design in `../docs/DESIGN.md`. Lessons are generated ahead of time, reviewed by a human, and served from a read-through cache. Progress is an append-only log. An LLM daily cap fails closed.

**Status:** written but not run. Nothing in this folder has been executed yet. The tests are written to run offline.

## What it does

| Endpoint | Auth header | Notes |
|---|---|---|
| `GET /lessons/{lesson_id}?level=` | none | 200 approved body; 202 while in review; 503 when unavailable; 404 unknown lesson |
| `GET /me/next-lesson` | `X-User-Id` | first uncompleted lesson with approved content at the learner's level |
| `POST /progress` | `X-User-Id` | append-only event; body has no `learner_id` field |
| `GET /reviews/pending` | `X-Reviewer-Id` | reviewer allow-list from `REVIEWER_IDS` |
| `POST /reviews/{variant_id}` | `X-Reviewer-Id` | approve or reject; idempotent for the same decision |
| `GET /health` | none | liveness |

Batch pre-generation: `python -m app.batch --level beginner --limit 50` writes `pending_review` variants and stops when the daily cap is reached.

## Layout

```
app/
  main.py             FastAPI app factory and routers
  config.py           Settings, load_settings (fail-fast ValueError)
  core/llminfo.py     get_llm (Anthropic or OpenAI-compatible), enquire_llm
  db.py, models.py    SQLAlchemy 2.0 engine and 7 tables
  schemas.py          Pydantic request, response and LLM-output models
  cache.py            ReadThroughCache: TTL, per-key lock, epoch, counters
  cost_cap.py         DailyCostCap (reserve and settle), Decimal paise maths
  generator.py        VariantGenerator.generate (the one code path the tests call)
  lesson_service.py   read-through logic, single-flight generation, next lesson
  repository.py       sync DB reads and variant writes
  progress.py         append-only progress writes
  reviews.py          approve or reject with an audit row
  container.py        builds the shared objects once
  deps.py             X-User-Id and X-Reviewer-Id dependencies
  routes_*.py         HTTP only
  batch.py            pre-generation job (CLI)
tests/
  conftest.py         builds a SQLite container, seeds fixtures, ASGI client
  fakes.py            CountingFakeLLM (offline chat model)
  helpers.py          publish() approves one variant through the API
  fixtures/           FICTIONAL catalogue and learners (JSON)
```

Modules stay under about 150 lines. The web screens are not part of this code and are not tested.

## Setup

1. Create a virtual environment with Python 3.11 or newer.
2. `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and fill in the names listed there. Never commit `.env`.

## Offline tests (no network, no real LLM)

Run from this folder: `pytest`. The fake chat model is `CountingFakeLLM`, a subclass of `FakeListChatModel` that counts calls. The tests cover cache hit and miss, the stampede cases, the unapproved-never-served rule, progress isolation, the cost cap, bad LLM output, review idempotency and config failures.

## Live run (names only)

Set `DATABASE_URL` (PostgreSQL with `psycopg`), `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, and `REVIEWER_IDS`. Start with `uvicorn app.main:app`. The first start creates tables with `create_all`. Use migrations before production.

## Known limits

- Caches, single-flight locks and the outcome cache are per process. Pointer changes take up to 300 s to reach other replicas.
- Cross-replica invalidation is untested. Two replicas that miss the same key can each generate once, so reviewers may see two pending variants. The shared daily cap still bounds spend. See `../docs/DESIGN.md` section 12, item 7.
- The threading lock in the cost cap covers one process. PostgreSQL row locks should cover several processes, but that is untested.
- A crash between reserve and settle is not tested. The stuck reservation counts against the day's cap, so the cap fails closed.
- The hit ratio counts content-cache lookups only. Pointer misses still query PostgreSQL. See `../docs/DESIGN.md` section 12, item 8.
- The next-lesson scan looks at 20 candidates only.
- Prices in `.env.example` are assumptions. Check the provider's current price list.

## Review pass (26 Nov 2026, static read only; nothing run)

- DESIGN section 12: items 7 (cross-replica limit) and 8 (what the 94.2% and 30 ms figures cover) added.
- `app/cache.py`, `app/lesson_service.py`, `app/cost_cap.py`: comments say the locks and single-flight are per process, matching this README and DESIGN section 12.
- DESIGN section 11: prices marked as assumptions; 0.35 / 0.8 corrected to 0.44 INR per approved variant (was 0.43); daily cap now about 1,430 generations (was 1,450), because the code records 35 paise per call; hit-ratio assumptions stated.
- DESIGN sections 6, 9 and 10: test names corrected (503 cap test is in `test_cost_cap.py`; epoch test named; 404 for unknown review variant added).
- `docs/PHASES.md`: test names added to phases 1, 4 and 7.
- `docs/adr/ADR-001` and `ADR-002`: single-flight is per process.
- `tests/test_cost_cap.py`: added concurrent reserves, reservation held during the call with settle to actual, and failed call settled at worst case.
- `tests/test_lessons_api.py`: stampede also asserts 1 outcome miss and 19 hits; the 0.05 s fake delay keeps the first call in flight.
- `tests/test_generator.py`: seed counts and unique version key.
- `tests/test_app.py` (new): `/health` returns 200.

Open issues: cross-replica invalidation and duplicate generation (untested); pointer-miss path not in the hit ratio; crash between reserve and settle (untested); stampede overlap is made likely by the delay but not asserted directly; prices are assumptions.
