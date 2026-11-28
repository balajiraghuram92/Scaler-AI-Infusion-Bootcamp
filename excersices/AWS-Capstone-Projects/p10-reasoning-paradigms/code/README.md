# P10 Reasoning paradigms (code)

Nine ways an agent can think before it acts, all run on one fictional earnings week of five companies, plus LATS on a separate tech-trim task. Each desk method is one module with `run(task, model) -> Result`. A harness runs the nine on the same task, scores each against an answer key, and prints a table. LATS has its own entry point, `lats_search`, because its answer is a trim plan, not a ranking (ADR-007).

**Status: written, not run.** Nothing in this folder has been executed yet. Treat every claim as untested until you run the offline suite.

All companies, EPS figures, guidance and calls are **fictional**. The site's worked numbers in `tests/fixtures/site_worked_examples.json` are **illustrative** sample figures. This is not investment advice and the code does not trade.

## Layout

```
code/
  app/
    config.py            paths, Prices model, cost maths (reference prices)
    harness.py           run the nine desk paradigms, score, print table
    core/
      schemas.py         Pydantic contracts (Task has no answer key)
      fixture.py         load and check the fixture; to_task; answer_key
      llminfo.py         get_llm(max_tokens, temperature, top_p, top_k): Azure AI Foundry Claude via ChatAnthropic
      meter.py           counts LLM calls, estimates tokens, times the run, joins content blocks
      parsing.py         pull JSON out of model text, validate it
      prompts.py         shared answer format and task rendering
      scoring.py         pairwise ranking score, call accuracy, ties
      voting.py          majority vote with a 0.8 review threshold (self-consistency)
      numbers_check.py   compare claimed numbers with sources, relative tolerance (CRITIC)
    tools/desk_tools.py  lookup_company and surprise_pct (used by ReAct only)
    paradigms/           direct, chain_of_thought, self_refine, self_consistency, react,
                         critic, reflexion, tree_of_thoughts, plan_execute
    lats/                trim_env.py (toy environment), tree.py (UCT, select, backprop, tree_lines),
                         prompts.py, parse.py, search.py (lats_search; LatsRun.tree carries tree_lines)
    hedge/               task.py (NVDA hedge task, contracts_needed), tot.py (13-call tree of thoughts)
    thesis/              facts.py (AAPL figures and their source), self_refine.py (thesis with a code figure check)
  config/prices.json     reference-assumption prices per 1K tokens (decided 28 Nov)
  tests/                 offline pytest; fakes.py holds the scripted models
    fixtures/earnings_week.json        fictional facts and answer key
    fixtures/site_worked_examples.json illustrative site numbers (CRITIC, LATS replay)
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

What the suite covers: each desk paradigm reaches the key with the exact number of LLM calls (scripted with `GenericFakeChatModel`); the failure modes in `docs/DESIGN.md` section 9; scoring with ties; the 5-0, 4-1 and 3-2 vote readings; CRITIC's number check on the site's Coca-Cola numbers at two tolerances; LATS tree maths, the site's replayed tree and its early stop; tool arithmetic; parsing; price config; fail-fast config; harness isolation; a perfect fake scores 1.0 on all nine; the hedge tree makes exactly 13 calls and keeps the two best hedges; the AAPL thesis's code check forces a revise that the critic accepted; top_p and top_k are range-checked and refused with temperature; LATS's tree lines.

## Live run (needs a real model)

1. Copy `.env.example` to `.env` and paste your own values for `AZURE_API_KEY`, `AZURE_HAIKU_ENDPOINT` and `AZURE_HAIKU_MODEL_NAME`. Never commit `.env`.
2. Run:

```
python -m app.harness
```

The table prints: total, rank (ranking score), call (call accuracy), llm (LLM calls), in_est and out_est (token estimates: characters divided by 4), ms (latency) and cost (reference currency). A paradigm that failed is listed under the table with its first error. Self-consistency runs at temperature 0.8 (`harness.SAMPLING_TEMPERATURE`); every other paradigm runs at 0.0.

LATS does not run from the harness. Its live call is a second step: build the model with `get_llm(max_tokens=800)` and call `lats_search(model)` from a Python shell in the code folder. Record the best leaf and the call count.

## Prices

`config/prices.json` holds reference defaults (decided 28 Nov; the learner may change them), labelled as reference assumptions. Check your provider's current rate before you quote any cost. **Decided 28 Nov:** reference default; the learner may change the rate card. The hedge and thesis tasks use the same reference config and have no cost figure of their own.

## Known limits

- One fictional week of five companies is a smoke test, not a benchmark. Variance needs several live runs.
- Token counts are estimates (characters divided by 4), not provider usage. See `docs/adr/ADR-003`.
- An error row reports `llm_calls = 0`, because the meter lives inside each paradigm.
- The LATS environment is a toy. A good LATS score says nothing about real execution.
- Not tested: there is no UI in this project.

## Site coverage and what is not built

The full scope table is `docs/DESIGN.md` section 0 (67 rows). Mapping from the site's appendix files to our modules:

| Site file | Here |
|---|---|
| `self_refine.py` | `app/paradigms/self_refine.py` (JSON verdict, two rounds) |
| `self_consistency.py` | `app/paradigms/self_consistency.py` and `app/core/voting.py` |
| `react_agent.py` | `app/paradigms/react.py` and `app/tools/desk_tools.py` (fixture tools, no live data) |
| `critic_sketch.py` | `app/core/numbers_check.py` and `app/paradigms/critic.py` |
| `reflexion_shape.py` | `app/paradigms/reflexion.py` |
| `tot_hedge.py` | `app/paradigms/tree_of_thoughts.py` (desk task, 5 calls) and `app/hedge/tot.py` (the hedge task, 13 calls) |
| `lats/lats_trim.py` | `app/lats/` |
| AAPL thesis in `self_refine.py` | `app/thesis/self_refine.py` (figures checked in code) |

**Reference code not written** (needs live infrastructure):

- Live market tools for ReAct: valuation ratios, sector medians of ten peers, balance-sheet net cash (site 6.4). The design is `docs/PHASES.md` Phase 11 and `docs/DESIGN.md` section 0 rows 20 to 22. No file exists.
- The Claude Agent SDK loop, skills and in-process MCP server. Out of scope (ADR-004).
- The interactive simulations and the quiz on the site, including the sampling lab. UI, out of scope.

## Docs

- `../docs/DESIGN.md`: the system design, with the scope table (section 0) and 13 sections.
- `../docs/PHASES.md`: the build plan, with a testable "done when" for each phase. Phases 8 to 10 are the new paradigms.
- `../docs/adr/`: the trade-offs. ADR-001 text protocol, ADR-002 scoring and ties, ADR-003 estimated tokens and reference prices, ADR-004 LangChain only, ADR-005 self-consistency votes, ADR-006 CRITIC checks numbers in code, ADR-007 LATS on its own task.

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

## Fix pass (27 Nov 2026)

Static read only. Nothing was run, installed or tested. One line per change:

- Scope: `docs/DESIGN.md` section 0 added, a 67-row table against the site page. Covered 21, changed 15, concept 11, out of scope 14, open 6.
- New paradigm `app/paradigms/self_consistency.py` with `app/core/voting.py`: five samples, a vote on the ranking and on each call, review below 0.8 (ADR-005).
- New paradigm `app/paradigms/critic.py` with `app/core/numbers_check.py`: draft with a `surprise_pct` claim per company, code check against the source, at most two corrections (ADR-006).
- New package `app/lats/`: trim environment, tree (UCT, select, backprop), prompts, parsers and `lats_search`, with the site's replay (ADR-007).
- `app/core/llminfo.py`: `get_llm(temperature=...)`. `None` leaves the setting out. Out-of-range values are refused.
- `app/harness.py`: self-consistency runs at 0.8, others at 0.0; the desk harness now has nine paradigms.
- `app/core/meter.py`: a reply that comes back as a list of content blocks is joined as text. It was being printed as a Python list (`str(content)`). Test: `tests/test_meter.py`.
- `app/paradigms/__init__.py`: registry has nine entries.
- Tests: `test_voting.py`, `test_self_consistency.py`, `test_numbers_check.py`, `test_critic.py`, `test_trim_env.py`, `test_lats_tree.py`, `test_lats_parse.py`, `test_lats_replay.py`, `test_meter.py`; `test_llminfo.py` gained two cases; `tests/fakes.py` gained `claimed_answer` and the new script entries.
- Docs: PHASES (phases 8 to 12; live run moved to 12), DESIGN (sections 1, 2, 3, 4 D13 to D18, 5, 6, 7, 8, 9, 10, 11, 12), ADR-003 phase number, ADR-004 to ADR-007 new.
- STAGES: see `docs/STAGES.md` (phase ends, hint blocks, new stages).

### Verify on first install

- `app/core/llminfo.py`: check that `ChatAnthropic` accepts `model`, `api_key`, `base_url`, `max_tokens` and `temperature` as keyword arguments in your installed `langchain-anthropic` version. Check that a model built with `temperature=None` is accepted by your deployment.
- `tests/fakes.py`: check that `GenericFakeChatModel` imports from `langchain_core.language_models.fake_chat_models` on your `langchain-core` version.
- `tests/test_meter.py`: check that `GenericFakeChatModel` returns a list-of-blocks `content` unchanged. If it does not, the test is wrong, not the fix.
- `tests/test_lats_replay.py`: check the floating-point rounding on `round(value, 2)`. The site rounds the same way.

## Closed in the 27 Nov open-items pass

Static changes only. Each item has a test that would fail without the change, and `docs/STAGES.md` covers it (Phases 13 and 14, and Stage 1.4).

- Hedge task and 13-call tree: `app/hedge/task.py` (`HedgeTask`, `NVDA_HEDGE`, `contracts_needed`) and `app/hedge/tot.py` (`run_hedge_tree`). Level 1 proposes 4 hedges, scores each in its own call and keeps 2; level 2 proposes 3 sizings per kept hedge and scores each. 1 + 4 + 2 x (1 + 3) = 13 calls. Tests: `tests/test_hedge.py` (4).
- AAPL thesis: `app/thesis/self_refine.py` (`run_thesis`) with the figures in `app/thesis/facts.py`. The critic can accept a wrong figure, and the code check then forces a revise. At most 5 calls. Tests: `tests/test_thesis.py` (3).
- Top-k and top-p: `get_llm(top_p=..., top_k=...)` in `app/core/llminfo.py`. Out of range is refused, and top_p with temperature is refused (the provider advises changing one). Tests: `tests/test_llminfo.py` (+3).
- `tree_lines`: `app/lats/search.py` puts `tree_lines(root)` into `LatsRun.tree`, so the search output is the site's `print_tree`. Test: `tests/test_lats_replay.py` (+2 assertions).
- Scope: `docs/DESIGN.md` section 0 rows 11, 13, 41, 42, 45 and 58, and section 12 questions 6 and 7. Counts: covered 23, changed 17, concept 11, out of scope 13, open 3 (the live rows 20 to 22).

### Verify on first install

- `app/core/llminfo.py`: check that `ChatAnthropic` accepts `model`, `api_key`, `base_url`, `max_tokens` and `temperature` as keyword arguments in your installed `langchain-anthropic` version. Check that a model built with `temperature=None` is accepted by your deployment.
- `app/core/llminfo.py`: check that `ChatAnthropic` accepts `top_p` and `top_k`, and that your deployment accepts `top_p` without `temperature`. The offline test reads `model.top_p` and `model.top_k` from the built object.
- `tests/fakes.py`: check that `GenericFakeChatModel` imports from `langchain_core.language_models.fake_chat_models` on your `langchain-core` version.
- `tests/test_meter.py`: check that `GenericFakeChatModel` returns a list-of-blocks `content` unchanged. If it does not, the test is wrong, not the fix.
- `tests/test_lats_replay.py`: check the floating-point rounding on `round(value, 2)`. The site rounds the same way.

### Open items

- Token counts are estimates until phase 12 (ADR-003).
- Prices are reference assumptions, decided 28 Nov (learner may change). No cost target is set (DESIGN section 12, question 6).
- An error row reports `llm_calls = 0` (DESIGN section 9, known gap).
- A zero consensus in the fixture is not refused at load. It raises inside reflexion's and CRITIC's check, and the harness shows an error row.
- Native tool calling for ReAct is not tested (ADR-001).
- Live market tools for ReAct (rows 20 to 22): reference code not written (Phase 11, design only). Decision for the learner: build them, or mark them out of scope for good.
- The hedge and thesis tasks are scripted, not live. Their replies are not measured against a real model.

Test run 27 Nov: 119 passed (fixed: tests/test_harness.py hardcoded 7 paradigms; the registry has 9, so the test now uses len(PARADIGMS)).

## Closed in the 28 Nov build pass

- Prices decided as reference defaults (DESIGN section 12, question 6): `config/prices.json` keeps the cheap Claude-class tier (USD 1.00 and 5.00 per million tokens). Rate card for mid, strong and embedding tiers and USD to INR 88 added to DESIGN section 12 as reference assumptions.
- The 'PLACEHOLDER' label is replaced by 'Decided 28 Nov ... reference assumptions'. Harness footer now says `REFERENCE PRICES`.
- Tests updated: `test_config.py` label test now checks the new label text (old test asserted the word PLACEHOLDER); `test_harness.py` checks the footer text. Added `test_shipped_prices_match_the_cheap_tier_rate_card`.
- Test run 28 Nov: 120 passed (`python -m pytest -q -p no:cacheprovider .` from `code/`).

**Still open:** no live run, so no measured token counts (ADR-003); no cost target (DESIGN section 12, question 6, after a live run).
