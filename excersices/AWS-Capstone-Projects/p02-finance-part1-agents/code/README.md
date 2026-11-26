# p02 Finance Part 1: earnings-call summariser and three-agent trade call

> **This is not investment advice.** It is an educational demo. The company, its statements, its call transcript, its news and its prices are all **fictional** (Blue Harbor Logistics Ltd, ticker BHLX). Nothing here places a trade or contacts a broker.

## What it does

Given a company's two years of statements, an earnings-call transcript and a news list, it:

1. Computes four ratios in plain Python with `Decimal`: ROE, gross margin, debt to equity, current ratio.
2. Looks up ratios through a retriever tool. The model asks for one ratio and year at a time as JSON; Python runs the tool and returns the value. At most 3 steps.
3. Summarises the call with an LLM. Any quote not found word for word in the transcript is dropped and reported.
4. Writes a news digest in an evaluator-optimizer loop: writer, rubric evaluator, revise. At most 3 writer rounds.
5. Runs a three-agent trade call: a bull analyst, a bear analyst and a portfolio manager.
6. Sets Buy / Hold / Sell with Python threshold rules. The LLM writes only the rationale and the key risk.
7. Saves one episodic note per run for that `user_id`, and recalls the latest notes on the next run.

The memo is built in code, and the disclaimer is added by code.

## Layout

