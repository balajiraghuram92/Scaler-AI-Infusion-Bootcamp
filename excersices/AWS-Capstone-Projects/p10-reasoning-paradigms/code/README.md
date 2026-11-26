# P10 Reasoning paradigms (code)

Seven ways an agent can think before it acts, all run on one fictional earnings week of five companies. Each method is one module with `run(task, model) -> Result`. A harness runs all seven on the same task, scores each against an answer key, and prints a table.

**Status: written, not run.** Nothing in this folder has been executed yet. Treat every claim as untested until you run the offline suite.

All companies, EPS figures, guidance and calls are **fictional**. This is not investment advice and the code does not trade.

## Layout

```
code/
  app/
    config.py            paths, Prices model, cost maths (placeholder prices)
    harness.py           run all seven, score, print table
    core/
      schemas.py         Pydantic contracts (Task has no answer key)
      fixture.py         load and check the fixture; to_task; answer_key
      llminfo.py         get_llm(max_tokens): Azure AI Foundry Claude via ChatAnthropic
      meter.py           counts LLM calls, estimates tokens, times the run
      parsing.py         pull JSON out of model text, validate it
      prompts.py         shared answer format and task rendering
      scoring.py         pairwise ranking score, call accuracy, ties
    tools/desk_tools.py  lookup_company and surprise_pct (used by ReAct only)
    paradigms/           direct, chain_of_thought, self_refine, react,
                         reflexion, tree_of_thoughts, plan_execute
  config/prices.json     PLACEHOLDER prices per 1K tokens
  tests/                 offline pytest; fakes.py holds the scripted models
    fixtures/earnings_week.json   fictional facts and answer key
  requirements.txt
  .env.example           variable names only
  pytest.ini
```

## Setup

Python 3.11 or newer.

```
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Pin exact versions after the first successful install.

## Offline tests (no network, no `.env`)

```
python -m pytest
```

What the suite covers: each paradigm reaches the key with the exact number of LLM calls (scripted with `GenericFakeChatModel`); the failure modes in `docs/DESIGN.md` section 9; scoring with ties; tool arithmetic; parsing; price config; fail-fast config; harness isolation; a perfect fake scores 1.0 on all seven.

## Live run (needs a real model)

1. Copy `.env.example` to `.env` and paste your own values for `AZURE_API_KEY`, `AZURE_HAIKU_ENDPOINT` and `AZURE_HAIKU_MODEL_NAME`. Never commit `.env`.
2. Run:

```
python -m app.harness
```

The table prints: total, rank (ranking score), call (call accuracy), llm (LLM calls), in_est and out_est (token estimates: characters divided by 4), ms (latency) and cost (placeholder currency). A paradigm that failed is listed under the table with its first error.

## Prices

`config/prices.json` holds placeholder values, labelled PLACEHOLDER. Replace them with your provider's current rate before you quote any cost.

## Known limits

- One fictional week of five companies is a smoke test, not a benchmark. Variance needs several live runs.
- Token counts are estimates (characters divided by 4), not provider usage. See `docs/adr/ADR-003`.
- An error row reports `llm_calls = 0`, because the meter lives inside each paradigm.
- Not tested: there is no UI in this project.

## Docs

- `../docs/DESIGN.md`: the system design, with 13 sections.
- `../docs/PHASES.md`: the build plan, with a testable "done when" for each phase.
- `../docs/adr/`: the trade-offs (text protocol for ReAct, scoring and ties, estimated tokens and placeholder prices).

## Review pass (26 Nov 2026)

Static read only. Nothing in this folder was run, installed or tested.

Changes:
- `app/core/parsing.py`: `find_json_object` also skips a reply nested past the recursion limit, so it cannot crash a paradigm.
- `app/paradigms/react.py`: a `final` that fails validation is now a failed step (`N: invalid final`) and the loop continues, the same as an unreadable reply.
- `app/harness.py`: model construction sits outside the per-paradigm catch, so missing config stops the run before any LLM call.
- `app/harness.py`: token columns renamed `in_est` and `out_est`; a footer labels them as estimates; a failed paradigm's first error is listed under the table.
- `app/paradigms/reflexion.py`: docstring corrected. The check counts call keys but never judges a call word or reads the key.
- Tests added: ReAct unreadable reply, ReAct invalid final, deep nesting, missing config stops the run, and the harness labels and error line.
- Docs: DESIGN D5 and D12, sections 2 (N5), 9, 11 and 12 (new question 6); ADR-003 column names; this README table description.

Open issues:
- Token counts are estimates until phase 8 (ADR-003).
- Prices are placeholders, so no cost target is set (DESIGN section 12, question 6).
- An error row reports `llm_calls = 0` (DESIGN section 9, known gap).
- A zero consensus in the fixture is not refused at load. It raises inside reflexion's check, and the harness shows an error row.
- Native tool calling for ReAct is not tested (ADR-001).

### Verify on first install

- `app/core/llminfo.py`: check that `ChatAnthropic` accepts `model`, `api_key`, `base_url` and `max_tokens` as keyword arguments in your installed `langchain-anthropic` version.
- `tests/fakes.py`: check that `GenericFakeChatModel` imports from `langchain_core.language_models.fake_chat_models` on your `langchain-core` version.
