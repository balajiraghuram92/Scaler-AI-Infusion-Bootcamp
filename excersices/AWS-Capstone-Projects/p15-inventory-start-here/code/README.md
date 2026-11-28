# Inventory agent (p15): code

A chat assistant for stock questions. Gradio UI → FastAPI `POST /chat` → LangGraph agent with four tools → PostgreSQL. The model is Claude Haiku on Azure AI Foundry, called through `ChatAnthropic` with `temperature=0`. All data is fictional: three SKUs with the site's numbers.

**Status:** written, not run. Nothing here has been executed yet. Read `docs/DESIGN.md` before you read the code.

## Layout

```
code/
  app/
    api.py              FastAPI: GET /health, POST /chat, GET /inventory/{sku}, POST /inventory, API key check, catch-all 500
    ui.py               Gradio chat UI that calls POST /chat, and the Lookup SKU panel (GET /inventory/{sku})
    core/config.py      .env loading, Settings, require_env (fail fast)
    core/llminfo.py     get_llm(max_tokens), enquire_llm (ChatAnthropic on Azure AI Foundry, temperature 0)
    agent/reorder.py    reorder maths: point, decision, quantity, days (pure Python, Decimal)
    agent/tools.py      check_stock, low_stock_items, draft_reorder, calculate_reorder (plain functions, never raise)
    agent/graph.py      LangGraph agent loop, make_tools (four tools), six tool rounds, ask_agent
    db/models.py        products, stock_movements, chat_log (SQLAlchemy 2.0)
    db/session.py       PostgreSQL engine (TLS required: sslmode) and session factory
    db/repository.py    stock reads, chat log write, product upsert (protocol + SQL implementation)
    db/seed.py          loads tests/fixtures/inventory_seed.csv (admin URL: SEED_DATABASE_URL)
    db/retention.py     deletes chat_log rows older than 30 days (run under the retention role)
  scripts/
    least_privilege.sql   the inventory_app and inventory_retention roles and their grants
    seed_azure.sh         runs the seed against Azure with the admin URL from your shell
  tests/                offline tests (53 items); fixtures/inventory_seed.csv (three fictional SKUs)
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

Needs `DATABASE_URL` (with `?sslmode=require`), `INVENTORY_API_KEY`, the three `AZURE_` LLM variables, and `INVENTORY_API_URL` for the UI. The API does not create tables, so run the seed first, as the admin (`SEED_DATABASE_URL`, or `DATABASE_URL` if you use one login locally).

## Variable names (values go in .env or Key Vault, never here)

| Name | Used by | Purpose |
|---|---|---|
| `DATABASE_URL` | api | PostgreSQL URL with `?sslmode=require` (`inventory_app` role in Azure) |
| `SEED_DATABASE_URL` | seed (`app/db/seed.py`, `scripts/seed_azure.sh`) | Admin URL that creates the tables. Falls back to `DATABASE_URL` |
| `RETENTION_DATABASE_URL` | retention (`app/db/retention.py`) | URL for the `inventory_retention` role |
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
4. `pytest tests/test_config.py -q` gives 6 passed. The `get_llm` test reads `temperature`, `max_retries`, `default_request_timeout` and `anthropic_api_url` on `ChatAnthropic`. Confirm those field names on the installed version, and that `ChatAnthropic(...)` accepts the field-name keyword arguments.
5. `pytest tests/test_api.py tests/test_api_upsert.py tests/test_ui.py -q` gives 21 passed. `test_ui.py` needs Gradio installed (`requirements-ui.txt`).
6. `from langgraph.prebuilt import ToolNode` and `from langgraph.graph.message import add_messages` import on the installed version (`agent/graph.py`).
7. The `calculate_reorder` docstring is read by the model. The live eval's "no SKU" questions show whether it is picked.
8. `TEST_DATABASE_URL` set to a throwaway database whose URL has `?sslmode=require`: `pytest tests/test_seed.py -q` gives 4 passed (the database test runs only with the variable set), and `SKU001` shows 100 on hand after a second seed run.
9. `pytest tests/test_retention.py -q` gives 3 passed. The live delete is a separate check: run `python -m app.db.retention --days 30` as `inventory_retention`.
10. Roles (admin login): `psql "$DATABASE_ADMIN_URL" -v app_password=... -v retention_password=... -f scripts/least_privilege.sql`. Then connect as `inventory_app` and check that `INSERT INTO stock_movements` and `SELECT * FROM chat_log` both fail with "permission denied", and that `INSERT INTO chat_log` works.

## Closed in the 27 Nov open-items pass

Read statically and offline-tested, not run. Each line names the change and the test that would fail without it.

- **Least-privilege database role** (DESIGN section 8, open question 8): `scripts/least_privilege.sql` creates `inventory_app` (the API) and `inventory_retention`. `build_default_repo` no longer calls `create_all`. The seed takes `SEED_DATABASE_URL` (admin). Test: `test_api_upsert.py::test_the_app_never_creates_tables`.
- **`sslmode` enforced in code** (ADR-001): `db/session.py::make_engine` refuses a URL without `require`, `verify-ca` or `verify-full`. Tests: `test_config.py::test_engine_refuses_a_postgresql_url_without_tls` and `test_engine_accepts_a_postgresql_url_with_sslmode_require`.
- **ChatAnthropic field names**: `llminfo.py` passes `anthropic_api_key`, `anthropic_api_url`, `default_request_timeout`, `max_retries`, `temperature` and `max_tokens` by field name, not by alias. Test: `test_config.py::test_get_llm_is_deterministic_and_bounded`. Still to confirm on install (verify item 4).
- **Import check**: `from langgraph.prebuilt import ToolNode` and `from langgraph.graph.message import add_messages` are the current paths, and `CompiledStateGraph` is in `langgraph.graph.state`. No change was needed. Still to confirm on install (verify item 6).
- **Six-read step count**: `RECURSION_LIMIT = 13` allows agent, six tool rounds and one final agent step. A seventh tool round would be step 14. Test: `test_agent.py::test_a_model_that_always_calls_a_tool_hits_the_step_limit` (exactly six reads). Count confirmed by arithmetic, not by a run.
- **`chat_log` retention** (open question 10): `db/retention.py` deletes rows older than 30 days, under the `inventory_retention` role. Tests: `test_retention.py` (3 items). No schedule exists yet.
- **`POST /inventory`** (site upsert): `ProductIn` with no stock field, `SqlInventoryRepository.upsert_product`, route in `api.py`. Tests: `test_api_upsert.py` (5 items). ADR-002 amended.
- **Lookup SKU button** (site left panel): `ui.py::make_lookup` and a `gr.Blocks` layout in `build_ui`. Tests: two in `test_ui.py`.
- **Azure seeding** (open question 9): `scripts/seed_azure.sh`, which needs `SEED_DATABASE_URL` set in your shell.

## Closed in the 28 Nov build pass

- **Python health check** (DESIGN row 32): `scripts/healthcheck.py` probes `/health` with the standard library and exits 0 or 1 (`HEALTH_URL` or an argument sets the URL). Tests: `test_healthcheck.py` (4 items). No Dockerfile exists in this folder, so no HEALTHCHECK line was added.

## Open items (not closed by a static pass)

- Live runs, all unrun: the grants in `least_privilege.sql` (verify item 10), the Azure seed, a retention run, the Lookup button in a browser, and the live eval (DESIGN section 10).
- p17 scripts still write the admin URL into `database-url`. Point it at `inventory_app` (p17 is outside this folder).
- No schedule runs the retention job. Choose cron or a scheduled task.
- The Gradio screen itself is untested. `make_ask` and `make_lookup` are tested as plain functions.
- Private endpoint and the Azure-services firewall rule (DESIGN section 12, item 2) are still open. TLS is enforced, but the network path is public.
- Nothing has been run.

Test run 27 Nov: 52 passed, 1 skipped (test_seed DB test needs TEST_DATABASE_URL). Fixed collection error: added gradio>=5.0 to requirements.txt (installed 6.32.0). No other failures surfaced.

Test run 28 Nov: 57 passed, 1 skipped (the skip is the test_seed DB test that needs TEST_DATABASE_URL).
