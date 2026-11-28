# p09: Deep search research agent: system design

Written 26 Nov 2026. Fix pass 27 Nov 2026: scope from the site page added (section 0), the finance track added (section 14), and the code fixes listed in `code/README.md`. Open-items pass 27 Nov 2026 (parent decisions): a per-run tool-call cap, a `ticker` field on `SubTask`, footnote markers after amounts, and the live API path marked out of scope for the offline reference. Status: code written, **not run**. Every number marked *target* is a goal to measure in phases P6 and P7, not a measured result. Trip Buddy is the reference design (`excersices/Lab-project/Practice/TRIP_BUDDY_DESIGN_SUMMARY.md`).

The project has two tracks. The **news track** (sections 1 to 13) answers one question with cited web sources. The **finance track** (section 14, `code/app/fin/`) is the site's Section 5 deep-search lab: a dependency-graph plan for NVIDIA, AMD and Intel, with metrics, SEC filings and news.

## 0. Scope from the site page

Source: the site page `AWS-Capstone/finance-part-3-deep-search/index.html` (Project 9, Section 5, "Deep Search"), read in full on 27 Nov 2026. Each row is one item on the page: an idea, a build step, a stated number, a lab, a homework item or a production lesson. **Covered** means it was already in the design. **Added** means this pass adds code, a test or a design row. **Partial** means part is added and the gap is named. **Out of scope** gives the reason. The reasons allowed are: UI or interactive simulation; a paid or live service we cannot fake offline; a stack swap in AGENTS.md (ADR-007); or a homework item the page itself marks as an extension.

