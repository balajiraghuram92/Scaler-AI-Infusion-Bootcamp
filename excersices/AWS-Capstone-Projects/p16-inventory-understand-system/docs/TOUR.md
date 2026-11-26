# p16 tour: every file, then one request end to end

Paths start from this `docs/` folder. The app lives in p15 and is referenced here, not copied. Read the p15 design first: [`../../p15-inventory-start-here/docs/DESIGN.md`](../../p15-inventory-start-here/docs/DESIGN.md).

## Part 1: one line per file in the p15 app

| File | Its job |
|---|---|
| [`app/__init__.py`](../../p15-inventory-start-here/code/app/__init__.py) | Package marker with a one-line docstring |
| [`app/api.py`](../../p15-inventory-start-here/code/app/api.py) | FastAPI app: `GET /health`, `POST /chat`, the API key check, and building the agent at startup |
| [`app/ui.py`](../../p15-inventory-start-here/code/app/ui.py) | Gradio chat window that sends each message to `/chat` and shows the reply |
| [`app/core/__init__.py`](../../p15-inventory-start-here/code/app/core/__init__.py) | Package marker |
| [`app/core/config.py`](../../p15-inventory-start-here/code/app/core/config.py) | Loads `.env`, reads required variables, and raises if one is missing |
| [`app/core/llminfo.py`](../../p15-inventory-start-here/code/app/core/llminfo.py) | `get_llm` builds the Claude Haiku chat model on Azure AI Foundry; `enquire_llm` makes one call |
| [`app/agent/__init__.py`](../../p15-inventory-start-here/code/app/agent/__init__.py) | Package marker |
| [`app/agent/tools.py`](../../p15-inventory-start-here/code/app/agent/tools.py) | The three inventory tools as plain functions that return dicts and never raise |
| [`app/agent/graph.py`](../../p15-inventory-start-here/code/app/agent/graph.py) | The LangGraph loop (agent node and tools node), the tool wrappers, and `ask_agent` |
| [`app/db/__init__.py`](../../p15-inventory-start-here/code/app/db/__init__.py) | Package marker |
| [`app/db/models.py`](../../p15-inventory-start-here/code/app/db/models.py) | SQLAlchemy tables: `products` and the `stock_movements` ledger |
| [`app/db/session.py`](../../p15-inventory-start-here/code/app/db/session.py) | Creates the PostgreSQL engine and session factory, and refuses non-PostgreSQL URLs |
| [`app/db/repository.py`](../../p15-inventory-start-here/code/app/db/repository.py) | Reads stock levels: one SQL query that sums movements per SKU |
| [`app/db/seed.py`](../../p15-inventory-start-here/code/app/db/seed.py) | Validates the fixture CSV and loads it into PostgreSQL, safely re-runnable |

### Part 1b: files at the root of p15's code folder

Review pass: these were missing from Part 1. Each file is listed once.

| File | Its job |
|---|---|
| [`README.md`](../../p15-inventory-start-here/code/README.md) | Setup, the offline test command, the live run, and the variable names |
| [`requirements.txt`](../../p15-inventory-start-here/code/requirements.txt) | Runtime packages for the API image: FastAPI, SQLAlchemy, LangGraph and the rest |
| [`requirements-ui.txt`](../../p15-inventory-start-here/code/requirements-ui.txt) | Runtime packages for the chat UI image only: Gradio and httpx |
| [`requirements-dev.txt`](../../p15-inventory-start-here/code/requirements-dev.txt) | The two runtime files plus pytest |
| [`pytest.ini`](../../p15-inventory-start-here/code/pytest.ini) | Sets the import root to `code/` and the test folder to `tests/` |
| [`.env.example`](../../p15-inventory-start-here/code/.env.example) | Variable names with empty values. Never a secret |
| [`.dockerignore`](../../p15-inventory-start-here/code/.dockerignore) | Keeps `.env`, `tests/` and caches out of the images |

Tests and fixtures in p15 (`code/tests/`) and the deploy scripts (p17) are not part of the tour.

## Part 2: one request, end to end

The message is "Which items are low?". Each step names the file that does the work.

1. **Browser to Gradio.** The staff member types in the chat box. Gradio calls `ask(message, history)` in [`ui.py`](../../p15-inventory-start-here/code/app/ui.py).
2. **Gradio to FastAPI.** `ask` sends `POST /chat` with the JSON body `{"message": ...}` and the header `X-API-Key`, using `httpx` with a 60 s timeout.
3. **Auth.** [`api.py`](../../p15-inventory-start-here/code/app/api.py) runs `require_api_key`. It compares the header with the stored key using `hmac.compare_digest`. A wrong key stops here with 401.
4. **Validate and start the agent.** `chat` checks the body with `ChatIn` (1 to 1000 characters) and calls `ask_agent` in [`graph.py`](../../p15-inventory-start-here/code/app/agent/graph.py). The agent was built at startup, so this step does no setup work.
5. **Agent node.** LangGraph runs the `agent` node with the user message. It adds the system prompt and calls the model. The model is the `ChatAnthropic` object that [`llminfo.py`](../../p15-inventory-start-here/code/app/core/llminfo.py) created with `get_llm`, with the three tools bound.
6. **Model picks a tool.** The model returns an `AIMessage` whose `tool_calls` names `low_stock_items` with `limit=20`. The model chose the tool, not the user ID or any write.
7. **Route to tools.** The `route` function in `graph.py` sees the tool call and sends the state to the `tools` node (`ToolNode`). `ToolNode` calls the wrapper that `make_tools` created, which calls `low_stock_items(repo, limit)` in [`tools.py`](../../p15-inventory-start-here/code/app/agent/tools.py).
8. **Tool reads the database.** `low_stock_items` calls `repo.list_stock_levels()` in [`repository.py`](../../p15-inventory-start-here/code/app/db/repository.py). That runs one query: `products` LEFT JOIN `stock_movements`, `SUM(qty_change)` per SKU. The session comes from the engine in [`session.py`](../../p15-inventory-start-here/code/app/db/session.py), and the table shapes come from [`models.py`](../../p15-inventory-start-here/code/app/db/models.py). The rows go to PostgreSQL. TLS applies when the URL carries `sslmode=require` (p15 ADR-001). The code does not enforce that.
9. **Tool shapes the answer.** Each row becomes a `StockLevel`. The tool keeps rows where `on_hand <= reorder_point`, sorts by shortfall, and returns `{"ok": true, "count": ..., "items": [...]}`. If step 8 had failed, the tool would return `{"ok": false, "error": {"code": "tool_failed", ...}}`, and the flow would continue.
10. **Result back to the model.** `ToolNode` wraps the dict in a `ToolMessage`. The graph routes back to the `agent` node, and the model writes the final answer in plain words.
11. **Loop ends.** The last message has no tool calls, so `route` returns END. `ask_agent` returns `{"reply": ..., "tools_called": ["low_stock_items"]}`. If the loop had not ended within 10 steps, LangGraph would raise `GraphRecursionError`, and `api.py` would return 503.
12. **Reply to the browser.** `chat` returns `ChatOut` as JSON. `ask` reads `reply` and Gradio shows it in the chat window.

**Where the time goes (estimate, measure it in p15 Phase 7):** the two model calls (steps 5 and 10) dominate. The database query (step 8) is a few milliseconds on a warm connection. Cold start adds seconds if the container has scaled to zero.

**Where a write could happen, and does not:** no tool in step 7 writes. `draft_reorder` builds a dict in step 7 and returns it. Nothing is stored.
