# P20 Nova + Brown: multi-agent blog writer (code)

Nova researches a brief in three rounds and keeps only allowlisted, recent sources. Brown writes in the style guide, reviews its own draft, and edits at most twice. A citation check then rejects any body paragraph without a valid `[S#]` tag.

**Status: written, not run.** Nothing in this folder has been installed or executed yet. Design and phases: `../docs/DESIGN.md`, `../docs/PHASES.md`, decisions in `../docs/adr/`.

## Layout

```
code/
  app/
    config.py          settings from env names, style guide loader, NOVA_ROUNDS=3, MAX_EDITS=2
    graph.py           LangGraph wiring, run_blog(), build_live_deps()
    nodes.py           node factories (nova_round, brown_write/review/edit, citation_check)
    state.py           BlogState (TypedDict) and Deps (injected dependencies)
    agents/nova.py     LLM query planner (JSON reply)
    tools/             plain functions: research.py, trusted.py, writing.py, citations.py
    core/              llminfo.py (get_llm, JSON parsing), schemas.py (Pydantic), tracing.py
    search/            SearchClient protocol, Tavily adapter, factory
    fetch.py           optional httpx page fetch (off by default)
    servers/           nova_server.py and brown_server.py (FastMCP registrations only)
  tests/               offline pytest: fakes.py, fixtures/ (fictional files)
  .env.example         variable NAMES with placeholders
  pytest.ini, requirements.txt
```

## Setup

1. `python -m venv .venv` and activate it, then `pip install -r requirements.txt`.
2. Copy `.env.example` to `.env` and fill in values locally. Never commit `.env`.
3. Point `STYLE_GUIDE_PATH` at a style guide. The sample is `tests/fixtures/style_guide.md` (fictional).

## Offline tests (no network, no keys)

```bash
cd code
pytest
```

What the tests cover:
- Trusted-source filter: exact, subdomain and lookalike hosts; freshness boundary; undated and future hits.
- Nova runs exactly three rounds and merges duplicate URLs; a round with no trusted hits still counts; a bad planner reply raises.
- Brown's review loop: passes first time with zero edits, or stops after exactly two edits.
- Citation check: an uncited paragraph fails, an unknown id fails, headings are skipped.
- MCP wrappers return the same result as the plain functions; each server registers its two tools.
- Config fails fast on missing settings; JSON replies parse (fenced or plain); Tavily reply shapes.

## Live run (not run yet)

```python
import asyncio
from app.graph import build_live_deps, run_blog

brief = open("tests/fixtures/brief.md", encoding="utf-8").read()
deps = build_live_deps()  # raises ValueError on any missing variable
result = asyncio.run(run_blog(deps, "Rainfall trends in the Lake Varro basin", brief))
print(result.status, [s.id for s in result.sources])
```

MCP servers (stdio): `python -m app.servers.nova_server` and `python -m app.servers.brown_server`.

## Variables (names only; values in `.env`)

`AZURE_OPENAI_ENDPOINT`, `AZURE_API_KEY`, `AZURE_OPENAI_CHAT_DEPLOYMENT`, `AZURE_OPENAI_API_VERSION`, `SEARCH_PROVIDER`, `TAVILY_API_KEY`, `TRUSTED_DOMAINS`, `MAX_SOURCE_AGE_DAYS`, `MAX_RESULTS`, `FETCH_ENABLED`, `STYLE_GUIDE_PATH`, `APPLICATIONINSIGHTS_CONNECTION_STRING`.

## Known limits

- Tavily results may lack `published_date`. Undated hits are dropped, so live runs can return few sources. Check this in Phase 6 (see DESIGN open questions 1 and 6).
- The orchestrator calls the tool functions in-process. The MCP client hop is Phase 6 (extra).
- No checkpointer: a crash restarts the run.
- The citation check tests that a tag is present and valid, not that the claim is true. A faithfulness eval is planned for Phase 8.
- No UI. Gradio, Streamlit and React are not used, so nothing UI-related is tested.

## Verify on first install

Nothing has been installed yet. Check these before trusting the tests:
- `mcp.server.fastmcp.FastMCP`: the import path, and that `@mcp.tool()` returns the original function. Quick check: `python -c "import inspect; from app.servers import nova_server as n; print(inspect.iscoroutinefunction(n.research_round))"` prints `True`. `test_decorated_tools_stay_plain_functions` checks the same thing.
- `langchain_tavily.TavilySearch`: the import, and the reply shape of `ainvoke({"query": ..., "max_results": ...})` (DESIGN open question 1).
- `langgraph.graph` (`END`, `START`, `StateGraph`) and `langchain_openai.AzureChatOpenAI` (constructor arguments in `app/core/llminfo.py`).

## Evidence ledger

- **Ran and passed:** none. Nothing was run, as instructed for this batch.
- **Read statically:** all Python files, re-read for imports, names and syntax.
- **Untested:** everything, including the Tavily reply shape, the FastMCP `list_tools` call and the LangGraph routing.

## Review pass (static, 26 Nov 2026)

Read and edited only. Nothing was run.

- `app/search/tavily.py`: renamed `_to_hit` to `to_hit` so a test can import it.
- `tests/test_trusted_filter.py`: added `test_undated_tavily_item_is_dropped_by_the_filter` (no or empty `published_date` is dropped as "no published date").
- `tests/test_nova_rounds.py`: `test_bad_planner_reply_fails_the_run` asserts `ValueError` matching "not valid QueryPlan JSON", states the expected behaviour in a comment, and checks that no search ran.
- `tests/test_mcp_wrappers.py`: added `test_decorated_tools_stay_plain_functions` to guard the FastMCP decorator assumption.
- `docs/DESIGN.md`: section 11 totals corrected to 15,150 input and 3,270 output tokens, latency 40 to 77 s, fetch up to 150 s, each with a note. Section 9 has an undated-hit row. Section 12 questions 1 and 6 say how undated hits are handled.
- `docs/adr/ADR-003-optional-page-fetch-httpx.md`: worst-case fetch time corrected to 150 s.

Open issues:
- Fetch runs again for URLs already seen in earlier rounds (`app/nodes.py` `nova_round_node` passes all kept hits to `research_round`). Fixing it changes the node contract, so it is left for a later pass.
- `HttpxPageFetcher` is never closed (`app/graph.py` `build_live_deps`). Minor, and only matters for a live run.
- The FastMCP decorator behaviour comes from the SDK's documented behaviour. The SDK is not installed on this machine, so it was not read from source. Verify on first install.
- The Tavily reply shape is unverified (DESIGN open question 1).
