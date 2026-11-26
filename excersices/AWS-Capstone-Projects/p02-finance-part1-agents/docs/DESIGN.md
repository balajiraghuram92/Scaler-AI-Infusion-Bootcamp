# p02 Finance Part 1: earnings-call summariser to a three-agent trade call

Course reference: AI agents in finance, Part 1 (Project 2). Written 26 Nov 2026.
Learner design this follows: `excersices/Lab-project/Practice/docs/finance-agent/DESIGN.md` and `PHASES.md`.

> Educational project. All company data is **fictional** (Blue Harbor Logistics Ltd). Not investment advice. Trade calls are printed, never sent to a broker.

## 1. Problem framing

A fund team has a 60-page earnings-call transcript and two years of statements for one holding. They want (a) a short, sourced summary of the call, and (b) a Buy / Hold / Sell call with a bull case, a bear case, and a portfolio-manager decision they can defend in review.

- **Who asks:** an analyst on the desk, reviewed by a portfolio manager.
- **Good result:** every number in the output comes from a tool or a fixture, not from model memory. The stance follows the written thresholds. The LLM only writes the words around the numbers.
- **Out of scope:** live trading, portfolio construction, multi-company comparison, real-time prices.

## 2. Requirements

**Functional**

| # | Requirement |
|---|---|
| F1 | Load a company's statements (two fiscal years) from a JSON fixture. |
| F2 | Compute four ratios in plain Python with `Decimal`: ROE, gross margin, debt to equity, current ratio. |
| F3 | A ratio retriever tool returns one ratio by name and year. The ratio lookup step calls it, and its results feed the bull and bear analysts. |
| F4 | Summarise an earnings-call transcript into key points, guidance, and risks, with quotes that exist in the transcript. |
| F5 | Working memory: the run's state lives in a LangGraph `StateGraph` state object. |
| F6 | Episodic memory: per-user notes saved after a run and recalled on the next run, behind a store interface with an in-memory implementation. |
| F7 | Evaluator-optimizer news loop: a writer drafts a news digest, an evaluator scores it against a rubric, the writer revises. At most 3 rounds. |
| F8 | Trade call: a bull analyst and a bear analyst each write a case from the same facts; a portfolio manager (PM) node picks Buy / Hold / Sell. |
| F9 | Buy / Hold / Sell is decided by plain Python thresholds on the ratios. The LLM writes the rationale only. |
| F10 | Market data (price) comes through an adapter interface. yfinance is one implementation. A stub implementation is used in tests. |
| F11 | Ratio lookup loop: the model asks for one ratio and year at a time as a JSON action; Python runs the retriever and returns the value to the model; at most 3 steps. |

**Non-functional (targets for the offline build; live targets are marked "live")**

| Area | Target |
|---|---|
| Latency, offline run (stub LLM) | p95 under 2 s for the whole graph |
| Latency, live run (Haiku class model) | p95 under 45 s for summary plus trade call (live, not measured yet) |
| Cost per run (live) | under ₹10 per run at the Haiku price, with `max_tokens` set per node (live, to measure) |
| Quality, ratio maths | 100% exact match with hand-computed `Decimal` values (offline pytest) |
| Quality, thresholds | 100% of threshold test cases give the expected stance (offline pytest) |
| Quality, quotes | 100% of quotes in the summary are substrings of the transcript (offline check in code) |
| Loop bound | Evaluator-optimizer loop stops at round 3, and the ratio lookup loop at 3 steps, in 100% of runs (offline pytest) |
| Isolation | 0 leaks of one user's episodic memory to another user_id (offline pytest) |
| Data retention | Episodic notes kept per user until deleted; fixtures contain no real personal data |

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Status here | Note |
|---|---|---|
| `core/llminfo.py` (`get_llm`, `get_embeddings`, `ValueError` on missing config) | **changed** | Same pattern, but reads `.env` names for this project and uses `ChatAnthropic` only. No embeddings in Part 1. |
| LangGraph `StateGraph` with typed state | **reused** | Same idea; state is a TypedDict. |
| `interrupt()` plus `Command(resume=...)` for approval | **not used** | Part 1 is a batch run that returns a memo. Approval belongs to Part 2 (trade approval). |
| Postgres checkpointer and `BaseStore` | **changed** | Part 1 uses an in-memory `BaseStore`-shaped interface, so tests need no database. Postgres comes in a later phase. |
| `user_id` from request config (`config["configurable"]["user_id"]`) | **reused** | Same rule. The LLM never sets it. |
| Pydantic v2 contracts | **reused** | Summary, rubric verdict and trade call are Pydantic models. |
| Eval script that prints Recall@k and MRR (`eval_rag.py`) | **changed** | Same shape: labelled cases, a metric per case, printed table. The metric here is quote validity and stance accuracy. |
| `GenericFakeChatModel` for scripted tool calls, JSON-text parsing for graders | **reused** | Offline tests use the same code path as live. |
| FastAPI router, SSE, React UI | **new here: not built** | Part 1 is a Python package and a CLI. No UI. |