```
code/
  app/
    cli.py                 command line entry point
    graph.py               LangGraph StateGraph wiring (named node functions, no lambdas)
    state.py               working memory (the run's state)
    memo.py                printed memo, disclaimer added in code
    evals.py               offline eval table (ratio maths and stance rules)
    core/                  env access, LLM factory, user_id from config, one model-call path
    finance/               schemas, ratios, retriever tool, thresholds, quote check, prompts, fixture loaders
    market/                price port, stub source, yfinance adapter (optional, never used in tests)
    memory/store.py        episodic store interface and in-memory implementation
    agents/                summariser, ratio lookup loop, news loop, trade call
  tests/
    fixtures/              fictional statements, transcript, news, price, expected values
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

- Ratio maths with exact `Decimal` values, including rounding and zero denominators.
- The ratio retriever by name and year, and a scripted tool call.
- The ratio lookup loop: one lookup then finish, an unknown ratio returned as an observation, the 3-step limit, and an invalid reply.
- Buy / Hold / Sell thresholds, including each boundary.
- Quote grounding: invented quotes are dropped.
- Summariser retry on bad JSON.
- The news loop stops at 3 writer rounds when the evaluator always fails, and stops early on a pass.
- A writer reply that does not parse is failed without asking the evaluator.
- The portfolio manager cannot change the Python stance.
- Episodic memory isolation between two `user_id` values, and recall for the same user.
- A failing price source becomes a warning, not a crash.

## Live run (optional, uses your LLM)

Copy `.env.example` to `.env` and fill in these variable names with your own values:

- `AZURE_HAIKU_ENDPOINT`
- `AZURE_API_KEY`
- `AZURE_HAIKU_MODEL_NAME`

Never commit `.env`. Then run:

```bash
cd code
python -m app.cli --user-id user-asha --ticker BHLX
```

The CLI prints the memo. It uses an in-process memory store, so notes do not survive a new CLI run. The Postgres store is a later phase (ADR-002).

## Verify on first install

Nothing has been run yet. On the first `pip install` and `pytest`, check these import paths and options, which the review pass could not confirm by running:

- `langchain_core.language_models.fake_chat_models.GenericFakeChatModel` accepts `callbacks=` (`tests/helpers.py`).
- `langchain_core.callbacks.BaseCallbackHandler` honours the `raise_error` class attribute (`tests/helpers.py`).
- `ChatAnthropic` accepts `model`, `api_key` and `base_url` as constructor names (`app/core/llminfo.py`, `tests/test_llminfo.py`).
- `langchain_core.tools` exports `BaseTool` and `tool`, and `tool.invoke` re-raises a `KeyError` unchanged (`app/finance/retriever.py`, `app/agents/ratio_lookup.py`).
- `langgraph.graph` exports `START`, `END` and `StateGraph`, and `add_conditional_edges` takes a path list (`app/graph.py`).

## Decisions

- `docs/DESIGN.md`: problem, requirements, decisions table (where this differs from the course design), architecture, failure modes.
- `docs/PHASES.md`: nine phases, each with a testable "done when".
- `docs/adr/ADR-001`: JSON text parsed into Pydantic, not `with_structured_output`; the ratio lookup loop follows the same rule.
- `docs/adr/ADR-002`: episodic memory behind a store interface, in-memory for now.
- `docs/adr/ADR-003`: the stance comes from Python thresholds; the LLM writes the rationale.

## Not tested here

- The live LLM output quality (rubric pass rate, rationale faithfulness, whether the model follows the JSON action shape): live evals, not run offline.
- The yfinance adapter. It is unofficial and needs the network. Only the stub is tested.
- Any UI. No Gradio, Streamlit or React screen is part of this project.
- A Postgres or pgvector store. Not built in Part 1.
- Restart behaviour. In-memory notes are lost when the process ends, which is expected for Part 1.

## Review pass (26 Nov 2026, static read only; nothing was run)

Changes:

- `app/graph.py`: lambda nodes replaced by named functions (`summarise`, `draft_news`, `review_news`, `bull`, `bear`, `pm`, `look_up_ratios`).
- `app/graph.py`, `app/agents/ratio_lookup.py` (new), `app/state.py` (`lookups`), `app/finance/schemas.py` (`ToolAction`), `app/finance/prompts.py` (`ratio_step_prompt`), `app/agents/trade_call.py`: the tool-call step is wired after `compute_ratios`; the model returns a JSON action, Python runs `get_ratio`, the result goes back to the model, at most 3 steps. The analysts see the lookups.
- `tests/helpers.py`: `PromptRecorder` is attached to the model with `scripted(..., recorder=...)` and sets `raise_error = True`. The counts were already calls to the chat model; the wrapper change makes the recorder count the object the graph calls and fail loudly. Happy-path model calls: 6 became 8.
- `app/agents/news_loop.py`: an unparsed writer reply becomes a placeholder that `evaluate_news` fails without calling the model. Before, the code relied on the evaluator to fail it.
- `app/market/yfinance_source.py`: price no longer goes through `float` rounding; it is `Decimal(str(...)).quantize(...)`.
- Tests: `tests/test_ratio_lookup.py` (new, 4 tests); `tests/test_news_loop.py` (invalid writer reply); `tests/test_prompts.py` (ratio prompt); `tests/test_graph.py` (8 calls, lookups asserted); `tests/test_trade_call.py` (recorder signature).
- `docs/DESIGN.md`: F3 reworded, F11 added; D8 corrected (bull and bear write plain text); D11 added; §5 diagram and components; §6 `lookups` and `ToolAction`; §9 market row said the trade call notes a missing price (it does not), double-run row said notes have ids (they do not), threshold row misdescribed `>=` and `<`, three new failure rows; §10 eval row; §11 table row, token total corrected from 20k in and 4k out to about 16k in and 3.5k out (the rows sum to that), and the call bound stated as 13, or 24 with retries.
- `docs/PHASES.md`: P5 and P6 done-when and build updated; P6 time 2.5 h to 3 h.
- `docs/adr/ADR-001`: tool-loop consequence. `docs/adr/ADR-003`: the threshold rules are now stated; the old text described a "return on equity band" the code does not have.
- Decimal check: FY2024 and FY2025 ratios (fixture, `expected_ratios.json`, `test_ratios.py`, `test_retriever.py`), the 8 stance cases and the 48.25 price were recomputed by hand. All correct; no expected value changed.

Open issues:

- Nothing has been run. Every result is untested.
- A live model may not follow the JSON action shape. Retry, the step limit and the warning cover it; check on the first live run.
- Import paths and options listed under "Verify on first install" are unconfirmed until `pip install`.
- The yfinance adapter has no offline test (needs the network).