| # | Site item (section) | Status | Where we cover it, or why not |
|---|---|---|---|
| 1 | What deep search is; RAG versus deep search (5.1) | Covered | Section 1 of this document and section 14.1 |
| 2 | The four-phase loop: plan, execute, validate, synthesise or re-plan (5.2) | Added | `app/fin/orchestrate.py` (F4.2); the news track keeps its own graph (sections 5 and 6) |
| 3 | The components: planner, executor, validator, synthesiser, orchestrator, scratchpad (5.2) | Partial | `plan.py`, `execute.py`, `validate.py`, `synth.py`, `orchestrate.py`. The scratchpad is the `notes` list for one run; a durable log is out of scope (row 33) |
| 4 | Three arrangements of the parts; the hybrid choice (5.2) | Covered | ADR-005 |
| 5 | The three-attempts story; "code checks numbers, the LLM writes" (5.2, 5.9) | Covered | ADR-005 and ADR-006 |
| 6 | Structured, semi-structured and unstructured data; macro data (5.3) | Covered | Concept only, in section 14.1; the build uses API metrics and filing text |
| 7 | Trap 1: a 10-K table with units, negatives and footnotes (5.3) | Partial | `parse_amount` in `app/fin/data.py` (F2.1): `$`, commas, `(1,234)` as negative, `1.2B`, unit words, and refuses a bare `(1)` as a footnote. Since the open-items pass, a marker after an amount is dropped (`24,631 (1)` gives 24,631.0; test `test_a_footnote_marker_after_an_amount_is_dropped_and_the_amount_kept`). `(12)` alone is still read as a negative (section 14.6). Table extraction from HTML or PDF filings is out of scope: metrics come from the API, and filings give text only |
| 8 | Trap 2: fiscal calendars, "Q1 2024" means different months (5.3) | Added | `app/fin/fiscal.py` (F1.1), with the NVIDIA worked case in the tests |
| 9 | Five production rules for data (5.3): use APIs; score confidence per value; normalise units early; cache; clean data to the LLM | Partial | APIs: `live.py` (F2.2). Units: `ratios.to_millions`, `parse_amount` (F1.1, F2.1). Clean data to the LLM: `CompanyMetrics` JSON (F1.1). Per-value confidence: out of scope, because the API returns no source confidence and ADR-006 scores the run instead. Caching: out of scope, because v1 stores nothing (section 7) |
| 10 | Three ways to wire tools: direct, meta-tool, MCP (5.3) | Out of scope | Direct tools are built (row 21 to 23). The meta-tool and MCP are homework (rows 40 to 47) and Section 3 material |
| 11 | The project and its three decisions: raw client first, data sources, who checks (5.4) | Added | ADR-007 (LangChain instead of the raw SDK), `live.py` for the three sources, `validate.py` for checks by code |
| 12 | The map: seven tasks in three waves (5.4) | Added | `app/fin/waves.py` (F1.2), `app/fin/execute.py` (F3.1) |
| 13 | "All at once": asyncio gather and the waves timeline (5.4, 5.8) | Added | Threads per wave, not asyncio (ADR-005). The timing simulation itself is out of scope (row 14) |
| 14 | The interactive simulations: timeline, fiscal translator, task board, validator sandbox, monthly bill (5.3, 5.4, 5.8, 5.9, 5.12) | Out of scope | UI work. The same rules are tested in code (rows 8, 12, 30, 31) |
| 15 | Data models: TaskStatus, SubTask, ResearchPlan, CompanyMetrics, ValidationResult (5.5) | Added | `app/fin/models.py` (F1.2). `ResearchPlan` is `FinancePlan` and `PlanReply` |
| 16 | ResearchReport: a structured memo with fixed fields (5.5, 5.10) | Out of scope | The memo is Markdown with code-written status and confidence lines, by the existing decision in section 4 ("Memo format"). Recorded here so the reader sees it |
| 17 | The planner: JSON output, temperature 0, one call (5.6) | Added | `app/fin/plan.py` (F2.2); `get_llm(temperature=0.0)` in `app/core/llminfo.py` |
| 18 | The planner's six prompt rules (5.6) | Added | `PLANNER_RULES` in `app/fin/plan.py` (F2.2); the prompt test checks them |
| 19 | Refusals and empty replies from the planner (5.6) | Added | An empty or non-JSON reply raises `PlanError` (F2.2). There is no `refusal` field with LangChain, so the empty check replaces it |
| 20 | Save every plan to a log file (5.6, 5.12) | Out of scope | Section 7: v1 stores nothing. A plan log is a storage decision for the learner |
| 21 | Tool: get_financial_metrics, with the two-year rule and P/E only with positive EPS (5.7) | Partial | The parser is built and tested on the site's NVIDIA numbers (`parse_metrics`, F2.1). The live client `FinancialDatasetsClient` (F2.2) is **out of scope for the offline reference**: it needs a paid key and the network, and it is reference code that has never run |
| 22 | Tool: get_risk_factors from SEC EDGAR, Item 1A, contact email, about 10 requests a second (5.7) | Partial | `trim_risk_section` and `edgar_user_agent` (F2.1, tested). The live `EdgarClient` (F2.2) is **out of scope for the offline reference** (needs the network; never run). The rate gate is row 29 |
| 23 | Tool: search_financial_news with trusted publishers only (5.7) | Partial | `format_news` (F2.1, tested). The live `TavilyNews` with `include_domains` (F2.2) is **out of scope for the offline reference** (needs a paid key; never run) |
| 24 | A failed tool is recorded, never raised; FAILED leads to a gap and a re-plan (5.7, 5.8) | Added | `run_task` (F3.1); `test_fin_execute.py`; `test_fin_orchestrate.py` |
| 25 | The wave loop with the stuck-task break (5.8) | Added | `execute_plan` (F3.1); `test_fin_execute.py` |
| 26 | The task dispatch: thinking tasks, metrics, filings, news (5.8) | Added | `run_task` (F3.1). The company comes from the `ticker` field (row 27) when set, else from a name in the text |
| 27 | `extract_tickers` as a name lookup, and its upgrade to a ticker field (5.8) | Added | Open-items pass: `SubTask.ticker` (pattern: one to five capital letters) is read first by `tickers_for` in `execute.py`; a name lookup in `tickers_in` remains the fallback. A ticker outside the run's three companies fails the task with no call (`test_fin_execute.py`) |
| 28 | Gathering the SEC calls for one task instead of one by one (5.8) | Out of scope | The site lists it as a later upgrade. Calls for one task run in turn, through the rate gate |
| 29 | Rate limits: at most N calls in flight (asyncio.Semaphore) and a per-minute ceiling (5.8) | Added | `RateGate` (F3.1): a semaphore and a 60-second window with an injected clock |
| 30 | The validator is a checklist of plain Python rules, with three buckets (5.9) | Added | `validate_research` (F3.2) |
| 31 | The rules table: gross margin range, operating above gross, P/E, growth above 300%, negative margins not flagged (5.9) | Added | `_check_metrics` in `app/fin/validate.py` (F3.2); tests for each rule |
| 32 | Layered checks: ticker in an error text does not count as coverage (5.9) | Added | Coverage counts only parsed metrics forms (F3.2); `test_a_ticker_named_in_an_error_message_does_not_count_as_covered` |
| 33 | Store every intermediate result durably, for audit (5.12) | Out of scope | Section 7 rule: the app stores nothing. Revisit when runs are audited (section 14.6) |
| 34 | The synthesiser's folder, sorted findings and sticky notes from the validator (5.10) | Added | `build_synthesis_prompt` (F4.1) |
| 35 | Confidence computed in code, not by the model (5.10) | Added | `confidence_score` (F4.1): 100, less 15 per warning, 25 per gap, 50 per error; one warning gives 85% |
| 36 | The orchestrator: at most two re-plans, and the problems go into the next plan (5.10) | Added | `deep_search` and `MAX_REPLAN_ATTEMPTS = 2` (F4.2) |
| 37 | The three endings: one attempt, two attempts, three attempts with a lower score (5.10) | Added | `test_fin_orchestrate.py` (one, two and three attempts) |
| 38 | The lab with PydanticAI, with a free dry run through TestModel (5.11) | Out of scope | AGENTS.md requires LangChain or LangGraph for every model call (ADR-007). The dry run is `FakeListChatModel`, which the tests use |
| 39 | Choosing the model per step and the lab's `.env` names (5.11) | Covered | `.env.example` and section 4 ("Model") |
| 40 | Homework: dynamic peers chosen by the planner (5.11) | Out of scope | Homework the page marks as an extension |
| 41 | Homework: three- and five-year averages for history (5.11) | Out of scope | Homework |
| 42 | Homework: an analyst approval gate after planning (5.11) | Out of scope | Needs `interrupt()` and a checkpointer. ADR-005 names the condition that would bring it in |
| 43 | Homework: a browser tool for pages that block the API (5.11) | Out of scope | Homework; not a build item |
| 44 | Homework: a JSON export for a risk dashboard (5.11) | Out of scope | Homework; the memo is Markdown by the section 4 decision |
| 45 | Homework: wrap the tools as MCP servers (5.11) | Out of scope | Homework; Section 3 material |
| 46 | Homework: sub-agents with `create_deep_agent` (5.11) | Out of scope | Homework; a third-party framework that the lab does not require |
| 47 | Homework: a Claude skill that runs the agent (5.11) | Out of scope | Homework; not a build item |
| 48 | Production lesson 1: a sealed room per user (5.12) | Out of scope | No user data in v1 (section 7). The user-scope rule stays in section 7 |
| 49 | Production lesson 2: skills as Markdown files (5.12) | Out of scope | A design choice for the analysts' own method library; homework |
| 50 | Production lesson 3: durable storage of runs (5.12) | Out of scope | Same as row 33 |
| 51 | Production lesson 4: survive crashes with a workflow engine (5.12) | Out of scope | Section 12, item 6: a checkpointer is the stated revisit condition |
| 52 | Production lesson 5: a regression suite on every change, blocked above a 5% drop (5.12) | Partial | `regression_gate` and `score_metrics` (F4.2, F5.1); the 20 to 30 labelled questions are the learner's work in F5.1 |
| 53 | Production lesson 6: a small model for small jobs, 60 to 70% saving (5.12) | Out of scope | One model in v1, so the cost estimate in section 11 is for one model. The learner decides after the F5 measurements |
| 54 | Context management: summarise, file away, clear, sub-agent (5.12) | Partial | A cap on each filing's text (`trim_risk_section`, 6,000 characters) and a cap of 20 sources per run (section 4). The other four methods are out of scope: runs are short |
| 55 | Cost per run: about 28,000 tokens and about $0.15 (5.12) | Partial | Estimate for the Azure model in section 11 (news track). The finance track's estimate is in section 14.5. The measured number is F5.1 |
| 56 | Five ways to cut the bill (5.12) | Partial | Token cap per filing (added). Caching, shorter prompts, shared context and model tiering are out of scope (rows 9 and 53) |
| 57 | The monthly bill simulation (5.12) | Out of scope | Interactive simulation (UI) |
| 58 | Five quality dimensions: accuracy, completeness, structure, citations, consistency (5.12) | Partial | Accuracy: `score_metrics` against expected numbers. Completeness and consistency: the validator. Citations: sources are listed, but no per-claim link is written for the finance memo. Structure: an LLM judge, as the site suggests, is not built. Writing quality is a later step, after the number checks pass |
| 59 | The golden set of 20 to 30 checked questions, run on every change (5.12) | Partial | Scoring and the gate are built (row 52). The question set is the learner's F5.1 work |
| 60 | "Pretty is not the same as right" (5.12) | Covered | ADR-006: confidence and verdicts come from code, not from the formatting |
| 61 | Who else builds this (Dexter, AI Alliance, ai-hedge-fund, Fintool, AlphaSense, Google, Claude for Financial Services) (5.13) | Out of scope | Reading list, not a build item. The figures on the page are the companies' own and are not checked here |
| 62 | Investor personas: Damodaran, Graham, Ackman, Wood, Burry, Munger (5.13) | Out of scope | Not built. Persona views would be investment views, and DESIGN section 1 excludes investment advice |
| 63 | The disclaimer: nothing here is investment advice (page footer) | Covered | Section 1 ("Not in scope"); the synthesis rules forbid recommendations (`app/fin/synth.py`) |
| 64 | The worked formulas for growth, margins and P/E (5.4, 5.7) | Added | `app/fin/ratios.py` (F1.1); `test_fin_ratios_fiscal.py` checks the site's numbers |
| 65 | The 500-character question limit (site audit requirement; section 2, F1) | Added | `check_question` in `app/schemas.py` (P0), called by `run_research` and `deep_search` |
| 66 | The quiz, the recall questions and the four interview questions (wrap-up) | Covered | `STAGES.md` recall questions and phase-end blocks; section 13 and section 14.7 |
| 67 | Not a site item. A per-run cap on tool calls, shared by every re-plan (the site's token and cost budgets, section 5.12, is the nearest item) | Added | `CallCap` and `MAX_TOOL_CALLS = 24` in `app/fin/ratelimit.py`; `_tool_call` in `app/fin/execute.py` checks it before the rate gate. Three attempts of the seven-task plan make 21 calls, so the cap does not change the site's runs (`test_fin_ratelimit.py`, `test_fin_execute.py`) |

Counts (67 rows): **Covered 8**, **Added 24**, **Partial 12** (rows 3, 7, 9, 21, 22, 23, 52, 54, 55, 56, 58, 59), **Out of scope 23**. Every row has a file, a test, a section or a reason. Rows 21 to 23 became Partial in the open-items pass: their live halves are out of scope for the offline reference.

## 1. Problem framing

- **The ask:** turn one research question into a short, sourced memo. Example: "Is the fictional company Harbourline Payments credible on its Q3 guidance?" (fixture; all names are fictional).
- **Who asks:** an analyst who needs a memo they can check in minutes. The analyst reads the sources, not the model's opinion.
- **What good looks like:** every stated figure traces to at least two independent domains, from a fresh source. Anything weaker is withheld and counted. The run stops cleanly when its budget is spent, and the memo says so.
- **Not in scope:** investment advice, trading, personal data, any memory across runs, any UI.

## 2. Requirements

**Functional**

- F1. Accept one research question (text, up to 500 characters).
- F2. A planner asks the model for at most 5 sub-questions as JSON and validates them into a Pydantic model.
- F3. One search worker per sub-question, run in parallel with LangGraph `Send`.
- F4. Search sits behind an interface: `langchain-tavily` in production, a stub in tests.
- F5. Checks in plain Python: freshness window; duplicate URLs; duplicate domains counted once; at least two independent sources for each figure, where a syndicated copy (same normalised title, or same text hash) counts once; every figure in a model sentence must appear in an admitted source.
- F6. The memo writer cites sources as `[S1]`, `[S2]`. Citations must match admitted source ids.
- F7. Budget in plain Python: max searches, max pages, wall-clock limit. A limit stops the run cleanly and the memo says which limit. A run that ends past the wall-clock limit, for example after an in-flight call, has status `stopped: timeout`.
- F8. Output: Markdown memo, source list, withheld list, budget notes.

**Non-functional (targets)**

| Area | Target | How it is measured |
|---|---|---|
| Latency | p95 at or below 45 s for 5 sub-questions; hard stop at 90 s (`RESEARCH_TIMEOUT_S`) | wall-clock per live run, P7 |
| Cost | at or below $0.03 per run in model tokens, plus Tavily credits for at most 5 searches | token counts times price sheet, P7 |
| Figure traceability | 100% of kept sentences pass the number guard (asserted in offline tests) | pytest, plus a check on live output |
| Corroboration | at least 90% of kept sentences judged correct by a human on 20 live questions | labelled live run, P7 |
| Freshness | 100% of admitted sources inside the window | pytest and live output |
| Reliability | one failed search does not fail the run | `test_fanout.py` |
| Retention | the app stores nothing; the question and source text leave the process only to the model endpoint and the search provider | code review; provider terms checked before live use |
| Secrets | keys only in environment or `.env`; never logged; errors record the exception type only | code review |

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Here | Status |
|---|---|---|
| `api/core/llminfo.py`: `ChatAnthropic` through the Azure base URL, `_env`, `ValueError` on missing config | `app/core/llminfo.py` with `get_llm(max_tokens)`. No `enquire_llm` (nodes receive the model through `Deps`, so tests inject a fake) and no `get_embeddings` (no vectors in v1) | changed |
| `api/bots/trip_buddy/graph.py`: `StateGraph`, nodes, factory `build_trip_graph(checkpointer, store)` with injected dependencies | `build_research_graph(deps)`; the `Deps` dataclass carries the model, search tool, budget and clock | reused (pattern) |
| `TypedDict` state | `ResearchState` with `operator.add` reducers, because parallel workers write to the same keys | changed |
| Pure-Python maths and checks (no LLM for money) | Figure guard, dedupe and freshness are plain Python | reused (principle) |
| Pydantic for contracts | `ResearchPlan`, `SearchHit`, `Source`, `Withheld`, `MemoCheck` | new here |
| Hybrid RRF retrieval, `eval_rag.py` | not used: no corpus, at most 20 sources per run | not used |
| `interrupt()`, Postgres checkpointer, `BaseStore` | not used: no human approval step; a failed run is re-run from the question | not used |
| FastAPI router with SSE | not in v1; the CLI `python -m app.run` is the entry point | not used |
| Booking payload hash | no side-effecting writes in v1 | not used |

## 4. Decisions and trade-offs

| Decision | Alternatives | Chosen | Why |
|---|---|---|---|
| Parallel search | `asyncio.gather` in one node; one fixed node per sub-question | LangGraph `Send` with one payload per sub-question (ADR-001) | The count is known only after planning. Each branch is a visible step. Reducers make fan-in explicit. |
| Planner output | tool calling or `with_structured_output`; free text | JSON text parsed by `ResearchPlan.model_validate_json` (ADR-003) | Runs offline with `FakeListChatModel` and works with any chat model. |
| Figure check | LLM judge over each sentence; no check | Regex and `Decimal` in code, sentence-level withholding (ADR-002) | Deterministic, free, testable offline. A judge is slower and can be wrong in ways we cannot test. |
| Derived figures (growth %, differences) | allow them and compute them in code | Not allowed in v1 | Keeps the rule simple: every figure is copied from a source. Revisit in section 12. |
| Domain independence | public-suffix list (eTLD+1); last two host labels | Last two host labels | No extra dependency. Known limits in section 12 and ADR-002. |
| Syndicated copies | Similarity score (shingles, embeddings); a source-of-origin field from the search provider; exact keys | Exact keys per figure: the normalised title, or a hash of the normalised text (`copy_keys`, `independent_domains`) | Deterministic and testable offline. Misses near-copies, so it is partial (section 12, item 2). |
| Freshness | no check; date window | Window of `RESEARCH_MAX_AGE_DAYS` ending at `RESEARCH_AS_OF`; undated and future dates dropped | Stale or undated evidence must not support a memo. Drop counts appear in the memo. |
| Search provider | Tavily via `langchain-tavily`; Bing grounding in Foundry; DuckDuckGo | `langchain-tavily` (named in the brief) | One call returns URL, text and, with `topic="news"`, a date. Azure option kept in section 12. |
| Storage | pgvector; SQLite; none | None in v1 | Runs are short and stateless. At most 20 sources per run, so no vector search is needed. |
| Budget | limits in the prompt; hard thread kill on timeout | Plain-Python `Budget`, checked between steps, injected clock (ADR-004) | A model must not set its own limits. Tests reach the deadline without sleeping. |
| Checkpointer | Postgres checkpointer | None in v1 | No interrupts. A failed run is re-run from the question, and no step has side effects. |
| Memo format | free text; JSON | Markdown with `[S#]` ids and code-written status lines | Readable for the analyst. The ids let the guard check citations. |
| Model | Azure Haiku through `ChatAnthropic` | Same as Trip Buddy | The learner's stack; one helper, `get_llm`. |

## 5. Architecture

```mermaid
flowchart LR
    Q["Question"] --> P["plan: LLM JSON, max 5 sub-questions"]
    P -->|"Send, one per sub-question"| W["search_worker x N, parallel"]
    P -->|"plan failed"| F["finalize"]
    W --> C["collect: dedupe, freshness, source ids"]
    C -->|"no sources"| F
    C -->|"sources admitted"| D["write: LLM draft with S-ids"]
    D --> F["finalize: number guard, memo, budget lines"]
    F --> R["RunResult: memo, sources, withheld"]
```

Components (all under `code/app/`):

- `config.py`, `budget.py`: environment settings; `Budget` dataclass and `expired()`.
- `core/llminfo.py`: `get_llm()`, the only place that knows the provider.
- `schemas.py`: Pydantic contracts.
- `tools/search.py`: `SearchTool` protocol, `parse_results`, `TavilySearchTool`.
- `checks/sources.py`: `normalize_url`, `domain_of`, `window_reason`, `admit`, `copy_keys`, `independent_domains`.
- `checks/numbers.py`: `numbers_in`, `split_sentences`, `check_memo`.
- `graph/deps.py`, `graph/state.py`: run dependencies and graph state.
- `graph/plan.py`, `graph/workers.py`, `graph/collect.py`, `graph/write.py`, `graph/finalize.py`: one node each.
- `graph/build.py`: graph wiring.
- `run.py`: `run_research()` (used by tests and the CLI) and `build_default_deps()` (live only).

## 6. State and contracts

**Graph state** (`ResearchState`; each key has one writer, except the reducer keys):

| Key | Writer | Type and reducer |
|---|---|---|
| `question`, `started_at` | run start | `str`, `float` (clock reading) |
| `plan_error` | plan | `str or None` |
| `sub_questions` | plan | `list[str]`, at most `min(max_searches, max_pages)` |
| `hits` | workers | `list[SearchHit]`, `operator.add` |
| `searched`, `errors` | workers | `list[str]`, `operator.add` |
| `budget_notes` | plan, workers, write | `list[str]`, `operator.add` |
| `dropped`, `sources` | collect | `dict[str, int]`, `list[Source]` |
| `draft` | write | `str or None` (None when the wall-clock limit is spent) |
| `withheld`, `memo`, `status` | finalize | `list[Withheld]`, `str`, `str` |

**Send payload** (`WorkerInput`): `sub_question: str`, `quota: int` (`max_pages // n`), `started_at: float`.

**Contracts** (`schemas.py`): `ResearchPlan` (1 to 5 non-empty strings, extra fields forbidden); `SearchHit` (http(s) URL, title, text, optional date); `Source` (a hit plus `id` such as `S1` and `domain`); `Withheld` (sentence and reason: `not_in_sources` or `needs_two_domains`); `MemoCheck` (kept sentences, withheld list, unknown citation ids).

**Output** (`RunResult`): `memo` (Markdown), `sources`, `withheld`, `budget_notes`, `status`.

**Memo layout:** Question; Status (`complete`, `stopped early by the budget`, `stopped: timeout`, `no usable sources were found`, or `failed`; `stopped: timeout` is set when the wall-clock limit has passed by the time the memo is rendered, even if the memo is complete); As of and window; Findings (kept sentences only); Withheld for review (counts and reasons, no figures); Sources (`[S#]`, domain, date, URL); Budget and checks (searches, pages, drops, stop notes, search errors, unknown citations).

**Scope of the number guard:** it checks the model's sentences. The header, source list and budget lines are generated by code from run data. They are labelled as system output and are not checked.

## 7. Data and memory

- **v1 stores nothing.** Each run lives in graph state and is returned to the caller. Nothing is written to a database or a file.

| Data | Where | Lifetime | Scope |
|---|---|---|---|
| Question | graph state | one run | none (no user identity) |
| Search hits, sources | graph state | one run | none |
| Memo | return value | one run | none |

- **User scope:** none in v1. If per-user memory of past research is added later, `user_id` comes from the authenticated request into the graph config (never from the model), and every query filters on it. This follows the Trip Buddy invariant.
- **Retention:** this app keeps nothing. The model endpoint and the search provider keep whatever their own terms say. Check those terms before a live run.

## 8. Security and isolation

- **No ids from the model.** The model writes sub-questions and memo text only. It never chooses budgets, page quotas, URLs to fetch, or source ids. Source ids come from code.
- **Search queries are text.** Sub-questions are sent to the search provider as query strings. Nothing in the model's reply is executed.
- **Untrusted source text.** Web text can try to instruct the model (prompt injection). Mitigations: sources are labelled as data in the writer prompt, the writer must cite ids, and any figure the model inserts still has to appear in two independent domains. Wording can still be pushed by injected text, so an injection fixture is planned in P6.
- **Secrets.** Keys come from the environment or `.env`. `.env.example` lists names only. Errors record `type(exc).__name__`, not the message, so provider error text is not stored in the memo.
- **Outbound calls.** Only the Azure AI Foundry endpoint and the Tavily API.

## 9. Failure modes

| Failure | Handling | Proof |
|---|---|---|
| Planner returns prose, bad JSON, or 6 sub-questions | `PlanError`; the run ends as `failed`, with no searches | `test_planner.py` |
| One search call raises (outage, rate limit, bad key) | Worker records `Search error`; other workers' results still count | `test_fanout.py` (one failed search) |
| Provider returns more hits than the page quota | Worker trims to its quota | `test_budget_run.py` (quota) |
| Planner proposes more sub-questions than the search cap | Plan is cut to the cap; memo says `stopped early` | `test_budget_run.py` (search cap) |
| Wall-clock limit spent | Checked before planning, before each search, and before writing; memo says so. A run that ends past the limit has status `stopped: timeout` | `test_budget.py` (wall-clock) |
| Same URL twice (tracking parameters, trailing slash) | Dropped and counted as `duplicate_url` | `test_sources.py` |
| Several articles from one domain | Count as one independent domain | `test_numbers.py`, `test_sources.py` |
| Stale, future or undated source | Dropped with a count | `test_sources.py` (window boundaries) |
| Model writes a figure no admitted source contains | Sentence withheld as `not_in_sources` | `test_numbers.py`, `test_end_to_end.py` |
| Model writes a figure from one domain only | Sentence withheld as `needs_two_domains` | `test_numbers.py` |
| Model cites a source id that does not exist | Id listed as unknown; it does not count as support | `test_numbers.py` |
| No fresh source at all | No draft is written; memo says `no usable sources were found` | `test_end_to_end.py` |
| Same figure in two units (`1.2 billion` and `1,200 million`) | Withheld: a false negative, on the safe side | Known gap, listed in section 12 |
| Figure written in words (`twelve`) | Not checked; treated as no figure | Known gap, listed in section 12 |
| Syndicated copy of one story on a second domain (same normalised title, or same text hash) | Counted once for the two-source rule | `test_numbers.py` (syndicated title, syndicated text) |
| Source text tries to instruct the model | Sources labelled as data; any inserted figure still needs two domains | Untested; planned in P6 |
| Process restart mid-run | Nothing persisted; re-run from the question; no side effects | Untested by design (no checkpointer) |
| Two runs at once | No shared mutable state; each run has its own graph state | Untested; P6 adds the test |
| In-flight search call runs past the limit | The search call is capped at `TOOL_TIMEOUT_S` (default 20 s) by `call_with_timeout` in `app/tools/search.py`; a call past it raises `ToolTimeoutError`, which the worker records as an error. Python cannot kill the call, so the helper thread is abandoned, not cancelled. Finalize then sets status `stopped: timeout` if the run is past its limit | `test_timeouts.py` (search and news time out with a fake slow tool); `test_budget.py` (in-flight overrun, with a fake clock). Real timeout behaviour: untested (P7) |
| A model call hangs | Each model call has `timeout=LLM_TIMEOUT_S` (default 60 s) on `ChatAnthropic`. The SDK raises `APITimeoutError`; the planner or writer run ends with that error, and the finance worker records `ERROR: APITimeoutError`. The SDK also retries (`max_retries`, default 2), so the worst case is about three times the timeout | `test_timeouts.py` (value reaches the model; bad values refused). The SDK retry path: untested |
| A finance HTTP call hangs | Each request to Financial Datasets and EDGAR has `TOOL_TIMEOUT_S` (httpx timeout, applied per connect, read, write and pool step). The task is recorded as `FAILED` | `test_timeouts.py` (clients use the limit; bad values refused) |
| Cross-user access | No user data in v1 | Not applicable until user memory exists |
| Money drift | No money in v1; cost is estimated by hand in section 11 | Not applicable |

## 10. Evaluation plan

**Offline (pytest, no network, no keys): 143 test functions, 162 collected items, after the per-call timeout pass (`test_timeouts.py`, 15 functions, 19 items).** Run with `python -m pytest -q -p no:cacheprovider` from `code/`. Run on 28 Nov 2026 in a clean Python 3.12 venv: 162 passed (before the timeout pass: 143 passed). Earlier counts in this section (107 functions) are from 27 Nov and are superseded.

_Review pass, 26 Nov 2026: 31 before, 35 now. Added three syndication tests (`test_numbers.py`) and one in-flight overrun test. Fix pass, 27 Nov 2026: budget tests split into `test_budget.py` (Phase 0) and `test_budget_run.py`; question limit test added; finance track tests added (section 14.8)._

- Planner: valid JSON, fenced JSON, 6 sub-questions rejected, prose rejected, injected model used.
- Fan-out: one search per sub-question; one failed search does not fail the run.
- Figure guard: kept when cited from two domains; withheld when absent from all sources; withheld when from one domain; duplicate domains counted once; unknown ids reported; number normalisation; quarter labels and ids are not figures; syndicated copies count once, and different stories still count twice; sentence splitting.
- Sources: tracking parameters; drop counts; same-domain count; `www` and subdomains; freshness window boundaries; fixture domains match URLs.
- Budget: search cap; wall-clock stop; page quota trim; zero limits rejected; in-flight overrun ends as `stopped: timeout`.
- End to end on the fixture: 3 admitted sources, 1 kept sentence, 4 withheld; no fresh source ends the run cleanly.
- Model factory: missing settings raise `ValueError`. Tavily: parse rules, date formats, missing key.

**Live evals (after the learner runs them, phases P6 and P7):**

| Metric | How | Target (not yet measured) |
|---|---|---|
| Figure traceability | figures in live memo found in cited admitted sources | 100% |
| Corroboration | human marks each kept sentence correct or not, on 20 questions | at least 90% correct |
| Withheld rate | withheld / (kept + withheld) sentences | recorded, no target yet |
| Citation validity | unknown ids per run | 0 |
| Freshness | admitted sources inside the window | 100% |
| Latency | wall-clock per run, p50 and p95 | p95 at or below 45 s |
| Cost | model tokens times price, plus Tavily credits, per run | at or below $0.03 |
| Injection | fixture with "ignore the rules" text in a source | no unsupported figure in the memo |

The 20 live questions are about public companies and events. The learner labels 2 or more expected sources for each question before the run.

## 11. Cost and latency budget

Estimates only. Replace them with measured token counts in P7.

| Step | Calls per run | Input tokens (est.) | Output tokens (est.) | Notes |
|---|---|---|---|---|
| Planner | 1 | about 250 | about 120 | question plus instructions |
| Writer | 1 | about 1,200 | about 350 | up to 5 sources of about 150 words, plus instructions |
| Search | up to 5 | n/a | n/a | Tavily credits per call; check the plan |

- **Cost per run** = (input tokens × input price + output tokens × output price) + searches × credit price. Prices come from the Azure price sheet on the run day. Record the result in P7.
- **Latency (estimate):** planner 2 to 4 s; workers 3 to 6 s in parallel, so the slowest one sets the time; writer 4 to 8 s. Typical total 10 to 20 s. p95 target 45 s. Hard stop 90 s.

## 12. Open questions

**Decided (per-call timeouts, offline-tested, 28 Nov): reference default; learner may change.**
- `LLM_TIMEOUT_S` (default 60) is passed as `timeout=` to `ChatAnthropic` in `app/core/llminfo.py`, the only model factory. It applies to every planner, writer and finance thinking call.
- `TOOL_TIMEOUT_S` (default 20) caps each Tavily search and news call through `call_with_timeout` (`app/tools/search.py`). langchain-tavily sends its request with `requests.post` and no timeout, so the cap is enforced in our code, not by the library. It also caps each request of the finance HTTP clients (`app/fin/live.py`, httpx `timeout=`).
- Both must be a finite number above 0. A zero, negative, `nan`, `inf` or non-number value raises `ValueError` that names the variable, at start-up, before any call. No fallback value is used.
- What the timeout does not do: a timed-out search thread is abandoned, not cancelled, so its socket may stay open until the OS gives up; httpx and the SDK apply the limit to each socket step, so a slow response that keeps trickling can run longer than the number; the SDK retries a timed-out model call twice by default. The worst case for one model call is about three times `LLM_TIMEOUT_S`. Setting `max_retries=0` would stop the retries; that trade-off (fewer retries against more transient failures) is the learner's call and is not made here.
- Still open: no live run has shown what 20 s and 60 s do to real latency (section 11 estimates a typical run at 10 to 20 s).

**Decided 28 Nov: reference default; learner may change.**
- Page cap: `collect` admits at most `budget.max_pages` sources, newest first; the rest are counted as `page_cap` in the dropped counts (`app/graph/collect.py`, `apply_page_cap`). This closes the news track's page cap, which section 14.6 item 2 had left open for the finance track.
- Bare parenthesised number, such as `(12)` with no `$`, comma, decimal or unit: read as POSITIVE 12 by default. It is negative only when the caller passes `accounting_row=True` (`app/fin/data.py`, `parse_amount`). A `$` or a comma keeps the accounting negative, as before. The footnote refusal is removed; a marker after an amount is still dropped.
- Re-plan cost accounting: cost = attempts times (model tokens times price, plus searches times credit) (`app/cost.py`, `run_cost`). Each re-plan searches again, so cost scales with attempts. The "keep successful results" upgrade is still open (item 4 below).
- Golden set: a first set of 10 fictional questions with expected facts, stored as `code/tests/fixtures/golden_set.json`. Each expected fact must appear in two independent domains (tests in `code/tests/test_golden_set.py`). The learner's 20 to 30 real labels are still F5.1 work.
- Storage: the decision says "storage stays SQLite". Section 1 says "Storage: None in v1", and the golden set is a JSON fixture. No SQLite database was added. The coordinator should confirm which reading is meant.

1. **Domain independence.** The last-two-labels rule is wrong for public suffixes such as `.co.uk`. Different publishers collapse into one "domain", which is safe but too strict. A public-suffix list fixes it, at the cost of a dependency.
2. **Syndication (partly fixed).** Copies with the same normalised title, or the same hash of normalised text, count as one source for the two-source rule (`copy_keys` and `independent_domains` in `checks/sources.py`; tests in `test_numbers.py`). Still open: near-copies, such as a reworded title, a site name added to the title, or text that differs by a sentence, still count as two sources. This is the most serious remaining gap in the guard. Generic titles such as "Update" can also merge two stories; that withholds a figure, so it errs on the safe side. Options: a text-similarity score, or a "source of origin" field from the search provider.
3. **Derived figures.** Growth percentages and differences are banned in v1. Allowing a code-computed figure with a visible formula line would add real analyst value. It would need its own check.
4. **In-flight timeouts (per-call limit added; overrun now bounded by the tool limit).** The wall-clock check still runs between steps. A search that starts before `RESEARCH_TIMEOUT_S` now stops at `TOOL_TIMEOUT_S` (default 20 s), so the overrun is at most that value plus the time to reach the next check. Model calls stop at `LLM_TIMEOUT_S` (see the decision block above). When a call is cut, finalize sets status `stopped: timeout` if the run is past its limit (test: `test_budget.py`, in-flight case; `test_timeouts.py`, per-call cut). Still open: the abandoned thread, the SDK retries and the per-socket-step limit (see the decision block). Option not taken: move the run to async with cancellation.
5. **Dates.** Tavily returns `published_date` only for some topics. Results without dates are dropped as undated. P7 measures how often this happens.
6. **Persistence.** If runs grow past a request timeout, add a checkpointer and run in the background. Until then, a run is re-run from the question.
7. **Azure option.** Foundry Agent Service with Bing grounding could replace Tavily. Decide after P7 numbers. AZURE_REPLACEMENTS.md lists this as a Foundry area (very high priority for agent hosting).

## 13. Senior interview questions

1. **Why `Send` with reducers instead of `asyncio.gather` inside one node?**
   *Hint:* the count is known only after planning, so a fixed graph does not fit. `Send` makes each branch a visible step with its own input. Reducers such as `operator.add` make fan-in explicit, so no two workers write to the same dict. Say what you give up: no per-branch retry in v1.
2. **Your figure guard is a regex. Where does it fail?**
   *Hint:* it misses figures written in words ("twelve"). It treats `1.2 billion` and `1,200 million` as different figures, which is a false negative on the safe side. Dates and footnote numbers can be false positives. Measure with a labelled set. Say when a judge model would be worth its cost.
3. **A search call is in flight when the deadline passes. What happens, and what would you change?**
   *Hint:* Python cannot safely kill a blocking call, so the run overruns by one call. Now each search is capped at `TOOL_TIMEOUT_S` (20 s) and each model call at `LLM_TIMEOUT_S` (60 s), so the worst overrun is about the larger of them, plus SDK retries (about three times for a model call). Say why the library's own timeout was not enough (langchain-tavily sets none), and what an abandoned thread costs.
4. **Two outlets publish the same wire story. Does your "two independent domains" rule hold?**
   *Hint:* no, not for copies on another domain. The code now merges exact copies (same normalised title, or same text hash), but near-copies still pass, so the fix is partial. A similarity check or a source-of-origin field would finish it. The last-two-labels rule also fails for `.co.uk`. Say which error you would rather make, and why.

## 14. Finance track (site Section 5, "Deep Search")

Added 27 Nov 2026. Code in `code/app/fin/` (16 modules, each under 100 lines), tests in `code/tests/test_fin_*.py`. The news track's budget, model factory and Tavily tool are reused. Nothing here is run yet. The live tools are out of scope for the offline reference (section 14.6, item 8).

### 14.1 The question and the design in one picture

The site's question: "Analyze NVIDIA's financial performance and competitive position ... Compare with AMD and Intel on revenue growth, profitability, and key risk factors. Produce a structured investment research memo." The build turns it into seven tasks, runs them in dependency waves, checks the numbers in code, re-plans at most twice with the problems, and writes a memo with code-written status and confidence lines.

```mermaid
flowchart TD
    Q["Question (check_question: 1 to 500 characters)"] --> P["plan_finance: JSON task graph, at most 7 tasks"]
    P --> W["execute_plan: waves. Tasks 1-5 (tools), then 6 (LLM), then 7 (LLM)"]
    W -->|"each tool call"| G["RateGate: 4 in flight, 60 per minute"]
    W --> V["validate_research: errors, warnings, gaps"]
    V -->|"gaps or errors, attempts left (max 2 re-plans)"| P
    V -->|"no errors"| S["synthesize: model writes the memo; code adds status and confidence"]
    V -->|"errors"| B["memo withheld, status blocked"]
```

### 14.2 Components

| File | Role | Phase | Offline test |
|---|---|---|---|
| `app/fin/waves.py` | `waves_of`: Kahn's algorithm, cycles rejected | F1.2 | `test_fin_graph.py` |
| `app/fin/models.py` | `TaskStatus`, `SubTask`, `PlanReply`, `FinancePlan`, `CompanyMetrics`, `ValidationResult` | F1.2 | `test_fin_graph.py` |
| `app/fin/ratios.py` | `pct`, `growth_pct`, `pe_ratio`, `to_millions` (Decimal, half-up, None for unknown) | F1.1 | `test_fin_ratios_fiscal.py` |
| `app/fin/fiscal.py` | fiscal year months, quarter labels, dominant calendar year | F1.1 | `test_fin_ratios_fiscal.py` |
| `app/fin/plan.py` | planner prompt, `parse_finance_plan`, `plan_finance`, `reply_text` | F2.2 | `test_fin_plan.py` |
| `app/fin/data.py` | `parse_metrics`, `parse_amount`, `trim_risk_section`, `format_news`, `edgar_user_agent` | F2.1 | `test_fin_data.py` |
| `app/fin/live.py` | `FinancialDatasetsClient`, `EdgarClient`, `TavilyNews` (httpx and langchain-tavily) | F2.2 | `test_fin_live.py` (keys only) |
| `app/fin/ratelimit.py` | `RateGate`: concurrency slots and a 60-second window, injected clock and sleep; `CallCap`: the per-run tool-call cap (open-items pass) | F3.1 | `test_fin_ratelimit.py` |
| `app/fin/execute.py` | `ExecContext` (with its `CallCap`), `tickers_for`, `run_task`, `execute_plan` (waves, thread pool, wall-clock stop) | F3.1 | `test_fin_execute.py` |
| `app/fin/validate.py` | `validate_research`: the three buckets and the coverage rule | F3.2 | `test_fin_validate.py` |
| `app/fin/synth.py` | `build_synthesis_prompt`, `confidence_score`, `synthesize` | F4.1 | `test_fin_orchestrate.py` |
| `app/fin/orchestrate.py` | `deep_search`: the re-plan loop, status, render | F4.2 | `test_fin_orchestrate.py` |
| `app/fin/evalgate.py` | `score_metrics`, `metric_matches`, `regression_gate` | F4.2 | `test_fin_evalgate.py` |
| `app/fin/run.py` | `build_live_context`, `main` (`python -m app.fin.run "question"`) | F5.1 | not run (keys) |

### 14.3 Contracts and rules

- `SubTask.status` starts as `pending` and only `execute.py` changes it. The planner's own status is reset in `parse_finance_plan`.
- `SubTask.ticker` is optional. When set, it names the company and must be one of the run's tickers. Every tool call passes `CallCap` first, then the rate gate, so a refused call sends nothing.
- `PlanReply` checks the graph once: unique ids, no self-dependency, no unknown dependency, no cycle (`waves_of`), at most seven tasks.
- `CompanyMetrics` is the only form the validator reads. A news text, an error text (`ERROR: RuntimeError`) or a thinking-task text never counts as coverage.
- Money is `Decimal` in $ millions. Ratios are percentages to one decimal place. A loss has no P/E. An unknown value is `None`.

### 14.4 Failure modes (finance track)

| Failure | Handling | Proof |
|---|---|---|
| Planner reply is empty, prose, or not the plan shape | `PlanError`; status `failed: ...; no searches were run` | `test_fin_plan.py`, `test_fin_orchestrate.py` |
| Planner adds a status or an unknown key | Status reset to pending; unknown keys rejected | `test_fin_plan.py` |
| Plan has a cycle, a missing dependency, or eight tasks | Rejected by `PlanReply` before any tool call | `test_fin_graph.py` |
| A metrics or filing call raises (401, 404, 429, 500, bad CIK) | Task `FAILED`, output `ERROR: <type name>`; dependants stay pending; a gap | `test_fin_execute.py` |
| Provider down all day | Three attempts, then a memo that lists the four gaps; confidence 0% | `test_fin_orchestrate.py` |
| Impossible margin (gross above 100%, or operating above gross) | Error; the memo is withheld; status `blocked` | `test_fin_validate.py`, `test_fin_orchestrate.py` |
| P/E above 150 or growth above 300% | Warning; the memo carries it; confidence falls 15 points | `test_fin_validate.py` |
| Ticker named only in a news or error text | Not covered; a gap | `test_fin_validate.py` |
| Rate limit reached | `RateGate` waits for the window; no call is dropped | `test_fin_ratelimit.py` |
| Tool-call cap reached (24 per run, across re-plans) | `ToolCapReached` before the request; task `FAILED`, `ERROR: ToolCapReached`; a gap | `test_fin_execute.py`, `test_fin_ratelimit.py` |
| Ticker not one of the run's companies | Task `FAILED` (`ERROR: ValueError`) before any call | `test_fin_execute.py` |
| Wall-clock limit passes before a wave | The wave is not run; the memo notes it; pending tasks are gaps | `test_fin_execute.py` |
| Filing without Item 1A, or a filing with only a table of contents | `ValueError`, recorded as a failed task | `test_fin_data.py` |
| Field names differ from the sample | `KeyError` or `ValueError` in the parser; caught as a failed task; checked on the first live run | Untested live (section 14.6) |
| Question over 500 characters or empty | `ValueError` before any call | `test_question_limit.py`, `test_fin_orchestrate.py` |

### 14.5 Cost and latency (estimate, not measured)

Estimate for the Azure model, to replace with measured counts in F5.1. Token counts are rough and follow the same method as section 11.

| Step | Calls | Input tokens (est.) | Output tokens (est.) |
|---|---|---|---|
| Planner (`plan_finance`) | 1 (plus up to 2 re-plans) | about 400 | about 350 |
| Compare task (6) | 1 | about 1,500 (three metric forms) | about 250 |
| Draft task (7) | 1 | about 6,000 (three filing extracts of up to 6,000 characters, plus news) | about 600 |
| Synthesis | 1 | about 6,000 | about 700 |
| Tools | 3 metrics (2 HTTP each), 3 filings (3 HTTP each), 1 news | n/a | n/a |

- **Cost per run** = input tokens times the input price, plus output tokens times the output price, times the number of attempts, plus the tool credits. The attempts multiply the model cost, so a run with two re-plans costs about three times the planning and fetching work. Use the Azure price sheet on the run day.
- **Latency (estimate):** wave 1 is set by the filing calls, which run one after another for each company (about 10 to 15 s); wave 2 about 3 s; wave 3 about 6 s; synthesis about 6 s. Typical total 25 to 35 s. The site says "about 30 s". The target is p95 at or below 45 s, set by us. Measure it in F5.1.
- **Budget:** the finance track applies the wall-clock limit (`RESEARCH_TIMEOUT_S`, default 90 s) and the tool-call cap (`MAX_TOOL_CALLS = 24` per run, added in the open-items pass). The news track's search and page caps are not applied here (open item 2).

### 14.6 Open items

1. **Live field names.** `fiscal_year`, `period_end` and the Financial Datasets snapshot keys are assumed from the site's sample. Print one raw response per endpoint on the first live run and fix `data.py` if they differ.
2. **Per-run caps. Tool calls: closed in the open-items pass.** The news track's page cap is closed in section 12 (28 Nov). `CallCap` (`MAX_TOOL_CALLS = 24`) counts every tool call of one run, across re-plans, and refuses a call before it is sent (`ToolCapReached`, recorded as `ERROR: ToolCapReached`). Three attempts of the seven-task plan make 21 calls, so the cap leaves the site's runs unchanged. The constant is in code, not an environment variable, so it is changed in one place. **Page cap: open.** The finance track still has no page cap; add one when a live run shows the cost.
3. **Ticker field. Closed in the open-items pass.** `SubTask.ticker` (one to five capital letters, or null) is read first by `tickers_for`. A ticker outside the run's three companies fails the task with no call. The name lookup stays as the fallback for tasks without a ticker.
4. **Re-plan cost (accounting closed 28 Nov; the upgrade is open).** `run_cost` in `app/cost.py` multiplies each attempt's tokens and searches by the attempt count (tests in `tests/test_cost.py`: three attempts cost three times one). Every attempt still fetches again. Keeping the successful results across attempts (the site's upgrade) would cut the searches, and it is not built.
5. **Footnote markers (closed 28 Nov, reference default).** A marker after an amount is dropped, so `24,631 (1)` reads as 24,631. A bare `(12)` reads as positive 12 unless the row is an accounting row (`parse_amount(..., accounting_row=True)`, tests in `tests/test_fin_data.py`). A `$` or a comma keeps the accounting negative. Confirm the rule on the first live filing check. Table extraction from HTML or PDF filings is not built.
6. **Durable runs.** No storage in v1. A plan log, an audit trail and a golden-set result store need a decision about where data lives (section 7).
7. **Golden set.** The 20 to 30 labelled questions are the learner's work (F5.1). The gate and the scoring are built and tested.
8. **Live path: out of scope for the offline reference.** `live.py` (the Financial Datasets, EDGAR and Tavily clients) and `run.py` need paid keys and the network, and they have never been called. Only their fail-fast checks and the parsers in `data.py` are tested. The live route names, the EDGAR JSON fields and the Tavily `include_domains` argument need a first-run check by the learner when the keys are set, and the stage guide says so (`STAGES.md` F5.1).

