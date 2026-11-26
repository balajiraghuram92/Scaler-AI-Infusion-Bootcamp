# p09 deep search research agent: code

**Status: written, not run.** Nothing in this folder has been executed yet. The learner runs the offline tests first, then the live run.

## What it does

Given one research question, the agent:

1. Asks a model for at most five sub-questions, as JSON, and validates them with Pydantic.
2. Searches each sub-question in parallel (LangGraph `Send`), through a search interface. Production uses `langchain-tavily`; tests use a stub.
3. Keeps only fresh sources, with duplicate URLs and duplicate domains removed.
4. Asks a model for a short memo whose sentences cite `[S1]`, `[S2]`, and so on.
5. Withholds any sentence whose figure is not in its cited sources from at least two different domains. Code does this, not a model.
6. Stops cleanly when a budget limit is hit (searches, pages, or wall-clock time), and the memo says which one.

Design: `../docs/DESIGN.md`. Phases: `../docs/PHASES.md`. Decisions: `../docs/adr/`.

## Layout

```
code/
  app/
    config.py            environment settings (budget, freshness window)
    budget.py            Budget dataclass and expired()
    schemas.py           Pydantic contracts: ResearchPlan, SearchHit, Source, Withheld, MemoCheck
    core/llminfo.py      get_llm(): the only place that knows the model provider
    tools/search.py      SearchTool protocol, parse_results, TavilySearchTool
    checks/sources.py    URL and domain normalisation, duplicates, freshness window, syndicated copies
    checks/numbers.py    figure guard: check_memo()
    graph/               LangGraph nodes: plan, workers, collect, write, finalize, build
    run.py               run_research() and the CLI entry point
  tests/                 offline pytest; fixtures are fictional
  pytest.ini
  requirements.txt
  .env.example           variable names only
```

## Setup

Python 3.11 or newer.

```
cd code
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Offline tests

No network, no keys, no `.env` needed:

```
python -m pytest -q
```

| File | What it proves |
|---|---|
| `test_planner.py` | JSON plan validates; fenced JSON accepted; more than five and prose rejected |
| `test_fanout.py` | One search per sub-question; one failed search does not fail the run |
| `test_sources.py` | Tracking parameters ignored; duplicates and domains counted once; freshness boundaries |
| `test_numbers.py` | Figure from two domains kept; absent figure withheld; one-domain figure withheld; unknown ids reported; syndicated copies (same title or text hash) count once |
| `test_budget.py` | Search cap; wall-clock stop before any search; page quota trim; zero limits rejected; in-flight overrun ends as `stopped: timeout` |
| `test_end_to_end.py` | Whole run on the fictional Harbourline fixture; no-fresh-source case |
| `test_llminfo.py` | Missing Azure settings raise `ValueError` |
| `test_tavily_parse.py` | Result parsing and date formats; missing Tavily key raises `ValueError` |

## Live run

Needs the variables below in `.env` (copy `.env.example` and fill it in; never commit `.env`):

| Variable | Used by | Required |
|---|---|---|
| `AZURE_HAIKU_ENDPOINT` | `core/llminfo.py` | yes |
| `AZURE_HAIKU_MODEL_NAME` | `core/llminfo.py` | yes |
| `AZURE_API_KEY` | `core/llminfo.py` | yes |
| `TAVILY_API_KEY` | `tools/search.py` | yes |
| `RESEARCH_MAX_SEARCHES`, `RESEARCH_MAX_PAGES`, `RESEARCH_TIMEOUT_S`, `RESEARCH_MAX_AGE_DAYS`, `RESEARCH_AS_OF` | `config.py` | no (defaults in `config.py`) |

```
python -m app.run "<your research question>"
```

Missing required variables stop the run before any call is made.

## Verify on first install

These were written from memory, not checked against the installed packages:

- `from langchain_tavily import TavilySearch`; the constructor keyword arguments `max_results` and `topic` (`tools/search.py`); and that `tool.invoke({"query": ...})` returns a dict with a `results` list.
- `from langgraph.types import Send` and `from langgraph.graph import StateGraph, START, END` on the installed langgraph version.
- `ChatAnthropic(base_url=...)` with the Azure endpoint (`core/llminfo.py`). The first live call should use that endpoint.
- After install, run `pip freeze` and record the versions you tested with.

## What is not tested

- The `langchain-tavily` result shape. The parser follows the Tavily fields `url`, `content`, `title` and `published_date`. Check them against the installed version on the first live run.
- The live Azure model, and token counts.
- How long a real in-flight search overruns the limit (DESIGN section 12, item 4). The offline test uses a fake clock.
- Near-copies of one story: reworded titles or partly changed text (DESIGN section 12, item 2). Exact copies are tested.
- Prompt injection from source text (planned for P6).
- No UI: this project has no Gradio, Streamlit or React screen, so none is tested.
- No deployment files in this batch.

## Evidence

Ran & Passed: none. Nothing has been run. Read statically: every Python file and test was re-read for imports, names and syntax in the review pass below.

## Review pass (26 Nov 2026, static only)

Nothing was run. Each change was re-read against the code and the tests that call it.

- Syndicated copies: `checks/sources.py` adds `copy_keys` and `independent_domains`. `checks/numbers.py` counts independent sources with them. Tests: `test_numbers.py` (+3).
- Run-level status: `graph/finalize.py` sets `stopped: timeout` when the wall-clock limit has passed by finalize, which also catches an in-flight call that overran. `status` was added to `graph/state.py` and `RunResult` (`run.py`). Tests: `test_budget.py` (+1). The existing wall-clock test now checks the new status string.
- Requirements: every third-party import (`langgraph`, `langchain_core`, `langchain_anthropic`, `langchain_tavily` (lazy), `pydantic`, `dotenv`, `pytest`) is covered by `requirements.txt`. None was missing. The version ranges were not changed, because they cannot be checked offline.
- Docs: DESIGN sections 2, 4, 5, 6, 9, 10, 12 and 13, and PHASES P4 and P5, now match the code. The test count is 35 (was 31).

Open issues:

- Near-copies (reworded titles, partly changed text) still count as two sources (DESIGN section 12, item 2).
- An in-flight search can overrun the wall-clock limit by one provider call. v1 sets no per-call timeout (DESIGN section 12, item 4).
- `docs/adr/` was not re-read in this pass, because it needs a directory listing. ADR-002 (domain rule) and ADR-004 (budget) may need a one-line note on syndicated copies and `stopped: timeout`.
- The `requirements.txt` version ranges are untested.
- The `langchain-tavily` constructor arguments and the `invoke` return shape are unverified. See "Verify on first install".
