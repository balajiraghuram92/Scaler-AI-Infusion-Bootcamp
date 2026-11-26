# Inventory agent (p15): code

A chat assistant for stock questions. Gradio UI → FastAPI `POST /chat` → LangGraph agent with three read-only tools → PostgreSQL. The model is Claude Haiku on Azure AI Foundry, called through `ChatAnthropic`. All data is fictional.

**Status:** written, not run. Nothing here has been executed yet. Read `docs/DESIGN.md` before you read the code.

## Layout

```
code/
  app/
    api.py            FastAPI: GET /health, POST /chat, API key check
    ui.py             Gradio chat UI that calls POST /chat
    core/config.py    .env loading, Settings, require_env (fail fast)
    core/llminfo.py   get_llm(max_tokens), enquire_llm (ChatAnthropic on Azure AI Foundry)
    agent/tools.py    check_stock, low_stock_items, draft_reorder (plain functions, never raise)
    agent/graph.py    LangGraph agent loop, make_tools, ask_agent
    db/models.py      products and stock_movements (SQLAlchemy 2.0)
    db/session.py     PostgreSQL engine and session factory
    db/repository.py  read repository (protocol + SQL implementation)
    db/seed.py        loads tests/fixtures/inventory_seed.csv
  tests/              offline tests; fixtures/inventory_seed.csv (12 fictional rows)
  requirements.txt        runtime: API, agent, database
  requirements-ui.txt     runtime: Gradio UI only
  requirements-dev.txt    everything plus pytest
  pytest.ini  .env.example  .dockerignore
```

## Setup

```bash
cd code
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env               # then fill in the values yourself; never commit .env
```

## Offline tests (no network, no LLM calls)

```bash
pytest
```

The database seed test is skipped unless `TEST_DATABASE_URL` points to a throwaway PostgreSQL database whose name contains `test`.

## Live run (local)

```bash
python -m app.db.seed                             # creates tables, loads 12 fictional products
uvicorn app.api:create_app --factory --port 8000  # API
python -m app.ui                                  # UI on http://localhost:7860
```

Needs `DATABASE_URL`, `INVENTORY_API_KEY`, the three `AZURE_` LLM variables, and `INVENTORY_API_URL` for the UI.

## Variable names (values go in .env or Key Vault, never here)

| Name | Used by | Purpose |
|---|---|---|
| `DATABASE_URL` | api, seed | PostgreSQL URL (`postgresql+psycopg://...`) |
| `INVENTORY_API_KEY` | api, ui | Shared key sent in `X-API-Key` |
| `AZURE_HAIKU_ENDPOINT` | llminfo | Azure AI Foundry endpoint for Claude Haiku |
| `AZURE_HAIKU_MODEL_NAME` | llminfo | Model deployment name |
| `AZURE_API_KEY` | llminfo | Key for the Foundry endpoint |
| `INVENTORY_API_URL` | ui | Base URL of the API |
| `TEST_DATABASE_URL` | tests (optional) | Throwaway PostgreSQL database for the seed test |
| `PORT` | ui (optional) | UI port, default 7860 |

## Container images

Built and pushed by the p17 scripts (`excersices/AWS-Capstone-Projects/p17-inventory-deploy-by-hand/code/deploy/05-build-and-push.sh`), with this `code/` folder as the build context. `.dockerignore` keeps `.env` and `tests/` out of the images.

## Data

Fictional only. `tests/fixtures/inventory_seed.csv` has 12 rows, and every product name and supplier starts with "Fictional".

## Review pass (26 Nov 2026, read statically, nothing run)

- Added `tests/test_config.py` (3 tests) and `tests/test_api.py` (5 tests), and one agent test (`test_a_model_that_always_calls_a_tool_hits_the_step_limit`). DESIGN section 9 and PHASES.md cited these tests before they existed.
- Added `docs/adr/ADR-004-shared-api-key-header.md`. The `X-API-Key` decision was in DESIGN D8 with no ADR.
- ADR-001: `sslmode=require` is a convention in the example URL and the p17 secret. `make_engine` checks only the scheme.
- DESIGN: N1 and section 11 call counts corrected. Section 8 notes that the app uses the PostgreSQL admin login. Open questions 8 (app role) and 9 (seed in Azure) added.
- Open: the app connects as the admin login; no script seeds Azure; `sslmode` is not enforced in code; nothing has been run.