## 4. Decisions and trade-offs

| # | Decision | Learner design (course) | This project | Why |
|---|---|---|---|---|
| D1 | Framework | OpenAI Agents SDK | LangGraph `StateGraph` + `ChatAnthropic` | Repo rule. Same stack as Trip Buddy. |
| D2 | Market data | `yfinance` + `financetoolkit` (FMP key) | **Adapter interface**; yfinance is one implementation; tests use a stub | yfinance is unofficial and rate-limited. The interface keeps tests offline and keeps the ratio maths independent of the source. Matches the learner's D3 (yfinance only) at the adapter level. |
| D3 | Company data | Real tickers | **Fictional company** with JSON statements in fixtures | Safe to publish. Ratios are checkable by hand. |
| D4 | Ratio maths | Library call | **Plain Python with `Decimal`** | Money and ratio maths are never LLM output (AGENTS.md). `Decimal` gives exact, testable values. |
| D5 | Working memory | Session object | **LangGraph state** (TypedDict) | One object per run; easy to test and trace. |
| D6 | Episodic memory | `SQLiteSession` + ChromaDB | **Store interface** (`put`, `recent`, both scoped by `user_id`) with an in-memory implementation | Keeps the Part 1 build offline. The interface matches the Trip Buddy `BaseStore` shape so Postgres can drop in later (ADR-002). |
| D7 | News loop | LLM judge only | **Writer, rubric evaluator (LLM returns JSON verdict), revise, max 3 rounds** | The learner design checks facts in code first. Here code checks quote grounding in the summary; the LLM rubric judges the news digest for accuracy, guidance coverage and invented numbers. |
| D8 | Trade call relay | 3 LLM agents pass a JSON string | **Ratios and stance in Python**; bull and bear write plain text; the PM writes `PMNotes` JSON | Learner design D4: retrieval and decision facts come from code; LLM writes the reasons. |
| D9 | Buy / Hold / Sell rule | Prompt-based | **Threshold table in Python** (`decision.py`) | Deterministic, auditable, unit-tested with exact cases. Recorded in ADR-003. |
| D10 | Model output shape | `with_structured_output` | **JSON text parsed into Pydantic** | Works offline with `GenericFakeChatModel` and with any provider (AGENTS.md). Recorded in ADR-001. |
| D11 | Tool use | `bind_tools` / function calling | **JSON action parsed into `ToolAction`; Python runs the retriever; at most 3 steps** (`agents/ratio_lookup.py`) | One code path offline and live, same as D10. The model picks a ratio name and year; it never picks a value. Recorded in ADR-001. |

## 5. Architecture

```mermaid
flowchart LR
    START((start)) --> load[load_company<br/>statements + price via adapter]
    load --> ratios[compute_ratios<br/>Decimal, python]
    ratios --> lookups[ratio_lookups<br/>LLM JSON action, retriever tool, max 3 steps]
    lookups --> summary[summarise_call<br/>LLM, Pydantic CallSummary]
    summary --> news[news_loop<br/>writer, evaluator, revise, max 3]
    news -- "fail and rounds < 3" --> news
    news --> bull[bull_analyst<br/>LLM text]
    bull --> bear[bear_analyst<br/>LLM text]
    bear --> pm[portfolio_manager<br/>python stance + LLM rationale]
    pm --> memo[write_memory<br/>episodic store, per user_id]
    memo --> END((end))
```

