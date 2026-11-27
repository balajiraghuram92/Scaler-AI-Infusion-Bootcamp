# p02 Finance Part 1: earnings-call summariser and three-agent trade call

> **This is not investment advice.** It is an educational demo. The company, its statements, its call transcript, its news and its prices are all **fictional** (Blue Harbor Logistics Ltd, ticker BHLX). Nothing here places a trade or contacts a broker.

## What it does

Given a company's two years of statements, an earnings-call transcript and a news list, it:

1. Computes 18 ratios in plain Python with `Decimal`: profitability, valuation, leverage and liquidity (Lab 2A's list, plus debt to equity).
2. Looks up ratios through a retriever tool. The model asks for one ratio and year at a time as JSON; Python runs the tool and returns the value. At most 3 steps.
3. Summarises the call with an LLM, with typed figures (revenue in USD millions, growth in percent, EPS or null). Any quote not found word for word in the transcript is dropped and reported.
4. Writes a news digest in an evaluator-optimizer loop. Code checks each bullet's source (two-day window, allowed source, cited id) before the LLM rubric judges it. At most 3 writer rounds.
5. Runs a three-agent trade call: a bull analyst, a bear analyst and a portfolio manager.
6. Sets Buy / Hold / Sell and a three-line watchlist with Python threshold rules. The LLM writes only the rationale and the key risk. A check reports any number in the PM's words that no fact supports.
7. Writes a journal page (LLM JSON), saves one episodic note per run for that `user_id`, and recalls the latest notes on the next run.

The memo is built in code. Cited news shows its link, and the disclaimer is added by code.

Also in the package, not run by the batch graph: a rebalancing chat turn (Lab 2B) with working memory passed in and out, and the Decimal rebalancing rules it checks against.

## Layout

```
code/
  app/
    cli.py                 command line entry point (--as-of defaults to 2026-11-20)
    graph.py               LangGraph StateGraph wiring (named node functions, no lambdas)
    state.py               working memory (the run's state)
    memo.py                printed memo: watchlist, news links, disclaimer added in code
    evals.py               offline eval table (ratio maths and stance rules)
    core/                  env access, LLM factory, JSON and text calls, user_id from config
    finance/               schemas, ratios (registry, core, liquidity), retriever, guards, news rules, decision, rebalance, prompts, fixtures, trend, surprise, consistency (27 Nov)
    market/                price port, stub source, yfinance adapter (optional, never used in tests)
    memory/store.py        episodic store interface, in-memory, newest 50 per user; require_user
    memory/cabinet.py      episodic cabinet (27 Nov): notes searched by meaning, per user, in memory
    memory/decay.py        forgetting curve (27 Nov): retention by age and recalls
    agents/                summariser, ratio lookup loop, news loop, trade call, journal, rebalance chat
  tests/
    fixtures/              fictional statements, transcript, news, price, expected ratios, stance cases
    helpers.py             scripted fake chat model, prompt recorder and canned replies (no network)
  requirements.txt
  .env.example             variable names only
  pytest.ini
```

## Setup

Python 3.11 or newer.

```bash
cd code
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Offline tests (no network, no keys)

```bash
cd code
python -m pytest
python -m app.evals                  # prints the offline eval table
```

The tests use a scripted fake chat model (`GenericFakeChatModel`) and a stub price source. They cover:

- Ratio maths with exact `Decimal` values for all 18 ratios and both years, plus the zero-denominator errors.
- The ratio retriever by name and year, a malformed year, and a scripted tool call.
- Input and tool guardrails: ticker format, fiscal-year format, and output numbers the PM invents.
- The ratio lookup loop: one lookup then finish, unknown and malformed inputs returned as observations, the 3-step limit, and an invalid reply.
- Buy / Hold / Sell thresholds, including each boundary, and the watchlist.
- Quote grounding: invented quotes are dropped. Figures written as text are rejected.
- Summariser retry on bad JSON.
- News rules: stale, unsourced, unknown and off-list bullets fail in code, before the evaluator.
- The news loop stops at 3 writer rounds when the evaluator always fails, and stops early on a pass.
- Rebalancing rules from the page's three portfolio states, and the chat's second turn seeing the first.
- The journal: a valid page is kept, an invalid one is skipped with a warning.
- Episodic memory isolation between two `user_id` values, recall for the same user, and the newest-50 cap.
- A failing price source becomes a warning, not a crash. A missing `user_id` and a missing `as_of` stop the run before any model call.

### Which tests collect at which phase

Run `pytest tests/<file>` for the phase you are on. Each file imports only its phase's modules or earlier ones.

| Phase | Test files |
|---|---|
| P0 | `test_llminfo.py` |
| P1 | `test_prompts.py` |
| P2 | `test_ratios.py`, `test_retriever.py`, `test_guards.py`, `test_market.py` (stub tests; the failure test imports `app.graph` inside itself) |
| P3 | `test_memory.py`, `test_rebalance.py`, `test_rebalance_chat.py` |
| P4 | `test_summariser.py`, `test_quotes.py` |
| P5 | `test_news_rules.py`, `test_news_loop.py` |
| P6 | `test_decision.py`, `test_ratio_lookup.py`, `test_trade_call.py` |
| P7 | `test_journal.py`, `test_graph.py`, `test_market.py` (whole file), then the full `python -m pytest` |
| P9 (27 Nov) | `test_ratio_modules.py`, `test_trend.py`, `test_surprise_and_consistency.py`, `test_decay_and_cabinet.py`, `test_guards_extra.py` |

## Live run (optional, uses your LLM)

Copy `.env.example` to `.env` and fill in these variable names with your own values:

- `AZURE_HAIKU_ENDPOINT`
- `AZURE_API_KEY`
- `AZURE_HAIKU_MODEL_NAME`

Never commit `.env`. Then run:

```bash
cd code
python -m app.cli --user-id user-asha --ticker BHLX --as-of 2026-11-20
```

The CLI prints the memo. It uses an in-process memory store, so notes do not survive a new CLI run. The Postgres store is a later phase (ADR-002). The fixture news is dated 10 to 19 Nov 2026, so for the window to hold items pass an as-of date near 20 Nov 2026. For live news pass today's date and a live news adapter (not built).

## Verify on first install

Nothing has been run yet. On the first `pip install` and `pytest`, check these import paths and options, which the review pass could not confirm by running:

- `langchain_core.language_models.fake_chat_models.GenericFakeChatModel` accepts `callbacks=` (`tests/helpers.py`).
- `langchain_core.callbacks.BaseCallbackHandler` honours the `raise_error` class attribute (`tests/helpers.py`).
- `ChatAnthropic` accepts `model`, `api_key` and `base_url` as constructor names (`app/core/llminfo.py`, `tests/test_llminfo.py`). Since 27 Nov it also gets `timeout` and `max_retries`; `tests/test_llminfo.py` reads `llm.default_request_timeout`, so if the installed version names that attribute differently, fix the test and this line together.
- `langchain_core.tools` exports `BaseTool` and `tool`, and `tool.invoke` re-raises a `KeyError` and a `ValueError` unchanged (`app/finance/retriever.py`, `app/agents/ratio_lookup.py`).
- `langgraph.graph` exports `START`, `END` and `StateGraph`, and `add_conditional_edges` takes a path list (`app/graph.py`).
- Pydantic v2 accepts `Field(pattern=...)` on a `str` and `Decimal | None` with a default of `None` (`app/finance/schemas.py`).
- Parsing a JSON number into `Decimal` keeps `Decimal("1500")` equal to `1500` in `test_summariser.py`.

## Decisions

- `docs/DESIGN.md`: scope table from the site page, problem, requirements, decisions table (where this differs from the course design), architecture, failure modes.
- `docs/PHASES.md`: nine phases, each with a testable "done when".
- `docs/adr/ADR-001`: JSON text parsed into Pydantic, not `with_structured_output`; the ratio lookup loop follows the same rule.
- `docs/adr/ADR-002`: episodic memory behind a store interface, in-memory for now.
- `docs/adr/ADR-003`: the stance comes from Python thresholds; the LLM writes the rationale.
- `docs/adr/ADR-004`: the course's OpenAI, Gemini, Llama, LlamaIndex and SQLite pieces map to LangGraph, ChatAnthropic and plain state.
- `docs/adr/ADR-005`: news from a fictional fixture with an allow-list, not a hosted web search.
- `docs/adr/ADR-006`: fictional statements; prices behind a port; the LLM never chooses a ticker's data source.
- `docs/adr/ADR-007`: code checks on news sources run before the LLM judge.

## Not tested here

- The live LLM output quality (rubric pass rate, rationale claims, whether the model follows the JSON action shape): live evals, not run offline.
- The yfinance adapter. It is unofficial and needs the network. Only the stub is tested.
- Any UI. No Gradio, Streamlit or React screen is part of this project.
- A Postgres or pgvector store, and a Chroma store with live embeddings (Lab 2C). Reference code not written: it needs a live embedding key. The in-memory cabinet is built and tested offline (27 Nov).
- The Lab 1B knowledge-cutoff experiment against a live model. A manual step.
- Restart behaviour. In-memory notes are lost when the process ends, which is expected for Part 1.
- The rebalancing chat inside the batch graph. It is a separate function.

## Review pass (26 Nov 2026, static read only; nothing was run)

Changes:

- `app/graph.py`: lambda nodes replaced by named functions (`summarise`, `draft_news`, `review_news`, `bull`, `bear`, `pm`, `look_up_ratios`).
- `app/graph.py`, `app/agents/ratio_lookup.py` (new), `app/state.py` (`lookups`), `app/finance/schemas.py` (`ToolAction`), `app/finance/prompts.py` (`ratio_step_prompt`), `app/agents/trade_call.py`: the tool-call step is wired after `compute_ratios`; the model returns a JSON action, Python runs `get_ratio`, the result goes back to the model, at most 3 steps. The analysts see the lookups.
- `tests/helpers.py`: `PromptRecorder` is attached to the model with `scripted(..., recorder=...)` and sets `raise_error = True`.
- `app/agents/news_loop.py`: an unparsed writer reply becomes a placeholder that `evaluate_news` fails without calling the model.
- `app/market/yfinance_source.py`: price no longer goes through `float` rounding.
- Tests: `tests/test_ratio_lookup.py` (new), `tests/test_news_loop.py` (invalid writer reply), `tests/test_prompts.py` (ratio prompt), `tests/test_graph.py`, `tests/test_trade_call.py` (recorder signature).

## Fix pass (27 Nov 2026, static read only; nothing was run)

Scope from the site page is in DESIGN.md. One line per change:

- Scope: 48-row table in `docs/DESIGN.md` (covered, covered by design or reading, out of scope with reasons).
- Ratios: `app/finance/ratios.py` now computes 18 ratios (Lab 2A's 17 names plus debt to equity), with the year-end share price and shares for valuation. Short-term coverage is out of scope (formula not on the page).
- Fixtures: `blue_harbor_statements.json` has 16 fields per year; `expected_ratios.json` has all 18 names; hand-computed values are in `test_ratios.py`.
- Guardrails: `app/finance/guards.py` (ticker, fiscal year, unsupported numbers), wired into `load_company`, `finance/retriever.py` (`check_year`) and `agents/trade_call.py`.
- Input order: `load_company` checks `user_id` first, then the ticker, then `as_of`.
- Task guardrail: `compute_ratios_node` stops on empty ratios.
- News: `NewsItem.url` (https), fixture dates moved to 10 to 19 Nov, `app/finance/news_rules.py` (window, allow-list, cited id), checked in `evaluate_news` before the LLM (ADR-007).
- Memo: news bullets show cited links; watchlist shown; as-of date in the title.
- Figures: `CallFigures` in `CallSummary` (Lab 1A typed numbers); summary prompt carries `AS OF` (Lab 1B).
- Watchlist: `app/finance/decision.py` `watchlist()`, stored on `TradeCall.watchlist` (Lab 2F).
- PM output guardrail: numbers in the PM text that no fact supports become a warning (`app/finance/guards.py`).
- Journal: `app/agents/journal.py` and `EpisodicNote` (Lab 2C); the batch graph runs it after the PM and before the memory write.
- Store: `InMemoryEpisodicStore` keeps the newest 50 notes per user.
- Rebalancing: `app/finance/rebalance.py` (Lab 2B rules) and `app/agents/rebalance_chat.py` (history passed in and out).
- Tests: new `test_guards.py`, `test_news_rules.py`, `test_rebalance.py`, `test_rebalance_chat.py`, `test_journal.py`; extended `test_ratios.py`, `test_retriever.py`, `test_ratio_lookup.py`, `test_summariser.py`, `test_news_loop.py`, `test_decision.py`, `test_trade_call.py`, `test_prompts.py`, `test_memory.py`, `test_graph.py`.
- Import order: `test_market.py` imports `app.graph` inside the one test that needs it; the stub tests only need P2 modules.
- ADRs: ADR-004 (stack), ADR-005 (news source), ADR-006 (market and ratio data), ADR-007 (code checks before the judge); ADR-003 updated for the output guardrail.
- STAGES: rewritten to cover the new phases, with the phase-end block for every phase, including Phase 0.
- Docs: `docs/PHASES.md` rewritten with the per-phase test files and the new rows.

## Open items after the fix pass

- Nothing has been run. Every result is untested.
- A live model may not follow the JSON action shape. Retry, the step limit and the warning cover it; check on the first live run.
- Import paths and options listed under "Verify on first install" are unconfirmed until `pip install`.
- The yfinance adapter has no offline test (needs the network).
- A live news search adapter is not built (reference code not written; it needs a live source and key).
- The Chroma or pgvector store with live embeddings is not built (reference code not written). The in-memory cabinet is built and tested with a fake embedding (27 Nov).

## Closed in the 27 Nov open-items pass

- **Provider timeout and retries.** `get_llm` passes a 60 s timeout and 2 SDK retries; `LLM_TIMEOUT_SECONDS` overrides the timeout, and a bad value fails fast. Tests: `tests/test_llminfo.py`.
- **Ratio module split.** `ratios.py` (161 lines) is now `ratios_core.py` (profitability and valuation), `ratios_liquidity.py` (leverage and liquidity) and a registry in `ratios.py` that re-exports every name. Tests: `tests/test_ratio_modules.py`.
- **Trend detector (site 2.5).** `finance/trend.py`: 20-day moving average and the five-day comparison, in Decimal. Tests: `tests/test_trend.py`.
- **Earnings surprise (site 2.5).** `finance/surprise.py`: `surprise_pct` (the site example gives 4.17) and `surprise_label`. Tests: `tests/test_surprise_and_consistency.py`.
- **Self-consistency vote (site 2.5).** `finance/consistency.py`: `parse_final`, `majority` (None on a tie) and `self_consistency`. Wired into the PM node behind `pm_vote_paths` (default 0, CLI `--pm-votes`; DESIGN open question 8). Tests: `tests/test_surprise_and_consistency.py`.
- **Forgetting curve (site 2.8).** `memory/decay.py`: `retention` and `stability` (7-day house base, doubled per recall). Tests: `tests/test_decay_and_cabinet.py`.
- **Vector cabinet (site 2.4), in memory.** `memory/cabinet.py`: `EpisodicCabinet` takes any LangChain `Embeddings`, searches per user by similarity times retention, and gives each returned note one recall. Tests: `tests/test_decay_and_cabinet.py` (a keyword embedding stands in for the live one).
- **Guardrail extras.** `finance/guards.py`: `check_not_restricted` (the list is a learner decision), `account_like_numbers` and `risks_without_ratio`. The PM node in `agents/trade_call.py` warns on a key risk with no ratio name and on account-like numbers. Tests: `tests/test_guards_extra.py`; the assertion in `tests/test_trade_call.py` now checks the first warning and that a "names no ratio" warning exists.
- **Scope table.** `docs/DESIGN.md` section 0: S7 and S17 moved to "covered by reading"; S12, S27, S30, S32, S36, S40 and S44 now name the code; S37 and S43 are learner decisions. Section 12 adds open questions 7 to 15.

## Open items after the 27 Nov pass

- Nothing has been run. Every result is untested, including the new tests.
- Learner decisions (DESIGN section 12): the trend and vote wiring (7, 8), restricted tickers (9), free-text scope (10), hierarchical summaries (11), the risk-to-ratio rule (12), short-term coverage (13), the decay base (14).
- Live parts, reference not written: the live news adapter, the Chroma or pgvector store with live embeddings, the live yfinance tool (ADR-006), the Lab 1B model experiment. The LlamaIndex ReAct of Lab 2D is out of scope (DESIGN S31, ADR-004).
- A live model may not follow the JSON action shape. Retry, the step limit and the warning cover it; check on the first live run.
- Import paths and options listed under "Verify on first install" are unconfirmed until `pip install`.
- The yfinance adapter has no offline test (needs the network).

## Closed in the 28 Nov build pass

- PM stance vote wired behind a flag: `app/agents/stance_vote.py` (new); `portfolio_manager(vote_paths=...)` in `app/agents/trade_call.py`; `build_graph(pm_vote_paths=...)` in `app/graph.py`; `--pm-votes` in `app/cli.py`. Default 0 (off). Tests: `tests/test_stance_vote.py`.
- Restricted tickers wired: `build_graph(restricted=...)` passes the list to `load_company`, which calls `check_not_restricted` before any data call. Default empty. Test: `tests/test_guards_extra.py::test_the_graph_stops_a_restricted_ticker_before_any_data_call`.
- Open-question defaults recorded in `docs/DESIGN.md` section 12 (items 7 to 15, "Decided 28 Nov: reference default; learner may change").
- DESIGN rows S27, S30, S32, S44 relabelled "module only, not wired into `app/graph.py`" (the smaller honest option; the graph never calls `memory/cabinet.py`, `memory/decay.py`, `finance/trend.py` or `finance/surprise.py`). Their module tests still pass; nothing new is wired.
- `docs/STAGES.md` Stage 9.4 added (real line numbers); Stage 9.2 known issues updated.

Test run on 28 Nov: `pytest -q -p no:cacheprovider .` from `code/`, 156 passed (the S27/S44 relabel added no tests).
