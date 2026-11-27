# P20 Nova + Brown: multi-agent blog writer (code)

Nova researches a brief in three rounds, keeps only allowlisted, recent and relevant sources, and scrapes the best five. Brown plans diagrams, writes in the profiles, reviews its own draft and edits it up to a cap. A citation check then rejects any body paragraph without a valid `[S#]` tag. Everything is handed over as files in one article folder.

**Status: written, not run.** Nothing in this folder has been installed or executed. Design: `../docs/DESIGN.md` (scope table in section "Scope from the site page"). Phases and stages: `../docs/PHASES.md`, `../docs/STAGES.md`. Decisions: `../docs/adr/`.

## Layout

```
code/
  app/
    config.py            settings from env names, constants, profile and example loaders
    graph.py             LangGraph wiring, run_blog(), build_live_deps(), the routers
    nodes.py             Nova nodes: round, compile (scrape and research.md)
    nodes_brown.py       Brown nodes: media, write, review, edit
    nodes_check.py       citation check node (writes article.md)
    state.py             BlogState (TypedDict) and Deps (injected dependencies)
    agents/nova.py       LLM query planner (JSON reply)
    tools/               plain functions: trusted, injection, relevance, links, local, files,
                         research, research_file, scrape, writing, diagrams, editing, citations
    core/                llminfo (get_llm, JSON parsing), schemas, errors, tracing, callbacks
    search/              SearchClient protocol, Tavily adapter, factory
    fetch.py             PageFetcher protocol and httpx adapter
    evals/               dataset split and LLM-as-judge metrics
    servers/             nova_server.py and brown_server.py (FastMCP registrations only)
  tests/                 offline pytest: fakes.py, conftest.py, fixtures/ (fictional files)
  .env.example           variable NAMES with placeholders
  pytest.ini, requirements.txt
```

Not written (design only, see PHASES P6b and P9b): GitHub and YouTube ingestion, the terminal client, the composed server.

## Setup

1. `python -m venv .venv` and activate it, then `pip install -r requirements.txt`. The Tavily shape tests also need `langchain-tavily`, which is in the file.
2. Copy `.env.example` to `.env` and fill in values locally. Never commit `.env`.
3. Set `PROFILES_DIR` to the folder with the six profile files (`character`, `article`, `structure`, `mechanics`, `terminology`, `tonality`, each `<name>.md`). The sample is `tests/fixtures/profiles` (fictional).

## Offline tests (no network, no keys)

```bash
cd code
pytest
```

What the tests cover (hand-checked numbers, no live calls):
- Trusted filter: exact, subdomain and lookalike hosts; freshness boundary; undated hits; instruction-like text.
- Relevance and scrape selection: term-overlap scores; one hit per domain first.
- Guideline links sorted into GitHub, YouTube, web and local files; path escapes refused.
- Nova runs exactly three rounds and merges duplicate URLs; a bad planner reply raises; `research.md` is written.
- Brown: one write, reviews capped at five, edits capped at `MAX_EDITS`; diagrams generated before writing; human edits by line range.
- Citation check: an uncited paragraph fails, an unknown id fails, headings and diagrams are skipped.
- Scrape: partial failure is reported; all-failed stops the run; timeouts; concurrency limit.
- MCP wrappers return the same result as the plain functions; each server registers its tools, prompt and resource.
- Tracing: the App Insights sink does not raise; JSONL lines; one event per LLM call; no draft text in events.
- Evals: the 2, 1, 3 split and the judge pass rate with a scripted judge.

## Live run (not run yet)

```python
import asyncio
from pathlib import Path
from app.graph import build_live_deps, run_blog

brief = open("tests/fixtures/brief.md", encoding="utf-8").read()
deps = build_live_deps(article_dir=Path("out/rainfall"))  # raises ValueError on any missing variable
result = asyncio.run(run_blog(deps, "Rainfall trends in the Lake Varro basin", brief))
print(result.status, [s.id for s in result.sources])
```

MCP servers (stdio): `python -m app.servers.nova_server` and `python -m app.servers.brown_server`.

## Variables (names only; values in `.env`)

`AZURE_OPENAI_ENDPOINT`, `AZURE_API_KEY`, `AZURE_OPENAI_CHAT_DEPLOYMENT`, `AZURE_OPENAI_PLANNER_DEPLOYMENT`, `AZURE_OPENAI_API_VERSION`, `SEARCH_PROVIDER`, `TAVILY_API_KEY`, `TRUSTED_DOMAINS`, `MAX_SOURCE_AGE_DAYS`, `MAX_RESULTS`, `MAX_EDITS` (1 to 5, default 3), `FETCH_ENABLED` (default true), `PROFILES_DIR`, `EXAMPLES_DIR`, `TRACE_FILE`, `APPLICATIONINSIGHTS_CONNECTION_STRING`.

## Known limits

- Tavily results may lack `published_date`. Undated hits are dropped, so live runs can return few sources. Check this in Phase 6 (DESIGN open questions 1 and 5).
- Relevance is term overlap. "reports" does not match "report". The LLM relevance judgement is out of scope (ADR-009).
- The instruction-text check is a heuristic. It is one of three layers against injected page text.
- Judges score per article, not per section (DESIGN S33, S34).
- The `.nova/` intermediate folder is not written. Only `research.md` and the article versions are.
- No checkpointer: a crash restarts the run.
- The citation check tests that a tag is present and valid, not that the claim is true.
- No UI. Gradio, Streamlit and React are not used, so nothing UI-related is tested.

