# p03 NPS analyst (code)

A five-agent NPS analyst for a fictional bank: three analysts run in parallel, then a planner, an alert rule, a writer, a fact check and an approval gate. Numbers come from pandas; the LLM writes words only.

## Layout

```
app/
  config.py            thresholds, churn scenarios, themes, risk-verdict cut-offs, env readers
  schemas.py           Pydantic contracts (*Narrative = LLM output; *Report = typed node output)
  state.py             NPSState (TypedDict)
  tools/               pandas hands: survey, themes, risk, whatif, guard (never_raise, require_ok)
  alert.py             RED/AMBER/GREEN from numbers, and churn_verdict (HIGH/MEDIUM/LOW), pure Python
  fact_check.py        expected figures, label-aware check, retry route
  nodes/analysts.py    settings card + score, voice of customer, churn analysts
  nodes/team.py        planner, alert, writer, fact check, approval gate, save
  prompts.py           one system prompt per agent (ROLE:<node> markers)
  core/llminfo.py      get_llm (fail fast; 60 s timeout, 2 retries), enquire_llm / enquire_text (LangChain only)
  store.py             SQLAlchemy 2.0 models: nps_runs, nps_callbacks
  core/checkpoint.py   checkpointer by env: memory (default), sqlite, postgres (28 Nov)
  memory.py            BaseStore for finished briefs, keys (briefs, user_id) (28 Nov)
  followup.py          follow-up Q&A over the stored brief (28 Nov)
  graph.py             fixed-edge StateGraph wiring
  trace.py             LangChain callback: CALL and OUTPUT lines per model call
  cli.py               terminal run: answers both cards on stdin; --trace, --verbose, --log-dir, --survey
  api.py, main.py      FastAPI router and create_app factory
nps_by_hand.py         M0: NPS in plain pandas, no app code
try_tools.py           M1: every tool's result, printed
tests/                 offline pytest; fixtures/nps_survey_fictional.csv is FICTIONAL (40 rows)
```

## Setup

```bash
cd code
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env    # then fill in the values (never commit .env)
```

Export the variables before running (`set -a; source .env; set +a` on bash/zsh).

## Offline tests (no network, no LLM, no real database)

```bash
python -m pytest
```

The tests use `tests/fixtures/nps_survey_fictional.csv`, a fictional 40-row file. `tests/fakes.py` provides `RoutedFakeChat`, which picks a reply by a marker in the prompt (parallel analysts make a plain FIFO fake unreliable). SQLite in `tmp_path` stands in for `DATABASE_URL`.

Test files follow the phases, so a phase's file collects with the phases before it:

| File | Phase | What it covers |
|---|---|---|
| `test_nps_maths.py` | P1 | overall counts, NPS +7.5, MOE, monthly values, error dicts for a bad file |
| `test_hands.py` | P2 | segments, revenue at risk (Decimal), login fix, themes, callbacks, mismatches, invalid input |
| `test_analysts.py` | P3, P4 | the score analyst copies the tool numbers; a bad reply raises; churn report carries segment NPS and `risk_verdict` |
| `test_alert.py` | P4 | alert boundaries, churn verdict boundaries |
| `test_fact_check.py` | P5 | sign, Unicode minus, label-aware matching, retry route |
| `test_graph_flow.py` | P4 to P6 | pause on cards, save only after approve, retry, banner, stale and reject |
| `test_api.py` | P7 | 401 without the header, round trip, per-user runs, 502 on bad output |
| `test_llminfo.py` | P3 | missing config fails fast; default 60 s timeout and 2 retries; `LLM_TIMEOUT_SECONDS` override and bad values |
| `test_provider_failure.py` | P4 to P6 | a provider timeout in an analyst raises and saves nothing (`FailingChat`) |
| `test_scripts.py` | P8 | M0 and M1 scripts on the fixture |
| `test_cli.py` | P8 | approve and reject through the CLI, trace order, log file |

## Terminal run (needs real values in .env, or a model you pass in tests)

```bash
python -m app.cli --trace --log-dir logs --survey path/to/nps_survey.csv
```

The CLI asks the settings card (scenario, focus) and the approval card (`y` to send, default `n`) on the terminal. `--trace` prints `CALL <node>` and `OUTPUT <node>` for each model call. `--log-dir` writes the trace to a new file in that folder.

## Live run (needs real values in .env)

```bash
uvicorn app.main:create_app --factory --reload
curl -s -X POST localhost:8000/nps/chat -H "X-User-Id: demo-cx-lead" \
     -H "Content-Type: application/json" -d '{"message": "Why did NPS drop?", "thread_id": "t1"}'
```

Then answer the input card and the approval card with `POST /nps/resume`. The approval value must echo `payload_hash` from the card.

## Not built and not tested here

