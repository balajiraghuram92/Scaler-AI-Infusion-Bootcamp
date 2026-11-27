# p09 deep search research agent: code

**Status: written, not run.** Nothing in this folder has been executed. The learner runs the offline tests first, then the live runs.

## What it does

**News track** (`app/`, sections 1 to 13 of `../docs/DESIGN.md`). Given one research question, the agent:

1. Asks a model for at most five sub-questions, as JSON, and validates them with Pydantic.
2. Searches each sub-question in parallel (LangGraph `Send`), through a search interface. Production uses `langchain-tavily`; tests use a stub.
3. Keeps only fresh sources, with duplicate URLs and duplicate domains removed.
4. Asks a model for a short memo whose sentences cite `[S1]`, `[S2]`, and so on.
5. Withholds any sentence whose figure is not in its cited sources from at least two different domains. Code does this, not a model.
6. Stops cleanly when a budget limit is hit (searches, pages, or wall-clock time), and the memo says which one.

**Finance track** (`app/fin/`, section 14 of `../docs/DESIGN.md`, the site's Section 5). For NVIDIA, AMD and Intel, the agent:

1. Asks a model for a task graph of at most seven tasks, with dependencies, as JSON.
2. Runs the tasks in dependency waves. Metrics come from Financial Datasets, risk factors from SEC EDGAR (Item 1A), news from trusted publishers. Every tool call passes a rate gate.
3. Checks the numbers in plain Python: impossible margins are errors, extreme P/E and growth are warnings, and a failed or missing task is a gap.
4. Re-plans at most twice, with the gaps and errors in the planner prompt.
5. Writes a memo with a code-computed status and confidence line. Errors withhold the memo.

Design: `../docs/DESIGN.md` (scope table in section 0). Phases: `../docs/PHASES.md`. Decisions: `../docs/adr/` (ADR-005 to ADR-007 are the finance track and the site's stack swaps).

## Layout

```
code/
  app/
    config.py            environment settings (budget, freshness window, as-of date)
    budget.py            Budget dataclass and expired()
    schemas.py           news contracts, and check_question (the 500-character limit)
    core/llminfo.py      get_llm(max_tokens, temperature=0.0): the only place that knows the model provider
    tools/search.py      SearchTool protocol, parse_results, TavilySearchTool (news track)
    checks/sources.py    URL and domain normalisation, duplicates, freshness, syndicated copies
    checks/numbers.py    figure guard: check_memo()
    graph/               news LangGraph nodes: state, deps, plan, workers, collect, write, finalize, build
    run.py               run_research() and the news CLI
    fin/
      waves.py           waves_of(): dependency waves, cycles rejected
      models.py          SubTask, PlanReply, FinancePlan, CompanyMetrics, ValidationResult
      ratios.py          Decimal ratios: growth, margins, P/E, millions
      fiscal.py          fiscal year months, quarter labels, dominant calendar year
      plan.py            planner prompt, parse_finance_plan, plan_finance, reply_text
      data.py            parse_metrics, parse_amount, trim_risk_section, format_news, edgar_user_agent
      live.py            Financial Datasets, EDGAR and Tavily clients (reference code, not run)
      ratelimit.py       RateGate: concurrency slots and a 60-second window
      execute.py         ExecContext, run_task, execute_plan (waves, thread pool, wall-clock stop)
      validate.py        validate_research(): errors, warnings, gaps
      synth.py           synthesis prompt, confidence_score, synthesize
      orchestrate.py     deep_search(): plan, execute, validate, re-plan, render
      evalgate.py        score_metrics, metric_matches, regression_gate
      run.py             live entry point: python -m app.fin.run "question"
  tests/                 offline pytest; companies, domains and figures are fictional or the site's own
    fakes.py, fin_fakes.py   test doubles (news and finance)
    fixtures/              news fixtures, the site's seven-task plan, the site's NVIDIA payload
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

Expected: 107 test functions, 110 collected items (the count is from reading the files; nothing has run).

| File | What it proves |
|---|---|
| `test_budget.py` | Zero limits rejected; `expired` true exactly at the limit (Phase 0 imports only `app.budget`) |
| `test_budget_run.py` | Search cap; wall-clock stop before any search; in-flight overrun ends as `stopped: timeout`; page quota trim |
| `test_question_limit.py` | Question of 500 characters accepted, 501 rejected, empty rejected |
| `test_planner.py` | JSON plan validates; fenced JSON accepted; more than five and prose rejected |
| `test_fanout.py` | One search per sub-question; one failed search does not fail the run (passes once Phase 4 is in) |
| `test_sources.py` | Tracking parameters ignored; duplicates and domains counted once; freshness boundaries |
| `test_numbers.py` | Figure from two domains kept; absent figure withheld; one-domain figure withheld; unknown ids reported; syndicated copies count once |
| `test_end_to_end.py` | Whole news run on the fictional Harbourline fixture; no-fresh-source case |
| `test_llminfo.py` | Missing Azure settings raise `ValueError` |
| `test_tavily_parse.py` | Result parsing and date formats; missing Tavily key raises `ValueError` |
| `test_fin_graph.py` | Site's plan runs in waves [1-5], [6], [7]; cycles, unknown or self dependencies, duplicate ids and eight tasks rejected |
| `test_fin_ratios_fiscal.py` | Site's NVIDIA ratios (125.9, 72.7, 54.1, 68.5); None for unknown; FY2024 months; Q4 spans two calendar quarters; ties |
| `test_fin_plan.py` | Plan JSON, fences, status reset to pending; empty, prose and extra keys rejected; prompt carries the rules |
| `test_fin_data.py` | NVIDIA payload becomes the site's numbers; one year gives no growth; negative EPS gives no P/E; Item 1A from the body, not the contents; amounts with units; footnote `(1)` refused; news block; EDGAR address required |
| `test_fin_live.py` | Financial Datasets, Tavily and EDGAR clients refuse to start without their key |
| `test_fin_ratelimit.py` | Third call in a minute waits 50 s on a fake clock; slot released on error; bad limits rejected |
| `test_fin_execute.py` | Seven tasks in waves; one call per company; a failed tool is FAILED and dependants never run; wall-clock stop; thinking tasks see earlier results |
| `test_fin_validate.py` | Clean run valid; each rule (margin range, operating above gross, P/E and growth warnings); failed task is a gap; an error text or news does not cover a ticker |
| `test_fin_orchestrate.py` | One attempt (85% for one warning); two attempts after one failure; three attempts when down all day (partial, 0%); blocked memo on an impossible number; invalid plan fails with no searches; empty question refused |
| `test_fin_evalgate.py` | 5-point regression gate; metric match tolerance; site's numbers score 1.0 |

## Live run

Needs the variables below in `.env` (copy `.env.example` and fill it in; never commit `.env`):

| Variable | Used by | Required |
|---|---|---|
| `AZURE_HAIKU_ENDPOINT` | `core/llminfo.py` | yes |
| `AZURE_HAIKU_MODEL_NAME` | `core/llminfo.py` | yes |
| `AZURE_API_KEY` | `core/llminfo.py` | yes |
| `TAVILY_API_KEY` | `tools/search.py`, `fin/live.py` | yes |
| `FINANCIAL_DATASETS_API_KEY` | `fin/live.py` | finance track |
| `SEC_EDGAR_EMAIL` | `fin/live.py` (User-Agent) | finance track |
| `RESEARCH_MAX_SEARCHES`, `RESEARCH_MAX_PAGES`, `RESEARCH_TIMEOUT_S`, `RESEARCH_MAX_AGE_DAYS`, `RESEARCH_AS_OF` | `config.py` | no (defaults in `config.py`) |

```
python -m app.run "<your research question>"          # news track
python -m app.fin.run "<your research question>"      # finance track (NVIDIA, AMD, Intel)
```

Missing required variables stop the run before any call is made.

## Verify on first install

These were written from memory or from the site's sample, not checked against the installed packages or the live services:

- `from langchain_tavily import TavilySearch`; the constructor keyword arguments `max_results`, `topic` and `include_domains` (`tools/search.py`, `fin/live.py`); and that `tool.invoke({"query": ...})` returns a dict with a `results` list.
- `from langgraph.types import Send` and `from langgraph.graph import StateGraph, START, END` on the installed langgraph version.
- `ChatAnthropic(base_url=...)` with the Azure endpoint and `temperature=0.0` (`core/llminfo.py`). The first live call should use that endpoint.
- Financial Datasets: print one raw response from `/financials/income-statements` and `/prices/snapshot`. Check `fiscal_year`, `period_end`, `revenue`, `gross_profit`, `operating_income`, `earnings_per_share` and `snapshot.price` (`fin/data.py`). The field names are the site's sample, and `fiscal_year` and `period_end` are assumed.
- SEC EDGAR: check `company_tickers.json`, the `filings.recent` lists in the submissions JSON, and that the 10-K document is HTML (`fin/live.py`).
- After install, run `pip freeze` and record the versions you tested with.

## What is not tested

- The `langchain-tavily` result shape and constructor. The news parser follows `url`, `content`, `title` and `published_date`.
- Every live client in `fin/live.py` and the live entry point `fin/run.py`. Only their fail-fast checks run offline.
- The live Azure model, token counts, and the latency and cost of a finance run (DESIGN section 14.5).
- How long a real in-flight search overruns the limit (DESIGN section 12, item 4). The offline test uses a fake clock.
- Near-copies of one story (DESIGN section 12, item 2). Exact copies are tested.
- Prompt injection from source text (planned for P6).
- Table extraction from HTML or PDF filings; footnote markers in table rows (DESIGN section 14.6, item 5).
- No UI: this project has no Gradio, Streamlit or React screen, so none is tested.

## Evidence

Ran & Passed: none. Nothing has been run.

Read statically: every Python file and test in `app/` and `tests/` was read for imports, names and syntax during the 27 Nov fix pass, and the site page was read in full.

## Review pass (26 Nov 2026, static only)

Nothing was run. Each change was re-read against the code and the tests that call it.

- Syndicated copies: `checks/sources.py` adds `copy_keys` and `independent_domains`. `checks/numbers.py` counts independent sources with them. Tests: `test_numbers.py` (+3).
- Run-level status: `graph/finalize.py` sets `stopped: timeout` when the wall-clock limit has passed by finalize, which also catches an in-flight call that overran. Tests: `test_budget_run.py`.
- Requirements: every third-party import is covered by `requirements.txt`. `httpx` was added on 27 Nov for `fin/live.py`.

## Fix pass (27 Nov 2026, static only)

One line per change, against `../../FIX_BRIEF.md`.

- Scope: `docs/DESIGN.md` section 0, 66 rows: Covered 8, Added 25, Partial 10, Out of scope 23.
- Import order: `graph/deps.py` imports `SearchTool` under `TYPE_CHECKING`; `tests/fakes.py` imports `Deps` inside `make_deps`; `test_budget.py` split into Phase 0 (`test_budget.py`) and run-level (`test_budget_run.py`); `test_fanout.py` and `test_end_to_end.py` import `app.run` inside the tests; `PHASES.md` moves `graph/state.py` and `graph/deps.py` to P0.
- Brief F1 bug: the 500-character question limit was not enforced. `check_question` in `schemas.py` is called by `run_research` and by `deep_search`. Test: `test_question_limit.py`.
- Temperature: `get_llm(temperature=0.0)` (the planner and writer use the same model setting).
- Finance track added: `app/fin/` (16 modules, all under 100 lines), 11 test files, two fixtures (the site's plan and NVIDIA payload), ADR-005, ADR-006 and ADR-007.
- Site items with code: Item 1A trim; amount parser for table cells; the fiscal calendar; the rate gate; the validator's coverage rule (the AMD error-text trap); the confidence score; the re-plan loop with two re-plans; the regression gate.
- Dependency: `httpx` added to `requirements.txt`.
- Docs: test counts corrected (107 functions, 110 items) in DESIGN section 10 and 14.8; `test_budget.py` references in DESIGN section 9 moved to `test_budget_run.py`.
- STAGES fixes: see `docs/STAGES.md` (phase-end blocks for P1 to P4; stage references updated; F1 to F5 stages added).

## Open items

See `docs/DESIGN.md` section 14.6 (finance) and section 12 (news). In short: the live field names; no per-run tool-call cap in the finance track; the `ticker` field on `SubTask`; keeping successful results across re-plans; footnote markers in table rows; storage for runs and logs; a golden set of 20 to 30 labelled questions; and first-run checks on the live reference code.
