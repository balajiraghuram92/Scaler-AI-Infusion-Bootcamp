# p15: Inventory agent, build phases

Course build text: "The route from Lessons 14 and 23's inventory agent to a public URL." Each phase ends with something runnable and tested offline. **(extra)** marks work that Trip Buddy does not already have.

| Phase | Build | Done when (testable) | Concepts | Time |
|---|---|---|---|---|
| 0. Scaffold and config | Folder layout, `requirements*.txt`, `.env.example`, `pytest.ini`, `core/config.py` with `require_env` | `pytest` collects the tests. `test_config.py::test_load_settings_names_the_missing_variable` passes: `load_settings()` raises `ValueError` naming the missing variable | Environment variables, fail-fast config, keeping `.env` out of git and images | 2 h |
| 1. Data model and seed | `db/models.py`, `db/session.py` (PostgreSQL only), `db/seed.py`, `tests/fixtures/inventory_seed.csv` | `test_fixture_rows_are_valid_and_unique` passes. With `TEST_DATABASE_URL`, `test_seed_loads_fixture_rows_and_is_idempotent` passes | SQLAlchemy 2.0 `Mapped`, a movement ledger, idempotent loads, Pydantic validation of CSV rows | 4 h |
| 2. Tools as plain functions **(extra: tested error contract)** | `agent/tools.py`: `check_stock`, `low_stock_items`, `draft_reorder`, and the never-raise wrapper | `test_tools.py` passes all 5 tests offline. A database error returns `tool_failed` and the host name is absent from the result | Structured errors for models, `Decimal` money, a read-only tool surface | 3 h |
| 3. Agent loop | `agent/graph.py`: `StateGraph` with agent and tools nodes, `make_tools(repo)`, `ask_agent` | `test_agent.py` passes 3 tests offline with `ScriptedToolModel`. **(extra)** `test_a_model_that_always_calls_a_tool_hits_the_step_limit`: a model that always calls a tool stops with `GraphRecursionError` | `bind_tools`, `ToolNode`, `add_messages`, `recursion_limit` | 4 h |
| 4. LLM wiring **(extra: fail-fast test)** | `core/llminfo.py`: `get_llm(max_tokens)` with timeout and retries, `enquire_llm` | **(extra)** `test_config.py::test_get_llm_without_config_raises_value_error` shows `get_llm()` with no env raises `ValueError`. Manual check: one real question answered from your machine (you run it; it is not in the repo) | Provider-agnostic helpers, timeouts, retries, never returning a canned answer | 2 h |
| 5. API **(extra: API key test)** | `api.py`: `GET /health`, `POST /chat`, `require_api_key`, lifespan that builds the agent | `uvicorn app.api:create_app --factory` starts. `curl /health` returns 200. `POST /chat` without the key returns 401, with the key returns 200. **(extra)** `test_api.py` uses a `TestClient` and covers 401 and 200 | FastAPI lifespan, `Depends`, `hmac.compare_digest`, mapping errors to HTTP codes | 3 h |
| 6. Chat UI | `ui.py`: Gradio `ChatInterface` that calls `/chat` with `httpx` | Local chat returns the reply, and the API log shows the tool name. With the API stopped, the UI shows a Gradio error, not a blank page | Gradio, `httpx` timeouts, `gr.Error` | 2 h |
| 7. Images and live eval **(extra)** | Use p17's `Dockerfile.api` and `Dockerfile.web`. Write the 20-question eval CSV and `docs/EVAL.md` | Both images build (p17 phase 5). `docker run --rm IMAGE ls -a /srv` shows no `.env`. The eval meets the targets in DESIGN section 10 | Image hygiene, measuring tool choice, cost per turn | 4 h |
| 8. Ship and retro **(extra: restart durability and scale-to-zero check)** | Deploy with p17 scripts 01 to 07. Run the smoke test. Write a retro | Public URL answers a stock question. `07-restart-test.sh` prints PASS. The retro answers the 4 interview questions in DESIGN section 13, with a critique of your own answers | Scale to zero, cold starts, durability after restart, budget alerts | 3 h |

**Total:** about 27 hours of build time, spread over the phases.

## Phase gates

- Do not start phase N+1 until phase N's tests pass offline.
- Phase 7 needs Docker on your machine. Phase 8 needs an Azure subscription and the budget alert from p17 phase 0.
- Record the eval numbers and the cost per turn in the retro. Quote them in interviews, not guesses.
