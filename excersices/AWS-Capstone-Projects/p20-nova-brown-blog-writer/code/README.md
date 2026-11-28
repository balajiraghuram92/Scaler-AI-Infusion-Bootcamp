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
    fetch.py             PageFetcher protocol, httpx adapter, close_fetcher (27 Nov)
    client.py            terminal client for the MCP servers: commands over a session protocol (27 Nov)
    evals/               dataset split and LLM-as-judge metrics
    servers/             nova_server.py, brown_server.py (FastMCP registrations only), composed_server.py (28 Nov)
    agents/tool_loop.py  LLM tool loop with a step cap (28 Nov)
    tools/transcripts.py YouTube transcript reader behind a TranscriptClient interface (28 Nov)
  tests/                 offline pytest: fakes.py, conftest.py, fixtures/ (fictional files)
  .env.example           variable NAMES with placeholders
  pytest.ini, requirements.txt
```

Not written (design only, see PHASES P6b and P9b): a live YouTube transcript client, a terminal client that drives the tool loop.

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
- `app/tools/relevance.py` (new): term-overlap relevance and `select_for_scrape`. Version 1 here; version 2 is in the 27 Nov section below.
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

## Closed in the 27 Nov open-items pass

Static: read and edited, nothing run. Each line names the test that fails on the code as it was before this pass.

- `app/evals/judge.py`: per-section judging. `split_sections` cuts at "## " headings; `section_verdicts` gives one verdict per section; `pass_rate` counts sections. Test: `tests/test_judge_sections.py` (the pass rate is over sections, not articles).
- `app/tools/relevance.py`: version 2 (word forms, a small lexicon, two-word phrases). Tests: `tests/test_scoring.py` (hand-computed 1.0, 2/5.5, 1/7; the word-form and synonym test). ADR-009 updated. Round-by-round effect on the fixture is in ADR-009.
- `app/fetch.py` `close_fetcher` and `app/graph.py` `run_blog`: the page fetcher and the GitHub reader are closed in a `finally`. Test: `tests/test_fetch_close.py`.
- `tests/fixtures/style_guide.md` moved to `tests/fixtures/profiles/style_guide.md`. `app/config.py` `load_profiles` reads it as an optional seventh profile. Tests: `tests/test_style_guide_profile.py`.
- `app/tools/media.py` and `app/tools/media_clients.py` (new): GitHub summary and YouTube transcript with fake readers; `HttpxRepoReader` for GitHub; `UnwiredTranscriptReader` fails until a transcript client is chosen. `app/nodes.py` compile step writes the notes into research.md. Tests: `tests/test_media.py`.
- `app/tools/files.py` `nova_folder` and `record_round`: one `.nova/round_NN.json` per Nova round, written by `nova_round_node`. Tests: `tests/test_nova_dir.py`.
- `app/client.py` (new): terminal commands `tools`, `prompts`, `prompt`, `call`, `help`, `quit` over a `ToolSession` protocol, with an MCP adapter. Tests: `tests/test_client.py`.
- `docs/adr/ADR-006` (reviewer and judge shapes), `ADR-009` (relevance), `ADR-003` (the GitHub reader uses httpx too): updated.
- `docs/DESIGN.md`: scope rows S4, S5, S24, S33, S34, S54, S55, S65, D10, F4 and the count line updated; "Open-items pass" section added.

## Open items

- Terminal client: the LLM that calls the tools is not built, and `McpSession`/`connect_stdio` are read statically (MCP SDK not run). The composed server with its end-to-end prompt (Phase 9b, S25) is not written.
- YouTube transcripts: no transcript client is chosen. `UnwiredTranscriptReader` raises, and the research file shows the link as "Not read".
- Sample folder from a live run, and the two-configuration evaluation report (Phases 8.2 and 9).
- Per-domain authority tiers (needs learner data).
- Persistent cache for search and scraped pages.
- Relevance version 2 is measured only on the fixture by hand. The threshold 0.15 is a guess until it is measured on real search results.
- The lexicon in `app/tools/relevance.py` is short and domain-specific. Adding words is a reviewed code change.

## Evidence ledger

- **Ran and passed:** none. Nothing was run, as instructed for the fix pass.
- **Read statically:** every Python file in `app/` and `tests/`, re-read for imports, names and syntax. Line references in `docs/STAGES.md` come from `grep -n` on these files after the fix pass.
- **Untested:** everything, including the Tavily reply shape, the FastMCP list calls, the LangGraph routing and the judge prompts. The 27 Nov open-items pass is also untested: the new test files, the GitHub API call, the MCP SDK calls in `app/client.py`, and the hand-computed relevance numbers.
- Test run 27 Nov: 114 passed. Pinned `mcp>=1.2,<2` in `code/requirements.txt` (code uses the v1 `mcp.server.fastmcp` API). Stale tests updated: `test_article_files.py` now expects the 27 Nov `.nova/` run folder; `test_client.py` expects `parse_line` to keep the tool name; `test_config.py` expects the optional `style_guide` profile. No app code changed.

## Closed in the 28 Nov build pass

Offline only: nothing was run over stdio, HTTP or Azure. Tests: 142 passed (114 before, 28 new).

- `app/servers/composed_server.py` (new): one FastMCP v1 server registers the Nova and Brown tools, prompts and resources by re-registering the same functions, plus `full_article_workflow`. Tests: `tests/test_composed_server.py` (5 tests; names equal the union of the two servers).
- `app/agents/tool_loop.py` (new): `as_tools`, `run_tool_loop` with `MAX_TOOL_STEPS` = 6 model calls; the last-step tool is not run; unknown tools and tool errors go back to the model as data. Tests: `tests/test_tool_loop.py` (11 tests) with `ScriptedToolModel` in `tests/fakes_tools.py`.
- `app/tools/transcripts.py` (new): `video_id` (watch and short links only) and `YouTubeTranscriptReader` over a `TranscriptClient` interface; empty transcripts raise. Tests: `tests/test_transcripts.py` (12 tests) with `FakeTranscriptClient`.
- `docs/adr/ADR-010`: composition by re-registration (FastMCP v1 has no mount) and the step-capped loop.
- `docs/DESIGN.md`: S5, S24, S25, S56 rows updated; counts line and "Build pass (28 Nov)" section added.
- `docs/PHASES.md`: P6b and P9b rows updated. `docs/STAGES.md`: Stage 6b.2 rewritten, Stage 9b.2 rewritten, Stage 9b.3 added, Phase 9b end updated.
- **Numbered references (S66, 29 Nov)**: `app/tools/references.py` turns `[S#]` into `[n]` in order of first appearance and appends a `## References` list (title and URL per cited source) to `article.md`. The draft in state keeps `[S#]`. Tests: `tests/test_references.py` (6 tests), and `tests/test_article_files.py` now checks the numbered file instead of the raw draft.

## Open items after the 28 Nov build pass

- Live YouTube transcript client: not chosen. `UnwiredTranscriptReader` still fails when called.
- Terminal client (`app/client.py`) does not drive the tool loop yet.
- Stdio and HTTP runs of both servers, including `python -m app.servers.composed_server`: not run.
- Live Azure run of the tool loop and of the sample article: not run.
- Relevance threshold, judge metrics and cost numbers: live, unchanged from 27 Nov.

Test run 28 Nov: 142 passed.
