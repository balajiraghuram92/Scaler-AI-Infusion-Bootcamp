# P03: NPS Analyst in a Box

Multi-agent NPS analyst for a fictional retail bank: three parallel analysts (`score_analyst`, `voice_of_customer`, `churn_risk`), deterministic `Decimal`/pandas calculations, `RED`/`AMBER`/`GREEN` alerts, label-aware deterministic `fact_check` retry loop, and human-in-the-loop (HITL) approval with HMAC `payload_hash` verification.

**Database stack:** Strictly **PostgreSQL + `pgvector`** (`PostgresRunStore`, `PostgresSaver`, `PostgresStore`) for all persistent environments — zero SQLite, ChromaDB, or FAISS. Offline tests use pure-Python `InMemoryRunStore`, `MemorySaver`, and `InMemoryStore`.

## Offline Verification (No LLM, No Network, No Postgres)

From repo root using the shared venv:

```powershell
cd excersices/Capstone-Practice/p03-nps-analyst
..\..\Lab-project\Practice\.venv\Scripts\python.exe -m pytest -v tests/
```

## Milestone Scripts (M0 & M1)

```powershell
$env:NPS_SURVEY_PATH = "tests/fixtures/nps_survey_fictional.csv"
..\..\Lab-project\Practice\.venv\Scripts\python.exe nps_by_hand.py
..\..\Lab-project\Practice\.venv\Scripts\python.exe try_tools.py
```

## CLI Runner (With `--trace`)

Requires provider credentials (`LLM_PROVIDER`, `AZURE_ANTHROPIC_*` or `OPENAI_*`) and PostgreSQL `DATABASE_URL` (`postgresql+psycopg://...`) plus optional `CHECKPOINTER=postgres` & `CHECKPOINT_URL` in your environment:

```powershell
..\..\Lab-project\Practice\.venv\Scripts\python.exe -m app.cli --trace --log-dir logs --survey path/to/nps_survey.csv
```

## Standalone HTTP Server & Shared Master UI

- **Standalone FastAPI:** `uvicorn app.main:create_app --factory --reload` exposes `GET /health`, `POST /nps/chat`, and `POST /nps/resume` (requires `X-User-Id`).
- **Mounted Help Bots Master UI (`excersices/Lab-project/Practice/`):** P3 is also mounted directly as `nps-analyst` in the single Help Bots React UI (`app/src/config/bots.ts`) and shared FastAPI backend (`api/bots/nps_analyst/router.py` via `core/streaming.py` + `core/bot_router.py`).
