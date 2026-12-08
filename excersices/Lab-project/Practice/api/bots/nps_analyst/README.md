# P03: NPS Analyst (`bots.nps_analyst`)

Multi-agent NPS analyst for a fictional retail bank mounted directly inside the unified Help Bots platform (`excersices/Lab-project/Practice/`): three parallel analysts (`score_analyst`, `voice_of_customer`, `churn_risk`), deterministic `Decimal`/pandas calculations, `RED`/`AMBER`/`GREEN` alerts, label-aware deterministic `fact_check` retry loop, HITL approval with HMAC `payload_hash` verification, and per-user `BaseStore` follow-up Q&A.

**Database stack:** Strictly **PostgreSQL + `pgvector`** (`PostgresRunStore`, `PostgresSaver`, `PostgresStore`) for all persistent environments — zero SQLite, ChromaDB, or FAISS. Offline tests use pure-Python `InMemoryRunStore`, `MemorySaver`, and `InMemoryStore`.

## Offline Verification (No LLM, No Network, No Postgres)

From repo root:

```powershell
excersices\Lab-project\Practice\.venv\Scripts\python.exe -m pytest -v excersices/Lab-project/Practice/api/tests/nps_analyst
```

## Milestone Scripts (M0 & M1)

From `excersices/Lab-project/Practice/api/`:

```powershell
$env:NPS_SURVEY_PATH = "tests/nps_analyst/fixtures/nps_survey_fictional.csv"
..\..\.venv\Scripts\python.exe -m bots.nps_analyst.nps_by_hand
..\..\.venv\Scripts\python.exe -m bots.nps_analyst.try_tools
```

## CLI Runner (With `--trace`)

Requires provider credentials (`LLM_PROVIDER`, `AZURE_ANTHROPIC_*` or `OPENAI_*`) and PostgreSQL `DATABASE_URL` (`postgresql+psycopg://...`) plus optional `CHECKPOINTER=postgres` & `CHECKPOINT_URL` in your environment:

```powershell
..\..\.venv\Scripts\python.exe -m bots.nps_analyst.cli --trace --log-dir logs --survey path/to/nps_survey.csv
```

## HTTP Server & Shared Master UI

- **Shared Help Bots UI + FastAPI (`excersices/Lab-project/Practice/`):** `uvicorn main:app --reload` mounts `nps-analyst` at `/api/bots/nps-analyst/{chat,resume}` alongside `trip-buddy` in the single React UI (`app/src/config/bots.ts`).
- **Standalone debug factory:** `uvicorn bots.nps_analyst.main:create_app --factory --reload` exposes `GET /health`, `POST /nps/chat`, and `POST /nps/resume` (`X-User-Id`).
