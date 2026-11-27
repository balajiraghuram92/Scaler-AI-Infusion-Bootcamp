# p02 Finance Part 1: earnings-call summariser to a three-agent trade call

Course reference: AI agents in finance, Parts 1 and 2 (Project 2 page, `AWS-Capstone/finance-section-1/`). Written 26 Nov 2026. Scope fix pass 27 Nov 2026 (see the scope table below).
Learner design this follows: `excersices/Lab-project/Practice/docs/finance-agent/DESIGN.md` and `PHASES.md`.

> Educational project. All company data is **fictional** (Blue Harbor Logistics Ltd). Not investment advice. Trade calls are printed, never sent to a broker.

## Scope from the site page

Source: `balajiraghuram92.github.io/AWS-Capstone/finance-section-1/index.html` (the full page). Each row is a deliverable, lab, check, or concept on that page. "Covered" names the file and phase. "Out of scope" gives the reason. Phases refer to `docs/PHASES.md`. Counts: **48 rows: 36 covered (S11 and S40 in part), 12 out of scope with a reason.** Second audit (28 Nov scope check against the STAGES text): S3, S7, S17 and S46 moved to out of scope because the STAGES do not teach them; S11 and S25 corrected. Rows marked `†` need live infrastructure.

| # | Site item | Where we cover it | Status |
|---|---|---|---|
| S1 | Start here, Setup: keys table (OpenAI, FMP, Google, Hugging Face) | Azure keys only: `.env.example`, `core/llminfo.py` (ADR-004) | Out of scope: learner decision (ADR-004) |
| S2 | Setup: install command (openai, yfinance, financetoolkit, chromadb, llama-index, torch) | `code/requirements.txt` (langchain, langgraph, yfinance only) | Covered (replaced: ADR-004) |
| S3 | Why `await`: async in a `.py` file | Graph runs synchronously; `invoke` is used in `cli.py` | Out of scope: a batch run does not need async; the page's `await` lesson is for notebooks |
| S4 | Two habits: one fresh kernel per lab, outputs vary | Code README "Live run" and "Verify" notes | Covered by reading |
| S5 | 1.1 Finance words (ticker, EPS, guidance, YoY, PM) | Glossary terms in `finance/prompts.py` house style and `finance/ratios.py` docstrings | Covered by reading (STAGES P1) |
| S6 | 1.2 Picking the right model (reasoning vs fast; data sensitivity) | Model choice rule, ADR-004 Decision | Covered by design |
| S7 | 1.3 Finance models and datasets (FinBERT, FinGPT, PhraseBank, FinQA, ECTSum, FiQA) | None: no build item uses them | Out of scope: the model and dataset list changes every few months; a reading link, not a build item. The STAGES do not name them |
| S8 | 1.4 Lab 1A: earnings-call JSON card, JSON mode | `summary_prompt` JSON contract (`finance/prompts.py`), `CallSummary` (`finance/schemas.py`) | Covered (P1, P4) |
| S9 | 1.4 Lab 1A: "numbers must arrive as numbers in a known unit" | `CallFigures` typed fields: revenue in USD millions, growth in percent, EPS `null` when not stated | Covered (P4); test `test_summariser.py::test_a_figure_written_as_text_is_rejected...` |
| S10 | 1.4 Lab 1A: Gemini and Llama comparisons | ADR-004 | Out of scope: provider comparison, not a finance skill (ADR-004) |
| S11 | 1.5 Prompting: zero-shot, few-shot, chain-of-thought, zero-shot CoT | Zero-shot prompts with explicit JSON contracts (`finance/prompts.py`, STAGES 1.1 and 1.2). The STAGES do not teach few-shot or zero-shot CoT | Covered in part: zero-shot only; few-shot and CoT are a reading gap (open) |
| S12 | 1.5 Self-consistency (five CoT votes) | `finance/consistency.py` `self_consistency` (five paths, majority, None on a tie; `parse_final` reads the FINAL line). Wired behind a flag, off by default (`pm_vote_paths=0`): open question 8, decided 28 Nov | Covered (27 Nov) |
| S13 | 1.6 Fine-tuning in finance (JSONL, LoRA) | Reading only: four walls listed in STAGES P1 | Out of scope: needs a vendor fine-tuning job we cannot run offline |
| S14 | 1.7 Lab 1B: knowledge cutoff experiment | Summary prompt states `AS OF:` date (P1); `as_of` is required input (P3) | Covered; the live experiment is a manual step† |
| S15 | 1.8 Lab 1C: price without an agent, then with an agent | Price via `MarketDataSource` port, as-of date printed in the memo (P7) | Covered (partly): the LLM-chosen price tool is out of scope (ADR-006) |
| S16 | 1.8 Lab 1C: `@function_tool` yfinance price tool and OHLCV | `market/yfinance_source.py` adapter (P7), never called by tests | Covered (adapter); the tool wrapper is out of scope (ADR-006) |
| S17 | 1.8 "Where banks take this next" (four agent ideas) | None | Out of scope: four ideas for later projects, not build items; not named in the STAGES |
| S18 | 2.1 Three ratio families and the café analogy | `finance/ratios.py` (18 ratios, section below) | Covered (P2) |
| S19 | 2.1 Apple's FY2025 ratio table and ROE 171% simulation | Apple values are live data; the build uses fictional values | Out of scope: live third-party figures that we cannot fake offline; the fictional fixture shows the method, and the ROE lesson is a STAGES recall question (P2) |
| S20 | 2.2 Lab 2A: `Toolkit`, `collect_all_ratios`, shopping-list `intersection` | `finance/ratios.py` `RATIO_FUNCS` and `retriever.py` `lookup_ratio` (P2) | Covered; the FMP and financetoolkit calls are swapped (ADR-006) |
| S21 | 2.2 Lab 2A: 5 profitability, 6 valuation, 7 liquidity ratios | All 17 Lab 2A names are in F2 (liquidity has six: short-term coverage is excluded because its formula is not on the page, so we would be guessing), plus debt to equity | Covered |
| S22 | 2.2 Lab 2A: the tool returns a small table; use `round(3)` for big frames | `retriever.py` returns one Decimal string per call | Covered by design |
| S23 | 2.3 Lab 2B: working memory across two turns (`SQLiteSession`) | `agents/rebalance_chat.py` (`rebalance_turn`): the caller passes history back in (P3) | Covered; the batch graph does not run this chat (ADR-004) |
| S24 | 2.3 Lab 2B: rebalancing rules (35% sector cap, 30% defensive floor) and the checker | `finance/rebalance.py` `rule_violations`, `apply_trades` (P3) | Covered |
| S25 | 2.3 Lab 2B: the message-shape lesson (user string vs assistant list) | Our history is `{role, content}` strings; `rebalance_prompt` pastes each earlier turn with its role | Covered (STAGES 1.2 and 3.3) |
| S26 | 2.4 Lab 2C: LLM-written journal page with five fields | `EpisodicNote` and `agents/journal.py` `write_journal` (P7) | Covered (P7); the page has four fields plus `key_points` |
| S27 | 2.4 Lab 2C: vector cabinet (Chroma, embeddings, `query` by meaning) | `memory/cabinet.py` `EpisodicCabinet`: LangChain `Embeddings`, per user, similarity times retention; the test uses a keyword embedding. Chroma or pgvector with live embeddings: reference not written, open question 5 | module only, not wired into `app/graph.py` (the graph reads `EpisodicStore.recent`); live store not written† |
| S28 | 2.4 Lab 2C: paste the best past lesson into the new prompt | `recalled_notes` in `load_company` → `pm_prompt` "context only, not facts" (P3, P6) | Covered (recall is the newest notes, not the best match) |
| S29 | 2.5 Plan-then-execute, plan-and-execute, hierarchical, planning plus ReAct, planning plus reflection | Fixed LangGraph edges (plan-then-execute); `ratio_lookups` JSON action loop (planning plus ReAct); the news loop (reflection) | Covered by design |
| S30 | 2.5 Trend detector: 20-day moving average, today against five days earlier | `finance/trend.py` `moving_average` and `trend_label` in Decimal, with the site's strict `>` rule (an equal average is a Downtrend). Feeding it into the memo is open question 7 | module only, not wired into `app/graph.py` (question 7: stays out of the PM prompt) |
| S31 | 2.5 Lab 2D: LlamaIndex ReAct with streamed Thought lines | `ratio_lookups` (same loop, LangChain) | Out of scope: LlamaIndex is not on the repo's LangChain or LangGraph rule (AGENTS.md); streaming is a UI item |
| S32 | 2.5 Self-consistency vote on an earnings surprise | `finance/surprise.py` `surprise_pct` (site example: 1.25 against 1.20 gives 4.17 percent) and the vote in `finance/consistency.py`. Live model calls not run | module only, not wired into `app/graph.py` (the arithmetic and vote are tested as functions) |
| S33 | 2.6 Lab 2E: searcher plus evaluator, 2-day Reuters window, a link for every item | `finance/news_rules.py` (window, allow-list, cited id), `agents/news_loop.py`, memo links (P5) | Covered; source is a fixture allow-list (ADR-005) |
| S34 | 2.6 Lab 2E: `EvaluationFeedback` dataclass with `Literal` score | `RubricVerdict` Pydantic model (P5) | Covered |
| S35 | 2.6 Lab 2E: loop limit (page allows 5 runs, our build allows 3 writer rounds) | `MAX_NEWS_ROUNDS = 3` (P5) | Covered; our limit is stricter on purpose (F7) |
| S36 | 2.6 Guardrails: input, output, tool, task (table) | Input: `guards.check_ticker`. Tool: `guards.check_year` and `check_not_restricted` (the list is open question 9). Output: `guards.unsupported_numbers` and `account_like_numbers`, both warnings in `agents/trade_call.py`. Task: empty ratios stop the run in `compute_ratios_node`; `ask_json` validates every reply | Covered |
| S37 | 2.6 Guardrail: "Tesla's 5-year price chart is the wrong scope" | Our input is a structured request (ticker and as-of). Which free-text requests to refuse is a learner decision (open question 10) | Out of scope: learner decision |
| S38 | 2.7 Lab 2F: three agents pass JSON like a baton (retrieve, analyse, decide) | Retrieval (ratio lookups, facts only), analysis (bull and bear text), decision (Python stance, PM words); typed state instead of JSON text between agents (ADR-001) | Covered by design (P6) |
| S39 | 2.7 Lab 2F: BUY, HOLD, SELL with reasons and a watchlist | `decision.stance_from_ratios` and `decision.watchlist`, shown in the memo (P6) | Covered |
| S40 | 2.7 Lab 2F: "spot the leak" (a risk with no ratio behind it) | `guards.risks_without_ratio` (whole-word ratio names) warns in `agents/trade_call.py` when the key risk names no ratio. Whether a vague risk is true stays a live eval (open question 12) | Covered in part (27 Nov): names only |
| S41 | 2.7 Lab 2F: the task guardrail that checks JSON | `ask_json` validates every JSON reply into Pydantic, with one retry (P1) | Covered |
| S42 | 2.8 Context: LlamaIndex flush at 40K tokens, CrewAI overflow | Frameworks we do not use (ADR-004) | Out of scope: LlamaIndex and CrewAI features that our LangChain stack does not use (ADR-004); the batch run is far below any limit |
| S43 | 2.8 Long-term upkeep: hierarchical summaries | Not built. How many levels, and how often to roll up, is a learner decision (open question 11) | Out of scope: learner decision |
| S44 | 2.8 Long-term upkeep: forgetting curve (recall strengthens a memory) | `memory/decay.py` `retention` and `stability` (base 7 days, doubled per recall); `memory/cabinet.py` ranks by similarity times retention and adds one recall to each note it returns. The base is open question 14 | module only, not wired into `app/graph.py` (the graph's recall uses `EpisodicStore`, not the cabinet) |
| S45 | 2.8 Compliance note: explicit, correctable client profile | Notes are plain strings the PM sees as "context only, not facts" (P6) | Covered by design |
| S46 | Wrap-up: five takeaways | None: a recap, not a build item; each topic has its own phase | Out of scope: recap with no build item |
| S47 | Quiz (site self-check) | STAGES recall questions and the phase-end interview questions | Covered by reading (the site quiz itself is not copied) |
| S48 | Disclaimer and fictional-data note | `memo.py` `DISCLAIMER`, fictional fixtures, ADR-005 and ADR-006 | Covered |

## 1. Problem framing

A fund team has a 60-page earnings-call transcript and two years of statements for one holding. They want (a) a short, sourced summary of the call, (b) a Buy / Hold / Sell call with a bull case, a bear case, and a portfolio-manager decision they can defend in review, and (c) a daily news digest that cites only recent items with links.

- **Who asks:** an analyst on the desk, reviewed by a portfolio manager.
- **Good result:** every number in the output comes from a tool or a fixture, not from model memory. The stance and the watchlist follow the written thresholds. The LLM only writes the words around the numbers.
- **Out of scope:** live trading, portfolio construction, multi-company comparison, real-time prices, and the free-text scope check (S37).

## 2. Requirements

**Functional**

| # | Requirement |
|---|---|
| F1 | Load a company's statements (two fiscal years, 16 fields each) from a JSON fixture. |
| F2 | Compute 18 ratios in plain Python with `Decimal`: profitability (ROE, ROA, gross margin, operating margin, net profit margin), valuation (P/E, P/B, price to cash flow, price to free cash flow, EV/EBITDA, EV/sales), leverage (debt to equity), liquidity (current, quick, cash ratio, working capital, operating cash flow ratio, operating cash flow to sales). |
| F3 | A ratio retriever tool returns one ratio by name and year. The ratio lookup step calls it, and its results feed the bull and bear analysts. |
| F4 | Summarise an earnings-call transcript into key points, guidance, risks, quotes that exist in the transcript, and typed figures (revenue in USD millions, growth in percent, EPS or null, outlook). |
| F5 | Working memory: the run's state lives in a LangGraph `StateGraph` state object. A separate chat turn (`rebalance_turn`) keeps its history in a list the caller passes back in. |
| F6 | Episodic memory: per-user notes saved after a run and recalled on the next run, behind a store interface with an in-memory implementation that keeps the newest 50 notes per user. |
| F7 | Evaluator-optimizer news loop: a writer drafts a news digest, code checks its sources, an evaluator scores the rubric, the writer revises. At most 3 rounds. |
| F8 | Trade call: a bull analyst and a bear analyst each write a case from the same facts; a portfolio manager (PM) node writes the rationale. |
| F9 | Buy / Hold / Sell is decided by plain Python thresholds on the ratios. The LLM writes the rationale only. |
| F10 | Market data (price) comes through an adapter interface. yfinance is one implementation. A stub implementation is used in tests. |
| F11 | Ratio lookup loop: the model asks for one ratio and year at a time as a JSON action; Python runs the retriever and returns the value to the model; at most 3 steps. |
| F12 | Input guardrail: the ticker is 1 to 5 capital letters. Tool guardrail: the year is `FY` plus four digits. Malformed input becomes an observation (tool) or a stop before any data call (input). |
| F13 | Output guardrail: every number in the PM's words must appear in the facts the PM was given. Any other number is a warning in the memo. |
| F14 | Task guardrail: an empty ratio set stops the run before any model call. |
| F15 | Watchlist (Lab 2F): three tripwires for the memo, one per metric, each showing the current value and the threshold that would change the stance. Built in Python, never by the model. |
| F16 | Journal (Lab 2C): the model writes one journal page per run (`EpisodicNote`). The graph files its first lesson with the stance note. An invalid journal is skipped with a warning. |
| F17 | News rules (Lab 2E): each bullet cites a source id; the item must be dated within two days ending on the as-of date and come from an allowed source. Each item shows its https link in the memo. Failing drafts never reach the evaluator. |
| F18 | Rebalancing rules (Lab 2B): no sector above 35 percent; Healthcare plus Utilities at least 30 percent; weights total 100. Proposed trades must net to zero and cannot sell more than is held. |
| F19 | As-of date (Lab 1B): the caller gives `as_of` (YYYY-MM-DD). It sets the news window, is printed in the summary prompt and the memo, and is required. |

**Non-functional (targets for the offline build; live targets are marked "live")**

| Area | Target |
|---|---|
| Latency, offline run (stub LLM) | p95 under 2 s for the whole graph |
| Latency, live run (Haiku class model) | p95 under 45 s for summary plus trade call (live, not measured yet) |
| Cost per run (live) | under ₹10 per run at the Haiku price, with `max_tokens` set per node (live, to measure) |
| Quality, ratio maths | 100% exact match with hand-computed `Decimal` values for all 18 ratios and both years (offline pytest) |
| Quality, thresholds | 100% of threshold test cases give the expected stance (offline pytest) |
| Quality, quotes | 100% of quotes in the summary are substrings of the transcript (offline check in code) |
| Quality, news rules | 100% of stale, unsourced, unknown-id and off-list drafts fail before the evaluator (offline pytest) |
| Loop bound | Evaluator-optimizer loop stops at round 3, and the ratio lookup loop at 3 steps, in 100% of runs (offline pytest) |
| Isolation | 0 leaks of one user's episodic memory to another user_id (offline pytest) |
| Data retention | Episodic notes kept per user, newest 50, until deleted; fixtures contain no real personal data |

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Status here | Note |
|---|---|---|
| `core/llminfo.py` (`get_llm`, `get_embeddings`, `ValueError` on missing config) | **changed** | Same pattern, but reads `.env` names for this project and uses `ChatAnthropic` only. No embeddings in Part 1. |
| LangGraph `StateGraph` with typed state | **reused** | Same idea; state is a TypedDict. |
| `interrupt()` plus `Command(resume=...)` for approval | **not used** | Part 1 is a batch run that returns a memo. Approval belongs to Part 2 (trade approval). |
| Postgres checkpointer and `BaseStore` | **changed** | Part 1 uses an in-memory `BaseStore`-shaped interface, so tests need no database. Postgres comes in a later phase. |
| `user_id` from request config (`config["configurable"]["user_id"]`) | **reused** | Same rule. The LLM never sets it. |
| Pydantic v2 contracts | **reused** | Summary, figures, rubric verdict, journal page and trade call are Pydantic models. |
| Eval script that prints Recall@k and MRR (`eval_rag.py`) | **changed** | Same shape: labelled cases, a metric per case, printed table. The metric here is quote validity and stance accuracy. |
| `GenericFakeChatModel` for scripted tool calls, JSON-text parsing for graders | **reused** | Offline tests use the same code path as live. |
| FastAPI router, SSE, React UI | **new here: not built** | Part 1 is a Python package and a CLI. No UI. |

## 4. Decisions and trade-offs

| # | Decision | Learner design (course) | This project | Why |
|---|---|---|---|---|
| D1 | Framework | OpenAI Agents SDK | LangGraph `StateGraph` + `ChatAnthropic` (ADR-004) | Repo rule. Same stack as Trip Buddy. |
| D2 | Market data | `yfinance` + `financetoolkit` (FMP key) | **Adapter interface**; yfinance is one implementation; tests use a stub (ADR-006) | yfinance is unofficial and rate-limited. The interface keeps tests offline and keeps the ratio maths independent of the source. |
| D3 | Company data | Real tickers | **Fictional company** with JSON statements in fixtures (ADR-006) | Safe to publish. Ratios are checkable by hand. |
| D4 | Ratio maths | Library call | **Plain Python with `Decimal`** | Money and ratio maths are never LLM output (AGENTS.md). `Decimal` gives exact, testable values. |
| D5 | Working memory | Session object | **LangGraph state** (TypedDict) for the batch run; **history list** for the rebalancing chat (ADR-004) | One object per run; easy to test and trace. |
| D6 | Episodic memory | `SQLiteSession` + ChromaDB | **Store interface** (`put`, `recent`, both scoped by `user_id`) with an in-memory implementation (ADR-002) | Keeps the Part 1 build offline. The interface matches the Trip Buddy `BaseStore` shape so Postgres can drop in later. |
| D7 | News loop | LLM judge only | **Code source check, then LLM rubric, revise, max 3 rounds** (ADR-007) | The desk's rules are mechanical, so code checks them first. The LLM judges accuracy and coverage. |
| D8 | Trade call relay | 3 LLM agents pass a JSON string | **Ratios, stance and watchlist in Python**; bull and bear write plain text; the PM writes `PMNotes` JSON | Learner design D4: retrieval and decision facts come from code; LLM writes the reasons. |
| D9 | Buy / Hold / Sell rule | Prompt-based | **Threshold table in Python** (`decision.py`) | Deterministic, auditable, unit-tested with exact cases (ADR-003). |
| D10 | Model output shape | `with_structured_output` | **JSON text parsed into Pydantic** | Works offline with `GenericFakeChatModel` and with any provider (ADR-001). |
| D11 | Tool use | `bind_tools` / function calling | **JSON action parsed into `ToolAction`; Python runs the retriever; at most 3 steps** (`agents/ratio_lookup.py`) | One code path offline and live. The model picks a ratio name and year; it never picks a value (ADR-001). |
| D12 | News source | Hosted web search, "Reuters only" in the prompt | **Fictional news fixture with an allow-list in code** (ADR-005) | Repeatable offline; a prompt cannot enforce a source rule. |
| D13 | Loop limit | 4 retries (5 runs) | **3 writer rounds** | A bounded cost per run (F7). The page's limit is looser; we keep ours. |

## 5. Architecture

```mermaid
flowchart LR
    START((start)) --> load[load_company<br/>user_id, ticker guard, statements, price]
    load --> ratios[compute_ratios<br/>18 ratios, Decimal, python]
    ratios --> lookups[ratio_lookups<br/>LLM JSON action, retriever tool, max 3 steps]
    lookups --> summary[summarise_call<br/>LLM, CallSummary with CallFigures]
    summary --> news[news_loop<br/>writer, code source check, LLM rubric, max 3]
    news -- "fail and rounds < 3" --> news
    news --> bull[bull_analyst<br/>LLM text]
    bull --> bear[bear_analyst<br/>LLM text]
    bear --> pm[portfolio_manager<br/>python stance and watchlist, LLM rationale]
    pm --> journal[write_journal<br/>LLM JSON page]
    journal --> memo[write_memory<br/>episodic store, per user_id]
    memo --> END((end))
```

**Note on the fan-out:** bull and bear both read the same ratios and summary. Run them in order (bull, then bear) in Part 1 to keep the graph simple. Parallel fan-out is a stretch phase.

**Note on the chat:** the rebalancing chat (Lab 2B) is a separate function, `rebalance_turn`. It is not a node in this graph (ADR-004).

### Components (package `app/`)

| Module | Responsibility |
|---|---|
| `core/llminfo.py` | `get_llm(max_tokens)`; raises `ValueError` on missing config |
| `core/llm_calls.py` | `ask_text`, `ask_json` (one retry with the parse error), `InvalidReply` |
| `core/identity.py` | `user_id_from_config`; raises when missing |
| `core/config.py` | Reads env var names; no secrets in code |
| `market/base.py` | `MarketDataSource` protocol: `latest_price(ticker) -> PriceQuote` |
| `market/yfinance_source.py` | yfinance adapter (not used in tests) |
| `market/stub_source.py` | Fixture-backed stub for tests and offline demos |
| `finance/schemas.py` | Pydantic models: `YearStatement`, `Statements`, `NewsItem`, `CallFigures`, `CallSummary`, `NewsDraft`, `RubricVerdict`, `ToolAction`, `PMNotes`, `EpisodicNote`, `TradeCall` |
| `finance/fixtures_io.py` | Loads statements, transcript, news and price from a path |
| `finance/ratios.py` | 18 ratio functions, `RATIO_FUNCS`, `Decimal` only |
| `finance/retriever.py` | `lookup_ratio(ratios, name, year)` and `make_ratio_tool(ratios)`, a LangChain `@tool` bound to one company |
| `finance/guards.py` | `check_ticker`, `check_year`, `unsupported_numbers` |
| `finance/decision.py` | `THRESHOLDS`, `stance_from_ratios(...)`, `watchlist(...)` |
| `finance/news_rules.py` | `check_news_draft(...)`: allowed source, window, cited id |
| `finance/rebalance.py` | `RebalanceRules`, `rule_violations(...)`, `apply_trades(...)` |
| `finance/quotes.py` | Checks each quoted line exists in the transcript |
| `finance/prompts.py` | Every prompt builder (summary, writer, evaluator, ratio step, analysts, PM, journal, rebalance) |
| `memory/store.py` | `EpisodicStore` protocol; `InMemoryEpisodicStore` with the newest-50 cap |
| `agents/summariser.py` | Earnings-call summary node |
| `agents/ratio_lookup.py` | JSON action loop over the ratio retriever tool; step limit |
| `agents/news_loop.py` | Writer, code check, evaluator, revise; loop limit |
| `agents/trade_call.py` | Bull, bear, PM nodes; PM output guardrail |
| `agents/journal.py` | Lab 2C journal page |
| `agents/rebalance_chat.py` | Lab 2B chat turn with history passed in and out |
| `graph.py` | Builds the `StateGraph`; `build_graph(*, llm, market, store, data_dir)` |
| `memo.py` | Builds the printed memo, with links for cited news and the watchlist |
| `cli.py` | `python -m app.cli --user-id ... --ticker ... --as-of ...` prints the memo |
| `evals.py` | `python -m app.evals` prints the offline table for ratio maths and stance rules |

## 6. State and contracts

```python
class CallState(TypedDict, total=False):   # user_id is NOT in state: it comes from config only
    ticker: str
    as_of: str                              # YYYY-MM-DD, from the caller; required
    statements: dict[str, Any]              # two years, validated by Statements
    ratios: dict[str, dict[str, str]]       # {year: {ratio name: Decimal as string}}, 18 names
    lookups: list[str]                      # results of the ratio lookup loop, as text
    price: dict[str, Any] | None            # PriceQuote as dict; stub in tests
    transcript: str
    news: list[dict[str, Any]]              # NewsItem as dict: id, date, source, url, headline, text
    recalled_notes: list[str]               # episodic notes for this user_id, context only
    summary: dict[str, Any]                 # CallSummary as dict, with figures
    news_draft: dict[str, Any]              # {"bullets": [...]}
    news_feedback: str
    news_round: int                         # 0..3
    news_passed: bool
    bull_case: str
    bear_case: str
    trade_call: dict[str, Any]              # TradeCall as dict; stance and watchlist set by Python
    journal: dict[str, Any]                 # EpisodicNote as dict; {} when the reply was invalid
    warnings: Annotated[list[str], operator.add]  # nodes append
```

Pydantic contracts (all v2):
- `CallSummary`: `key_points: list[str]` (3 to 5), `guidance: str`, `risks: list[str]`, `quotes: list[str]` (a quote that is not in the transcript is dropped and reported as a warning), `figures: CallFigures`.
- `CallFigures`: `revenue_usd_millions: Decimal`, `revenue_growth_yoy_pct: Decimal` (25 means +25%), `eps_usd: Decimal | None`, `outlook: "positive" | "neutral" | "negative"`. A figure written as text such as "$1.5B" is invalid, which triggers the retry.
- `NewsItem`: `id`, `date`, `source`, `url` (must start with `https://`), `headline`, `text`.
- `RubricVerdict`: `accurate: bool`, `covers_guidance: bool`, `no_invented_numbers: bool`, `feedback: str`. Score = all three booleans true.
- `ToolAction`: `action` is `get_ratio` or `finish`; `name` and `year` pick the ratio to fetch. The model never supplies a value; the retriever returns it.
- `EpisodicNote`: `conversation_summary`, `what_worked`, `what_didnt_work`, `key_points: list[str]` (1 to 3).
- `TradeCall`: `stance: Literal["BUY","HOLD","SELL"]`, `rationale: str`, `key_risk: str`, `watchlist: list[str]` (exactly 3). The stance and the watchlist are filled from `decision.py`, not from the LLM.

## 7. Data and memory

| Data | Where | Read by |
|---|---|---|
| Statements (two years, 16 fields each, fictional) | `tests/fixtures/blue_harbor_statements.json` | `fixtures_io.py` |
| Expected ratios (18 names, two years, hand-computed) | `tests/fixtures/expected_ratios.json` | `test_ratios.py`, `evals.py` |
| Earnings-call transcript | `tests/fixtures/blue_harbor_call.txt` | `fixtures_io.py` |
| News list (fictional, with source, https link, date) | `tests/fixtures/blue_harbor_news.json` | news loop and `news_rules.py` |
| Price | adapter (`StubMarketSource` in tests) | `load_company` |
| Stance thresholds | `finance/decision.py` `THRESHOLDS` | `stance_from_ratios`, `watchlist` |
| Episodic notes | `EpisodicStore` (`put`, `recent`), always filtered by `user_id`, newest 50 | `write_memory` (write), `load_company` (recall) |

- The store API: `put(user_id, note)`, `recent(user_id, limit)`. Every call takes `user_id` as a required argument. There is no method that returns notes for all users.
- The per-user filter sits in the store, not in the prompt. The LLM never sees another user's notes because the node only asks the store for the current `user_id`.
- Fixture expected values were computed by hand: market cap is share price times shares (FY2024: 40.00 × 50 = 2000; FY2025: 48.25 × 50 = 2412.5), enterprise value is market cap plus debt minus cash, and EBITDA is operating income plus D&A (60 both years).

## 8. Security and isolation

- `user_id` enters through `config["configurable"]["user_id"]`. The CLI sets it from `--user-id`. The LLM never chooses it. `load_company` checks it first, before any data is read.
- `as_of` and `ticker` come from the caller. The ticker must pass `guards.check_ticker`. The LLM never sets either.
- Every episodic read and write takes `user_id`. A test writes notes for two users and checks that each user sees only their own.
- Ratio and threshold inputs come from fixtures or the adapter, not from model text.
- No secrets in code. `.env.example` lists variable names only. Live keys are read by `core/config.py`. If a key is missing, `get_llm` raises `ValueError`.
- The PM's words are checked for numbers (F13). The disclaimer is appended by code in the memo, not by the model.
- No broker call exists in this project. "Trade call" is printed text.

## 9. Failure modes

| Failure | Handling | Test that proves it |
|---|---|---|
| Missing statement year or field | `Statements` validation raises a clear error; ratio function raises `ValueError` on zero denominator | `test_ratios.py::test_zero_denominator_raises` |
| Zero denominator (equity, current liabilities, revenue, net income, operating cash flow) | Raise, never return `inf` or a default | `test_ratios.py::test_zero_denominator_raises` |
| LLM returns invalid JSON for summary | Retry once with the parse error in the prompt; then the node returns a `warnings` entry and an empty summary, and the graph still ends | `test_summariser.py::test_bad_json_is_retried_once_then_warns` |
| LLM writes a figure as text (`"$1.5B"`) | Valid JSON, invalid contract: counts as a bad reply and is retried, then skipped with a warning | `test_summariser.py::test_a_figure_written_as_text_is_rejected_even_though_the_json_is_valid` |
| LLM invents a quote | `quotes.py` drops or flags any quote that is not a transcript substring; the summary shows a warning | `test_quotes.py::test_invented_quote_is_flagged` |
| Bad ticker (lowercase, too long, path-like) | Input guard raises before any data call or model call | `test_graph.py::test_a_bad_ticker_is_stopped_before_any_model_call` |
| Malformed fiscal year from the model (`2025`) | Tool guard raises `ValueError`; the loop records it as an observation | `test_ratio_lookup.py::test_malformed_year_becomes_an_observation_not_a_crash` |
| Evaluator-optimizer never passes | Loop stops at round 3; the last draft is kept and a warning is added | `test_news_loop.py::test_loop_stops_at_three_writer_rounds_when_the_evaluator_always_fails` |
| Stale, unsourced or off-list news bullet | Code check fails the round with the reason; the evaluator is not called | `test_news_loop.py::test_a_stale_source_fails_the_round_without_asking_the_evaluator`, `test_news_rules.py` |
| Evaluator returns bad JSON | Counts as a fail for that round; loop continues to the limit | `test_news_loop.py::test_invalid_verdict_counts_as_a_fail_and_loops_back` |
| PM writes a number no fact supports | Stance and watchlist unchanged; a warning names the number | `test_trade_call.py::test_a_number_the_pm_invents_is_reported_as_a_warning` |
| Journal reply invalid or over the 3-point limit | Journal skipped with a warning; the stance note is still saved | `test_journal.py::test_bad_journal_reply_is_skipped_with_a_warning` |
| Market source down (rate limit, network) | Adapter raises; `load_company` catches it, records a warning, and sets `price` to `None`. The run continues, and the memo's Warnings section shows it. The trade call does not use the price. | `test_market.py::test_source_failure_becomes_a_warning_and_the_run_continues` |
| Cross-user memory read | Store requires `user_id`; no global read method | `test_memory.py::test_two_users_are_isolated` |
| Restart (lost in-memory store) | Expected for Part 1; notes are lost. Documented in ADR-002. Postgres store is a later phase. | Manual note in the code README |
| Notes grow without limit | Store keeps the newest 50 per user; the oldest are dropped | `test_memory.py::test_only_the_newest_notes_are_kept_per_user` |
| Rebalancing turn loses earlier context | Caller passes history back in; the second prompt contains turn one | `test_rebalance_chat.py::test_second_turn_prompt_contains_the_first_turn_and_its_reply` |
| Rebalance proposal breaks a rule or does not net to zero | Rules reported in the prompt; `apply_trades` raises on unbalanced or negative trades | `test_rebalance.py` |
| Threshold edge (exactly on a boundary) | Sell tests are strict: a value exactly on a sell line is not a sell. Buy tests are inclusive: exactly on a buy line is a buy. Everything else is HOLD; boundaries tested | `test_decision.py::test_threshold_cases` (boundary cases in `stance_cases.json`) |
| Model asks for an unknown ratio | `lookup_ratio` raises `KeyError`; the loop records it as an observation and the model may try again | `test_ratio_lookup.py::test_unknown_ratio_becomes_an_observation_and_the_loop_goes_on` |
| Ratio lookup never finishes | Loop stops after 3 steps; a warning is added; analysts see the lookups so far | `test_ratio_lookup.py::test_loop_stops_at_the_step_limit_with_a_warning` |
| Writer reply does not parse | Placeholder draft; the evaluator is not called and the round fails, so the placeholder never passes | `test_news_loop.py::test_invalid_writer_reply_is_failed_without_asking_the_evaluator` |
| Missing `as_of` | `load_company` raises before any model call | `test_graph.py` (run with `as_of`), `load_company` message |

## 10. Evaluation plan

| Check | Type | Dataset | Target |
|---|---|---|---|
| Ratio maths (18 names, 2 years) | Offline pytest | Hand-computed `Decimal` values in `expected_ratios.json` | 100% exact |
| Threshold stance | Offline pytest | 8 hand-written ratio sets (clear Buy, clear Sell, Hold, each boundary) | 100% |
| Watchlist | Offline pytest | FY2025 ratios | 3 lines, current values shown |
| Quote validity | Offline check in code | Summary quotes against the transcript | 100% substrings |
| News rules | Offline pytest | Fixture items dated 10 to 19 Nov, one allowed source, as-of 20 Nov | Every stale, unsourced, unknown or off-list case fails in code |
| Guardrails | Offline pytest | Tickers (valid and invalid), years (valid and malformed), PM numbers | 100% of cases as expected |
| News loop bound | Offline pytest | Evaluator stub that always fails | Exactly 3 writer rounds |
| Ratio lookup loop | Offline pytest | Scripted lookups: valid, unknown name, malformed year, never finishes, bad JSON | At most 3 steps; errors become observations |
| Rebalance rules | Offline pytest | Start, proposal and tweak portfolios from the page | Matches the page's three states |
| Memory isolation | Offline pytest | Two user_ids, one note each | 0 leaks |
| Summary quality (rubric) | **Live eval** (not run in tests) | 3 fictional calls, judged by the rubric evaluator | Rubric passes on at least 2 of 3 after loop |
| Stance rationale faithfulness | **Live eval** | 8 threshold cases, LLM rationale checked for claims (numbers are checked offline by F13) | 100% of claims supported |
| Lab 1B knowledge cutoff | **Live experiment†** (manual) | Ask a model for "the latest" with the as-of line removed | Recorded in the evidence ledger, not run in code |

Offline tests use `GenericFakeChatModel` (scripted JSON text for the lookup actions, summary, verdict, journal and rationale nodes) and `StubMarketSource` (fixture-backed price). No embeddings are used in Part 1, so no embedding fake is needed. No network.

## 11. Cost and latency budget

| Node | Calls per run | Tokens (est.) | Notes |
|---|---|---|---|
| summarise_call | 1 (+1 retry) | 4k in, 0.7k out | Transcript is the big input; figures add about 0.1k out |
| news writer | up to 3 | 1.5k in, 0.4k out each | Writer sees the news list |
| news evaluator | up to 3, only for drafts that pass the code check | 1k in, 0.2k out each | JSON verdict |
| ratio lookup | up to 3 | 0.5k in, 0.1k out each | JSON action; names and years only, no values |
| bull analyst | 1 | 1k in, 0.3k out | |
| bear analyst | 1 | 1k in, 0.3k out | |
| PM rationale | 1 | 1k in, 0.2k out | Stance and watchlist already fixed |
| journal | 1 (+1 retry) | 1.2k in, 0.2k out | Run facts only, no transcript |

Upper bound: 14 calls with no retries (summary 1, writer 3, evaluator 3, lookups 3, bull 1, bear 1, PM 1, journal 1). Each JSON call may retry once, and six nodes are JSON calls, so the hard bound is 26 calls. The rows sum to about 17k input and 3.8k output tokens per run. At Haiku-class prices the cost is well under ₹10 per run; the exact price is a live measurement, not a number in this doc. Latency is dominated by the summary and the loop. Target p95 under 45 s live.

## 12. Open questions

1. Should the news list come from a search tool later? (Fixture for Part 1; ADR-005 says a live search adapter would reuse the same checks.)
2. Does the PM node need a second model call to check the rationale's claims, or is the number check in code enough? (Code check first; a judge only if the live eval fails.)
3. Where should the episodic store live once Postgres is added: a new table or the Trip Buddy `BaseStore`? (Decide in Phase 7.)
4. Do we need a yfinance rate-limit cache? (Stub only for Part 1; cache is a stretch.)
5. The vector cabinet (Lab 2C) needs an embedding model. Which deployment, and does it live in pgvector with the Postgres store? (27 Nov: the in-memory cabinet is built behind the LangChain `Embeddings` interface; the live store and its embedding deployment are reference not written.)
6. Does the rebalancing chat join the batch graph as a second entry point, or stay a separate function? (Separate for Part 1; ADR-004.)
7. Should the trend detector (`finance/trend.py`) feed the PM prompt, or stay a reading exercise? It needs a price history from the port, and the LLM would then see a trend it did not choose. (Not wired; the arithmetic is tested.)
   - Decided 28 Nov: reference default; learner may change. The trend stays out of the PM prompt. It is a reading exercise, so the model never sees a trend that Python did not put in front of it on purpose.
8. Should the PM node run the self-consistency vote (`finance/consistency.py`, five paths)? Five calls per decision multiply the cost, and the ₹10 per run target in section 2 applies. (Decided 28 Nov: wired behind the flag, default off; see the decision below.)
   - Decided 28 Nov: reference default; learner may change. The PM stance vote is wired behind `build_graph(pm_vote_paths=...)` and the CLI flag `--pm-votes`, default 0 (off). When on, it runs 5 paths (the site's count), costs 5 extra calls per run, and only adds warnings; Python still sets the stance. Test: `tests/test_stance_vote.py`.
9. Which tickers are restricted, and who maintains the list? `check_not_restricted` takes the list as an argument; the graph calls it with the list passed to `build_graph`. (Empty by default.)
   - Decided 28 Nov: reference default; learner may change. The restricted list is empty by default and is passed to `build_graph(restricted=...)`. `load_company` calls `check_not_restricted` before any data call. Test: `tests/test_guards_extra.py`.
10. Which free-text requests does the bank refuse, such as a five-year price chart, and at which layer? Our input is structured, so the refusal rule is not built.
   - Decided 28 Nov: reference default; learner may change. Out of scope for Part 1. The input is structured (ticker and as-of date), so no free-text refusal layer is built.
11. Hierarchical summaries (site 2.8): how many levels, and how often do they roll up (daily, weekly)?
   - Decided 28 Nov: reference default; learner may change. One level only: one summary per call, with no roll-up. Roll-ups (daily or weekly) need a stored history that Part 1 does not keep.
12. Should the risk-to-ratio check (`risks_without_ratio`) block a memo or only warn? A whole-word match can pass a vague risk, and it cannot judge whether the risk is true.
   - Decided 28 Nov: reference default; learner may change. Warn, do not block: `risks_without_ratio` adds a warning to the memo. A block would stop the run for a wording issue, and a name check cannot judge truth.
13. Short-term coverage (Lab 2A): the site's formula is not on the page. Pick a definition with the learner, or leave the ratio out (it is left out now, so the registry holds 18).
   - Decided 28 Nov: reference default; learner may change. Short-term coverage is left out; the registry holds 18 ratios. The learner picks a definition from the site before it is added.
14. The forgetting curve base (`memory/decay.py`, 7 days, doubled per recall) is a house assumption. Who sets it, and should it differ by note type?
   - Decided 28 Nov: reference default; learner may change. The 7-day base is one house value for all note types, doubled per recall. Differing bases per note type are a later change, with a test per type.
15. Reference code not written (live parts): the embeddings behind the vector cabinet (question 5) and the live news source (question 1). Each needs a live key, so it stays a stage and a phase row.
   - Decided 28 Nov: reference default; learner may change. Reference not written for the live embeddings and the live news source (each needs a key). They stay as stages and phase rows, with offline fakes only.

## 13. Four senior interview questions

1. **Why does the stance come from Python and not from the model?** Hint: auditability, repeatability, and the same input giving the same call. Ask yourself what happens to a review when the model changes.
2. **How do you stop an evaluator-optimizer loop from running forever, and what do you return when it never passes?** Hint: a round counter in state, a hard limit, and a warning path with the last draft kept.
3. **Your market data source is unofficial and rate-limited. How do you keep tests and demos reliable?** Hint: an adapter protocol, a stub implementation, and a clear failure path that carries a warning.
4. **Episodic memory is per user. Where is the isolation enforced, and how would you prove it?** Hint: the store API requires `user_id`; the test writes for two users and reads back each one's notes.
