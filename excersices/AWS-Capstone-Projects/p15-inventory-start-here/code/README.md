# Inventory agent (p15): code

A chat assistant for stock questions. Gradio UI → FastAPI `POST /chat` → LangGraph agent with four tools → PostgreSQL. The model is Claude Haiku on Azure AI Foundry, called through `ChatAnthropic` with `temperature=0`. All data is fictional: three SKUs with the site's numbers.

**Status:** written, not run. Nothing here has been executed yet. Read `docs/DESIGN.md` before you read the code.

## Layout

```
code/
  app/
    api.py              FastAPI: GET /health, POST /chat, GET /inventory/{sku}, API key check, catch-all 500
    ui.py               Gradio chat UI that calls POST /chat
    core/config.py      .env loading, Settings, require_env (fail fast)
    core/llminfo.py     get_llm(max_tokens), enquire_llm (ChatAnthropic on Azure AI Foundry, temperature 0)
    agent/reorder.py    reorder maths: point, decision, quantity, days (pure Python, Decimal)
    agent/tools.py      check_stock, low_stock_items, draft_reorder, calculate_reorder (plain functions, never raise)
    agent/graph.py      LangGraph agent loop, make_tools (four tools), six tool rounds, ask_agent
    db/models.py        products, stock_movements, chat_log (SQLAlchemy 2.0)
    db/session.py       PostgreSQL engine and session factory
    db/repository.py    stock reads and the chat log write (protocol + SQL implementation)
    db/seed.py          loads tests/fixtures/inventory_seed.csv
  tests/                offline tests (39 items); fixtures/inventory_seed.csv (three fictional SKUs)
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

The database seed test is skipped unless `TEST_DATABASE_URL` points to a throwaway PostgreSQL database whose name contains `test`. The UI test replaces `httpx.post`, so it needs no running API.

## Live run (local)

```bash
python -m app.db.seed                             # creates tables, loads three fictional SKUs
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

Built and pushed by the p17 scripts (`excersices/AWS-Capstone-Projects/p17-inventory-deploy-by-hand/code/deploy/05-build-and-push.sh`), with this `code/` folder as the build context. `.dockerignore` keeps `.env` and `tests/` out of the images. The seed CSV is under `tests/`, so seed from a checkout or pass the path explicitly.

## Data

Fictional only. `tests/fixtures/inventory_seed.csv` has three rows (SKU001 Widget A, SKU002 Widget B, SKU003 Gadget X). The numbers are the site's worked examples. Every name and supplier starts with "Fictional".

## Fix pass (27 Nov 2026, read statically, nothing run)

Scope from the site page is in `docs/DESIGN.md`. The changes, one line each:

- `agent/reorder.py` (new): reorder point, decision, quantity (rounded up) and days (half to even), in `Decimal`. Replaces the stored `reorder_point` and `order_quantity` columns (ADR-006).
- `db/models.py`: `products` stores `avg_daily_demand`, `lead_time_days` and `safety_stock`. New `chat_log` table.
- `db/repository.py`: `StockLevel` has the three demand fields. New `log_chat` (the only write).
- `db/seed.py`, `tests/fixtures/inventory_seed.csv`: three site SKUs replace the twelve `FX-` rows.
- `agent/tools.py`: check and draft use the maths. New `calculate_reorder` (numbers, no SKU). `reorder_now` replaces `below_reorder_point`.
- `agent/graph.py`: four tools. Six tool rounds (`MAX_TOOL_ROUNDS`, `RECURSION_LIMIT = 13`) replace the old recursion limit of 10.
- `core/llminfo.py`: `temperature=0`, timeout 45 s (was 30 s), two retries.
- `api.py`: `GET /inventory/{sku}` (key required, 404, 400, 503). Chat turns logged to `chat_log`. A catch-all handler returns a generic 500, so provider text never reaches the browser. The repository is built in the lifespan and stored on `app.state.repo`.
- `tests/conftest.py`, `tests/test_config.py`, `tests/test_seed.py`: app imports moved inside the functions, so each phase's tests collect on their own. `test_config.py` also checks temperature, retries and timeout.
- `tests/test_reorder.py` (new), `tests/test_ui.py` (new), `tests/test_api.py` (lookup, repeated send, failed log write, provider failure), `tests/test_agent.py` (calculator path, exactly six reads at the limit), `tests/test_tools.py` (site numbers, no write).
- `docs/`: DESIGN (scope table, deviations, D14 to D16), PHASES (rows and test counts), ADR-005 (Claude Haiku), ADR-006 (computed reorder maths), ADR-002 and ADR-004 amended.

## Verify on first install

Run these in order and record the result in your own notes. Each item is a claim this pass did not check by running code.

1. `pytest tests/test_config.py::test_load_settings_names_the_missing_variable -q` passes after `pip install -r requirements-dev.txt`.
2. `pytest tests/test_reorder.py tests/test_tools.py -q` gives 15 passed. The site numbers are the check.
3. `pytest tests/test_agent.py -q` gives 4 passed. The step-limit test asserts exactly six reads. If the count is off by one, check how LangGraph counts `recursion_limit` steps, and fix the constant, not the test.
4. `pytest tests/test_config.py -q` gives 4 passed. The `get_llm` test reads `temperature`, `max_retries` and `default_request_timeout` on `ChatAnthropic`. Confirm those attribute names on the installed version.
5. `pytest tests/test_api.py tests/test_ui.py -q` gives 14 passed. `test_ui.py` needs Gradio installed (`requirements-ui.txt`).
6. `from langgraph.prebuilt import ToolNode` and `from langgraph.graph.message import add_messages` import on the installed version (`agent/graph.py`).
7. The `calculate_reorder` docstring is read by the model. The live eval's "no SKU" questions show whether it is picked.
8. `TEST_DATABASE_URL` set to a throwaway database: `pytest tests/test_seed.py -q` gives 2 passed, and `SKU001` shows 100 on hand after a second seed run.

## Open items

- The app connects as the PostgreSQL admin login. No least-privilege role exists yet (DESIGN open question 8).
- No p17 script seeds the Azure database. A stock question returns "not found" until someone runs the seed (DESIGN open question 9).
- `sslmode` is a convention in the example URL, not enforced in code (ADR-001).
- No retention job for `chat_log` (DESIGN open question 10).
- Gradio has no offline test beyond `make_ask`, and the Lookup SKU button is not built (UI work).
- Nothing has been run.