- **Not built:** a Postgres checkpointer. The checkpointer is in-memory (`MemorySaver`), so a restart loses open approvals. This is the production swap (DESIGN section 4, C4). `docs/PHASES.md` Phase 10 holds the plan; the reference code is not written because the check needs a live Postgres.
- **Not built:** follow-up Q&A on a finished brief (learner's N7). See DESIGN section 4, C3.
- **Not built:** per-user memory (`BaseStore`); learner decision, DESIGN open question 11.
- **Not built:** `--stream` (token streaming, DESIGN C7), the M5 slide, and the stretch picks beyond the two chosen (DESIGN section 0, S35, S41, S43 to S46).
- **Not run:** the live run on the course CSV, the live eval table, the trace file from a live run and the latency and cost numbers. Those need real values in `.env`.
- Gradio, Streamlit and React screens are not part of this code and are not tested.

## Verify on first install

These are the lines I could not confirm by reading alone. If one fails on import or construction, check the installed version first.

- `ChatAnthropic(model=..., api_key=..., base_url=..., max_tokens=..., timeout=..., max_retries=...)` in `app/core/llminfo.py`: the constructor takes these as field aliases in langchain-anthropic 0.3.x. `tests/test_llminfo.py` reads `llm.default_request_timeout` and `llm.max_retries`; if the attribute name differs, fix the test with the README.
- `from langgraph.types import Command, interrupt` in `app/nodes/`, `app/api.py` and `app/cli.py`: needs langgraph 0.2.57 or later (`requirements.txt` pins 0.2.60+).
- `from sqlalchemy import Engine` in `app/store.py`: SQLAlchemy 2.0 exports it at the top level.
- `app/trace.py` reads the node name from the callback metadata key `langgraph_node`. If `python -m app.cli --trace` prints `?` instead of a node name, the installed LangGraph uses another key: print the metadata of one `on_chat_model_start` call and update `TraceHandler._node`.
- LangGraph rejects a node whose name equals a state key. `ask_settings` and `check_facts` were renamed for this reason, so keep node names different from `NPSState` keys.

## Review pass (26 Nov 2026, static read only; nothing was run)

- `app/graph.py`: renamed nodes `settings` to `ask_settings` and `fact_check` to `check_facts`. Both names were state keys, and LangGraph rejects that at build time.
- `app/nodes/team.py`: every brief now starts with an assumptions line (scenario, rates, any settings warning), so the rates and the invalid-settings warning reach the chat (F2, D8).
- `app/tools/risk.py`, `app/tools/whatif.py`: rupee maths is `Decimal`, rounded half-up to lakh, with float only at the return. The login fix's lakh saved is now 8.33 for 8.325 (half-up); the test tolerance accepts either.
- `tests/test_graph_flow.py`: new test that the three analysts run by role and the planner waits for all three.
- `tests/test_api.py`: new test that bad model output gives a 502 and saves nothing.
- `docs/DESIGN.md`: C1 marked as a change from learner N3; diagram node names updated; retention and money claims corrected to match the code; open question 9 added (quotes in the saved brief).
- Fixture figures recomputed by hand from `tests/fixtures/nps_survey_fictional.csv`. All matched the docs; no number changed.

## Fix pass (27 Nov 2026, static read only; nothing was run)

One line per change:

- `app/fact_check.py`: label-aware check (`LABEL_ANCHORS`). A figure counts only on the line that holds its label. Fixes the audit's P3 bug (a right figure elsewhere passed a wrong labelled figure). Tests: `test_fact_check.py`.
- `app/alert.py`, `app/config.py`, `app/tools/risk.py`, `app/schemas.py`, `app/nodes/analysts.py`: churn risk verdict HIGH, MEDIUM or LOW from the share of revenue at risk (`RISK_SHARE_HIGH` 10%, `RISK_SHARE_MEDIUM` 5%). `get_revenue_at_risk` now returns `total_revenue_lakh`.
- `app/nodes/analysts.py`, `app/schemas.py`, `app/prompts.py`: the churn analyst reads segment NPS by product (`get_nps_by_segment("product")`) so the brief can compare complaints with money.
- `app/trace.py` (new): callback that writes CALL and OUTPUT lines with the node name.
- `app/cli.py` (new): terminal run with `--question`, `--survey`, `--trace`, `--verbose`, `--log-dir`, `--user`. Answers both cards on stdin. `--stream` is not built.
- `nps_by_hand.py`, `try_tools.py` (new): site M0 and M1 scripts.
- `tests/conftest.py`: the store import moved inside the `sessions` fixture, so Phase 0 to 5 tests collect alone.
- `tests/test_nps_maths.py` now holds only the P1 tests; P2 tests moved to `tests/test_hands.py`; `tests/test_alert_and_fact_check.py` split into `tests/test_alert.py` and `tests/test_fact_check.py`.
- `tests/test_analysts.py` (new): score analyst numbers equal the tool output; a bad reply raises; churn report carries segment NPS and the verdict.
- `tests/test_scripts.py`, `tests/test_cli.py` (new): M0 and M1 on the fixture; CLI approve, reject, trace order and log file.
- `docs/DESIGN.md`: section 0 scope table (54 rows); F8, F9, C2 changed, C7 added, failure and test rows, open question 10.
- `docs/PHASES.md`: P8 (scripts and terminal run) added, ship phase renumbered to P9, milestone map M0 to M5, import order, not-built list.
- `docs/adr/ADR-004` (LangGraph instead of the Agents SDK), `ADR-005` (Claude Haiku on Azure instead of gpt-4o).
- `docs/STAGES.md`: test references and line ranges updated for the changed files; Stage 3.2, 4.1, 4.2, 5.1, 5.2 fixed; Stage 5.3 (label-aware check) added; Phase 8 (scripts and CLI, Stages 8.1 and 8.2) added; old Phase 8 is Phase 9 (Stages 9.1 and 9.2).


## Closed in the 27 Nov open-items pass

- **Provider timeout and retries set.** `get_llm` passes a 60 s timeout (`LLM_TIMEOUT_SECONDS` overrides it) and 2 SDK retries; a bad timeout fails fast. Tests: `tests/test_llminfo.py`. `.env.example` names the variable.
- **Provider outage tested.** A timeout in an analyst raises to the caller and saves no run; no canned text. Tests: `tests/test_provider_failure.py` (uses `FailingChat` in `tests/fakes.py`).
- **Open questions added to DESIGN section 12:** 11 (per-user memory, a learner decision) and 12 (low-sample guard, a learner decision).
- **Phase 10 added (plan only):** Postgres checkpointer in `docs/PHASES.md` and `docs/STAGES.md` Stage 10.1. Reference code not written: it needs a live Postgres.
- **Stage line numbers updated** for `llminfo.py` (Stage 3.1) and the verify steps for Stage 6.2 added.

## Open items after the 27 Nov pass

- **Needs a live run (not run):** the course-CSV run, the three-run eval table, the trace file, latency and cost (PHASES P9, Phase 10).
- **Needs a learner decision (DESIGN section 12):** identity in place of `X-User-Id` (3); retention (4); idempotency of a double click (5); the timeout numbers and the 503 mapping (2); quotes in the saved brief (9); churn thresholds (10); follow-up Q&A (8); per-user memory (11); the low-sample guard (12).
- **Durability:** Postgres checkpointer, Phase 10, reference code not written (1).
- **Known limit:** the fact check's label anchors are a heuristic (STAGES 5.3). The "fix" anchor matches any line with that word.
- **Stretch picks:** two are chosen (the guardrail and the label-aware check), as the site asks. The older note that three picks are open is out of date.

Test run 27 Nov: 65 passed. Fixed `app/trace.py` (chat models fire `on_llm_end`, not `on_chat_model_end`, so no OUTPUT lines appeared) and corrected the `--log-dir` assertion in `tests/test_cli.py` (the cards are shown on purpose; it now checks no CALL/OUTPUT lines and the reply last).

## Closed in the 28 Nov build pass

Offline only. Tests: 78 passed (65 before, 13 new). Nothing was run against a live Postgres or Azure.

- **Checkpointer by env.** `app/core/checkpoint.py` (new): `CHECKPOINTER` = memory (default), sqlite (`CHECKPOINT_PATH`) or postgres (`CHECKPOINT_URL`). Missing values raise `ValueError` before any connection. `app/main.py` passes the saver to `build_graph`. Tests: `tests/test_checkpoint.py` (6), including a resumed thread on a new graph and saver.
- **Per-user store for follow-ups (N7).** `app/memory.py` (new): `BaseStore` with namespace `(briefs, user_id)`; `build_store` is in memory unless a Postgres URL is given. `app/nodes/team.py` `save_run` saves the brief after approval only. `app/followup.py` (new): `answer_followup`, which refuses another user's thread. Tests: `tests/test_followup.py` (7).
- **Churn thresholds.** PM decision recorded (28 Nov): reference default (house assumption); learner may change. Comment in `app/config.py`; DESIGN section 12 item 10.
- **Requirements.** `langgraph-checkpoint-sqlite`, `langgraph-checkpoint-postgres`, `psycopg[binary]`, `psycopg-pool` added to `requirements.txt`.
- **Docs.** ADR-006; DESIGN rows C3, C4, open questions 1, 8, 10, 11; PHASES P10 row and not-built list; STAGES Phase 10 rewritten with Stages 10.1 and 10.2.

## Open items after the 28 Nov build pass

- Live Postgres restart (approval card survives a process restart) and `PostgresStore` against a real server: not run.
- No HTTP route for follow-up questions yet; `answer_followup` is a function only.
- `CHECKPOINTER=sqlite` keeps approvals but the store stays in memory, so follow-ups do not survive a restart on that setting.
- Churn thresholds: learner may change the 10% and 5% cut-offs; not per product.

Test run 28 Nov: 78 passed.