**Note on the fan-out:** bull and bear both read the same ratios and summary. Run them in order (bull, then bear) in Part 1 to keep the graph simple. Parallel fan-out is a stretch phase.

### Components (package `app/`)

| Module | Responsibility |
|---|---|
| `core/llminfo.py` | `get_llm(max_tokens)`; raises `ValueError` on missing config |
| `core/config.py` | Reads env var names; no secrets in code |
| `market/base.py` | `MarketDataSource` protocol: `latest_price(ticker) -> PriceQuote` |
| `market/yfinance_source.py` | yfinance adapter (not used in tests) |
| `market/stub_source.py` | Fixture-backed stub for tests and offline demos |
| `finance/schemas.py` | Pydantic models: `Statements`, `NewsItem`, `CallSummary`, `NewsDraft`, `RubricVerdict`, `ToolAction`, `PMNotes`, `TradeCall` |
| `finance/fixtures_io.py` | Loads statements JSON and transcript text from a path |
| `finance/ratios.py` | Four ratio functions, `Decimal` only |
| `finance/retriever.py` | `lookup_ratio(ratios, name, year)` and `make_ratio_tool(ratios)`, a LangChain `@tool` bound to one company |
| `finance/decision.py` | Threshold table and `stance_from_ratios(...)` |
| `finance/quotes.py` | Checks each quoted line exists in the transcript |
| `memory/store.py` | `EpisodicStore` protocol; `InMemoryEpisodicStore` |
| `agents/summariser.py` | Earnings-call summary node |
| `agents/ratio_lookup.py` | JSON action loop over the ratio retriever tool; step limit |
| `agents/news_loop.py` | Writer, evaluator, revise; loop limit |
| `agents/trade_call.py` | Bull, bear, PM nodes |
| `graph.py` | Builds the `StateGraph`; `build_graph(*, llm, market, store, data_dir)` |
| `cli.py` | `python -m app.cli --user-id ... --ticker ...` prints the memo |

## 6. State and contracts

```python
class CallState(TypedDict, total=False):   # user_id is NOT in state: it comes from config only
    ticker: str
    statements: dict[str, Any]              # two years, validated by Statements
    ratios: dict[str, dict[str, str]]       # {year: {ratio name: Decimal as string}}
    lookups: list[str]                      # results of the ratio lookup loop, as text
    price: dict[str, Any] | None            # PriceQuote as dict; stub in tests
    transcript: str
    news: list[dict[str, Any]]
    recalled_notes: list[str]               # episodic notes for this user_id, context only
    summary: dict[str, Any]                 # CallSummary as dict
    news_draft: dict[str, Any]              # {"bullets": [...]}
    news_feedback: str
    news_round: int                         # 0..3
    news_passed: bool
    bull_case: str
    bear_case: str
    trade_call: dict[str, Any]              # TradeCall as dict; stance set by decision.py
    warnings: Annotated[list[str], operator.add]  # nodes append
```

Pydantic contracts (all v2):
- `CallSummary`: `key_points: list[str]` (3 to 5), `guidance: str`, `risks: list[str]`, `quotes: list[str]` (a quote that is not in the transcript is dropped and reported as a warning).
- `RubricVerdict`: `accurate: bool`, `covers_guidance: bool`, `no_invented_numbers: bool`, `feedback: str`. Score = all three booleans true.
- `ToolAction`: `action` is `get_ratio` or `finish`; `name` and `year` pick the ratio to fetch. The model never supplies a value; the retriever returns it.
- `TradeCall`: `stance: Literal["BUY","HOLD","SELL"]`, `rationale: str`, `key_risk: str`. The stance field is filled from `decision.py`, not from the LLM. The PM prompt receives the stance and writes only the rationale.

## 7. Data and memory

