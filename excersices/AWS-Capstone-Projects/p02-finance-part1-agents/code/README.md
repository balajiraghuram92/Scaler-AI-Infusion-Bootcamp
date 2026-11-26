# p02 Finance Part 1: earnings-call summariser and three-agent trade call

> **This is not investment advice.** It is an educational demo. The company, its statements, its call transcript, its news and its prices are all **fictional** (Blue Harbor Logistics Ltd, ticker BHLX). Nothing here places a trade or contacts a broker.

## What it does

Given a company's two years of statements, an earnings-call transcript and a news list, it:

1. Computes four ratios in plain Python with `Decimal`: ROE, gross margin, debt to equity, current ratio.
2. Summarises the call with an LLM. Any quote not found word for word in the transcript is dropped and reported.
3. Writes a news digest in an evaluator-optimizer loop: writer, rubric evaluator, revise. At most 3 writer rounds.
4. Runs a three-agent trade call: a bull analyst, a bear analyst and a portfolio manager.
5. Sets Buy / Hold / Sell with Python threshold rules. The LLM writes only the rationale and the key risk.
6. Saves one episodic note per run for that `user_id`, and recalls the latest notes on the next run.

The memo is built in code, and the disclaimer is added by code.

## Layout

```
code/
  app/
    cli.py                 command line entry point
    graph.py               LangGraph StateGraph wiring
    state.py               working memory (the run's state)
    memo.py                printed memo, disclaimer added in code
    evals.py               offline eval table (ratio maths and stance rules)
    core/                  env access, LLM factory, user_id from config, one model-call path
    finance/               schemas, ratios, retriever tool, thresholds, quote check, prompts, fixture loaders
    market/                price port, stub source, yfinance adapter (optional, never used in tests)
    memory/store.py        episodic store interface and in-memory implementation
    agents/                summariser, news loop, trade call
  tests/
    fixtures/              fictional statements, transcript, news, price, expected values
    helpers.py             scripted fake chat model and canned replies (no network)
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
- Buy / Hold / Sell thresholds, including each boundary.
- Quote grounding: invented quotes are dropped.
- Summariser retry on bad JSON.
- The news loop stops at 3 writer rounds when the evaluator always fails, and stops early on a pass.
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

## Decisions

- `docs/DESIGN.md`: problem, requirements, decisions table (where this differs from the course design), architecture, failure modes.
- `docs/PHASES.md`: nine phases, each with a testable "done when".
- `docs/adr/ADR-001`: JSON text parsed into Pydantic, not `with_structured_output`.
- `docs/adr/ADR-002`: episodic memory behind a store interface, in-memory for now.
- `docs/adr/ADR-003`: the stance comes from Python thresholds; the LLM writes the rationale.

## Not tested here

- The live LLM output quality (rubric pass rate, rationale faithfulness): live evals, not run offline.
- The yfinance adapter. It is unofficial and needs the network. Only the stub is tested.
- Any UI. No Gradio, Streamlit or React screen is part of this project.
- A Postgres or pgvector store. Not built in Part 1.
- Restart behaviour. In-memory notes are lost when the process ends, which is expected for Part 1.