## Fix pass (27 Nov 2026)

Changes made in the fix pass, one line each. Nothing was run.

- `app/core/tracing.py`: `AppInsightsTracer.event` logs instead of raising (audit bug, P20). Added `JsonlTracer`, `CompositeTracer`, and `build_tracer(conn, trace_file)`.
- `app/core/callbacks.py` (new): `TraceCallback` sends one `llm.call` event per model call.
- `app/tools/scrape.py` (new): concurrency 4, 10 s timeout, all-failed stop via `ResearchStepFailed`.
- `app/core/errors.py` (new): `ResearchStepFailed` and `require_some`.
- `app/tools/research.py`: no fetch in the round; relevance filter added.
- `app/tools/relevance.py` (new): term-overlap relevance and `select_for_scrape`.
- `app/tools/injection.py` (new): instruction-text flag, used by the trusted filter.
- `app/tools/links.py` (new): guideline links sorted into four groups.
- `app/tools/local.py` (new): reads `.py`, `.md` and `.ipynb` local files inside the folder.
- `app/tools/files.py` (new): `safe_child`, `write_text`, `version_name`.
- `app/tools/research_file.py` (new): `research.md` in collapsible blocks grouped by query.
- `app/tools/diagrams.py` (new): diagram requests, Mermaid generation in parallel.
- `app/tools/editing.py` (new): `edit_whole`, `edit_selection`, `splice_lines`.
- `app/tools/writing.py`: writer takes profiles, media and examples; reviewer returns at most five located reviews.
- `app/tools/citations.py`: fenced blocks are not body paragraphs.
- `app/core/schemas.py`: `Review` holds `reviews` (`ReviewItem`) with a `passed` property; `TrustedSource.query`.
- `app/config.py`: `MAX_EDITS` configurable (1 to 5, default 3); profile and example loaders; fetch on by default.
- `app/core/llminfo.py`: `get_llm` takes the deployment variable, so the planner has its own.
- `app/nodes.py`, `app/nodes_brown.py`, `app/nodes_check.py` (split from `nodes.py` for size): Brown edits instead of rewriting; compile step writes `research.md`.
- `app/graph.py`: explicit path maps; router reads `settings.max_edits`; `brown_media` before write; `brown_edit` returns to review; `build_live_deps` wraps models with the callback.
- `app/evals/dataset.py`, `app/evals/judge.py` (new): six-sample split and two judge metrics.
- `app/servers/nova_server.py`: adds `extract_links`, a workflow prompt and a config resource.
- `app/servers/brown_server.py`: adds `edit_draft`, a prompt and a profiles resource; `write_draft` takes media.
- `tests/`: import order fixed (`fakes.py` and `conftest.py` import later modules inside functions); Tavily tests moved to `test_tavily_shapes.py`; `test_mcp_brown.py` added; new tests for scoring, links, files, writing, diagrams, editing, article files, scrape, tracing, evals; review fixtures changed to the `reviews` shape.
- `tests/fixtures/`: six fictional profiles, `guideline.md` (links and one diagram request), `eval_samples.json` (six fictional samples).
- `docs/`: DESIGN scope table and updated sections; PHASES with extra, changed and not-written rows; STAGES rewritten with real line numbers for every phase; ADR-003 and ADR-004 amended; ADR-007, ADR-008, ADR-009 added.

## Verify on first install

Nothing has been installed yet. Check these before trusting the tests:
- `mcp.server.fastmcp.FastMCP`: the import path, that `@mcp.tool()`, `@mcp.prompt()` and `@mcp.resource()` return the original function, and that `list_tools`, `list_prompts` and `list_resources` are async methods. `test_decorated_tools_stay_plain_functions` checks the first part.
- `langchain_tavily.TavilySearch`: the import, and the reply shape of `ainvoke({"query": ..., "max_results": ...})` (DESIGN open question 1).
- `langgraph.graph` (`END`, `START`, `StateGraph`, `add_conditional_edges` with a path list) and `langchain_openai.AzureChatOpenAI` (constructor arguments in `app/core/llminfo.py`).
- `httpx.ReadTimeout("...")` constructor, used in one test idea (`test_scrape.py` uses a `ValueError` for failures instead).
- `FakeListChatModel` cycles or stops when replies run out (the tests give exact counts, so an unexpected call shows up as a wrong text).

## Open items

- `.nova/` intermediate folder and its files (site milestone M4).
- GitHub and YouTube ingestion (Phase 6b, not written).
- Terminal client and composed server (Phase 9b, not written).
- Sample folder from a live run, and the two-configuration evaluation report (Phases 8.2 and 9).
- `HttpxPageFetcher` is never closed in `build_live_deps`. Add `aclose` at the end of a run.
- Per-domain authority tiers (needs learner data).
- Per-section judging with an outline parser.
- Persistent cache for search and scraped pages.
- Relevance by term overlap misses word forms and synonyms. Measure before changing.
- `tests/fixtures/style_guide.md` is an unused leftover. Delete it.
- ADR-006 still describes the old reviewer shape. Update it.

## Evidence ledger

- **Ran and passed:** none. Nothing was run, as instructed for the fix pass.
- **Read statically:** every Python file in `app/` and `tests/`, re-read for imports, names and syntax. Line references in `docs/STAGES.md` come from `grep -n` on these files after the fix pass.
- **Untested:** everything, including the Tavily reply shape, the FastMCP list calls, the LangGraph routing and the judge prompts.