| Data | Where | Read by |
|---|---|---|
| Statements (two years) | `tests/fixtures/blue_harbor_statements.json` | `fixtures_io.py` |
| Earnings-call transcript | `tests/fixtures/blue_harbor_call.txt` | `fixtures_io.py` |
| News list (fictional) | `tests/fixtures/blue_harbor_news.json` | news loop (writer's source list) |
| Price | adapter (`StubMarketSource` in tests) | `load_company` |
| Episodic notes | `EpisodicStore` (`put`, `recent`), always filtered by `user_id` | `write_memory` (write), `load_company` (recall) |

- The store API: `put(user_id, note)`, `recent(user_id, limit)`. Every call takes `user_id` as a required argument. There is no method that returns notes for all users.
- The per-user filter sits in the store, not in the prompt. The LLM never sees another user's notes because the node only asks the store for the current `user_id`.

## 8. Security and isolation

- `user_id` enters through `config["configurable"]["user_id"]`. The CLI sets it from `--user-id`. The LLM never chooses it.
- Every episodic read and write takes `user_id`. A test writes notes for two users and checks that each user sees only their own.
- Ratio and threshold inputs come from fixtures or the adapter, not from model text.
- No secrets in code. `.env.example` lists variable names only. Live keys are read by `core/config.py`. If a key is missing, `get_llm` raises `ValueError`.
- Disclaimer appended by code in the final memo, not by the model.
- No broker call exists in this project. "Trade call" is printed text.

## 9. Failure modes

| Failure | Handling | Test that proves it |
|---|---|---|
| Missing statement year or field | `Statements` validation raises a clear error; ratio function raises `ValueError` on zero denominator | `test_ratios.py::test_zero_denominator_raises` |
| Zero denominator (equity, current liabilities, revenue) | Raise, never return `inf` or a default | `test_ratios.py::test_zero_denominator_raises` |
| LLM returns invalid JSON for summary | Retry once with the parse error in the prompt; then the node returns a `warnings` entry and an empty summary, and the graph still ends | `test_summariser.py::test_bad_json_is_retried_once_then_warns` |
| LLM invents a quote | `quotes.py` drops or flags any quote that is not a transcript substring; the summary shows a warning | `test_quotes.py::test_invented_quote_is_flagged` |
| Evaluator-optimizer never passes | Loop stops at round 3; the last draft is kept and a warning is added | `test_news_loop.py::test_loop_stops_at_three_writer_rounds_when_the_evaluator_always_fails` |
| Evaluator returns bad JSON | Counts as a fail for that round; loop continues to the limit | `test_news_loop.py::test_invalid_verdict_counts_as_a_fail_and_loops_back` |
| Market source down (rate limit, network) | Adapter raises; `load_company` catches it, records a warning, and sets `price` to `None`. The run continues, and the memo's Warnings section shows it. The trade call does not use the price. | `test_market.py::test_source_failure_becomes_a_warning_and_the_run_continues` |
| Cross-user memory read | Store requires `user_id`; no global read method | `test_memory.py::test_two_users_are_isolated` |
| Restart (lost in-memory store) | Expected for Part 1; notes are lost. Documented in ADR-002. Postgres store is a later phase. | Manual note in the README |
| Double run with same user | Each run appends one note (a plain string, no id); no dedupe is needed for Part 1 | `test_memory.py::test_put_appends_and_recent_returns_the_latest_in_order` |
| Threshold edge (exactly on a boundary) | Sell tests are strict: a value exactly on a sell line is not a sell. Buy tests are inclusive: exactly on a buy line is a buy. Everything else is HOLD; boundaries tested | `test_decision.py::test_threshold_cases` (boundary cases in `stance_cases.json`) |
| Model asks for an unknown ratio or year | `lookup_ratio` raises `KeyError`; the loop records it as an observation and the model may try again | `test_ratio_lookup.py::test_unknown_ratio_becomes_an_observation_and_the_loop_goes_on` |
| Ratio lookup never finishes | Loop stops after 3 steps; a warning is added; analysts see the lookups so far | `test_ratio_lookup.py::test_loop_stops_at_the_step_limit_with_a_warning` |
| Writer reply does not parse | Placeholder draft; the evaluator is not called and the round fails, so the placeholder never passes | `test_news_loop.py::test_invalid_writer_reply_is_failed_without_asking_the_evaluator` |

## 10. Evaluation plan

| Check | Type | Dataset | Target |
|---|---|---|---|
| Ratio maths | Offline pytest | Hand-computed `Decimal` values for the fictional company, years 1 and 2 | 100% exact |
| Threshold stance | Offline pytest | 8 hand-written ratio sets (clear Buy, clear Sell, Hold, each boundary) | 100% |
| Quote validity | Offline check in code | Summary quotes against the transcript | 100% substrings |
| News loop bound | Offline pytest | Evaluator stub that always fails | Exactly 3 writer rounds |
| Ratio lookup loop | Offline pytest | Scripted lookups: valid, unknown name, never finishes, bad JSON | At most 3 steps; errors become observations |
| Memory isolation | Offline pytest | Two user_ids, one note each | 0 leaks |
| Summary quality (rubric) | **Live eval** (not run in tests) | 3 fictional calls, judged by the rubric evaluator | Rubric passes on at least 2 of 3 after loop |
| Stance rationale faithfulness | **Live eval** | 8 threshold cases, LLM rationale checked for numbers that match the ratio set | 100% numbers match |

Offline tests use `GenericFakeChatModel` (scripted JSON text for the lookup actions, summary, verdict and rationale nodes) and `StubMarketSource` (fixture-backed price). No embeddings are used in Part 1, so no embedding fake is needed. No network.

## 11. Cost and latency budget

| Node | Calls per run | Tokens (est.) | Notes |
|---|---|---|---|
| summarise_call | 1 (+1 retry) | 4k in, 0.6k out | Transcript is the big input |
| news writer | up to 3 | 1.5k in, 0.4k out each | Writer sees the news list |
| news evaluator | up to 3 | 1k in, 0.2k out each | JSON verdict |
| ratio lookup | up to 3 | 0.5k in, 0.1k out each | JSON action; names and years only, no values |
| bull analyst | 1 | 1k in, 0.3k out | |
| bear analyst | 1 | 1k in, 0.3k out | |
| PM rationale | 1 | 1k in, 0.2k out | Stance already fixed |

Upper bound: 13 calls with no retries (summary 1, writer 3, evaluator 3, lookups 3, bull 1, bear 1, PM 1). Each JSON call may retry once, so the hard bound is 24 calls. The rows sum to about 16k input and 3.5k output tokens per run.
*Review pass note:* the old total (about 20k in, 4k out) did not match its rows, which summed to 14.5k in and 3.2k out before the lookup step. The total now comes from the rows. At Haiku-class prices the cost is well under ₹10 per run; the exact price is a live measurement, not a number in this doc. Latency is dominated by the summary and the loop. Target p95 under 45 s live.

## 12. Open questions

1. Should the news list come from a fixture only, or from a search tool later? (Fixture for Part 1.)
2. Does the PM node need a second model call to check the rationale against the ratios, or is the number check in code enough? (Code check first, LLM judge only if needed.)
3. Where should the episodic store live once Postgres is added: a new table or the Trip Buddy `BaseStore`? (Decide in Phase 7.)
4. Do we need a yfinance rate-limit cache? (Stub only for Part 1; cache is a stretch.)

## 13. Four senior interview questions

1. **Why does the stance come from Python and not from the model?** Hint: auditability, repeatability, and the same input giving the same call. Ask yourself what happens to a review when the model changes.
2. **How do you stop an evaluator-optimizer loop from running forever, and what do you return when it never passes?** Hint: a round counter in state, a hard limit, and a warning path with the last draft kept.
3. **Your market data source is unofficial and rate-limited. How do you keep tests and demos reliable?** Hint: an adapter protocol, a stub implementation, and a clear failure path that carries a warning.
4. **Episodic memory is per user. Where is the isolation enforced, and how would you prove it?** Hint: the store API requires `user_id`; the test writes for two users and reads back each one's notes.