### 14.7 Senior interview questions (finance track)

1. **Why are the waves plain Python and not a LangGraph loop?**
   *Hint:* a re-plan edge would re-run the fan-out, so the reducers would need a reset per attempt. A dependency rule is one `if` that a test can read. Say what you give up: no traces per wave and no checkpointer (ADR-005).
2. **The validator says a ticker is missing because its news article says the ticker. Is that a bug?**
   *Hint:* no. Coverage counts parsed metrics only. A news article or an error text can name a ticker, and the site's trap is exactly that (`test_a_ticker_named_in_an_error_message_does_not_count_as_covered`).
3. **Your confidence is 85%. What does that number mean?**
   *Hint:* it is a count of checks passed, not a probability. One warning costs 15 points by a rule written in code (ADR-006). Ask what you would need to calibrate it, and name the labelled set.
4. **A tool is down all day. Walk through what the reader gets.**
   *Hint:* three attempts, each with the gaps in the next plan. The memo still writes, with status `partial` and the four gaps listed. An impossible number instead blocks the memo. Say why errors and gaps are treated differently.

### 14.8 Test count

Finance track: 78 test functions (`def test_` in the ten `test_fin_*.py` files, recounted by grep on 27 Nov). News track and shared tests: 50 test functions in the other files. Total: 128 functions. The collected-item count (parametrized cases) has not been recounted, and no run has been made. Before that pass the counts were 68 finance functions and 107 in total.

