# p03 NPS analyst (code)

A five-agent NPS analyst for a fictional bank: three analysts run in parallel, then a planner, an alert rule, a writer, a fact check and an approval gate. Numbers come from pandas; the LLM writes words only.

## Layout

```
app/
  config.py            thresholds, churn scenarios, themes, env readers
  schemas.py           Pydantic contracts (*Narrative = LLM output; *Report = typed node output)
  state.py             NPSState (TypedDict)
  tools/               pandas hands: survey, themes, risk, whatif, guard (never_raise)
  alert.py             RED/AMBER/GREEN from numbers, pure Python
  fact_check.py        expected figures, regex check, retry route
  nodes/analysts.py    settings card + score, voice of customer, churn analysts
  nodes/team.py        planner, alert, writer, fact check, approval gate, save
  prompts.py           one system prompt per agent (ROLE:<node> markers)
  core/llminfo.py      get_llm (fail fast), enquire_llm / enquire_text (LangChain only)
  store.py             SQLAlchemy 2.0 models: nps_runs, nps_callbacks
  graph.py             fixed-edge StateGraph wiring
  api.py, main.py      FastAPI router and create_app factory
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

What the tests cover: NPS maths against hand counts, alert boundaries, the fact check catching a wrong sign, the retry and banner, the three analysts running by role before the planner, the assumptions line above every brief, save only after approve, stale approval payload, invalid input returning error dicts, bad LLM output saving nothing (graph level and a 502 at the API), and per-user run listing.

## Live run (needs real values in .env)

```bash
uvicorn app.main:create_app --factory --reload
curl -s -X POST localhost:8000/nps/chat -H "X-User-Id: demo-cx-lead" \
     -H "Content-Type: application/json" -d '{"message": "Why did NPS drop?", "thread_id": "t1"}'
```

Then answer the input card and the approval card with `POST /nps/resume`. The approval value must echo `payload_hash` from the card.

## Not built and not tested here

- **Not built:** a Postgres checkpointer. The checkpointer is in-memory (`MemorySaver`), so a restart loses open approvals. This is the production swap (DESIGN section 4, C4).
- **Not built:** follow-up Q&A on a finished brief (learner's N7). See DESIGN section 4, C3.
- **Not built:** per-user memory (`BaseStore`).
- **Not run:** the live run on the course CSV and the live eval table. Those need real values in `.env`.
- Gradio, Streamlit and React screens are not part of this code and are not tested.

## Verify on first install

These are the lines I could not confirm by reading alone. If one fails on import or construction, check the installed version first.

- `ChatAnthropic(model=..., api_key=..., base_url=..., max_tokens=...)` in `app/core/llminfo.py`: the constructor takes these as field aliases in langchain-anthropic 0.3.x.
- `from langgraph.types import Command, interrupt` in `app/nodes/` and `app/api.py`: needs langgraph 0.2.57 or later (`requirements.txt` pins 0.2.60+).
- `from sqlalchemy import Engine` in `app/store.py`: SQLAlchemy 2.0 exports it at the top level.
- LangGraph rejects a node whose name equals a state key. `ask_settings` and `check_facts` were renamed for this reason, so keep node names different from `NPSState` keys.

## Review pass (26 Nov 2026, static read only; nothing was run)

- `app/graph.py`: renamed nodes `settings` to `ask_settings` and `fact_check` to `check_facts`. Both names were state keys, and LangGraph rejects that at build time.
- `app/nodes/team.py`: every brief now starts with an assumptions line (scenario, rates, any settings warning), so the rates and the invalid-settings warning reach the chat (F2, D8).
- `app/tools/risk.py`, `app/tools/whatif.py`: rupee maths is `Decimal`, rounded half-up to lakh, with float only at the return. The login fix's lakh saved is now 8.33 for 8.325 (half-up); the test tolerance accepts either.
- `tests/test_graph_flow.py`: new test that the three analysts run by role and the planner waits for all three.
- `tests/test_api.py`: new test that bad model output gives a 502 and saves nothing.
- `docs/DESIGN.md`: C1 marked as a change from learner N3; diagram node names updated; retention and money claims corrected to match the code; open question 9 added (quotes in the saved brief).
- `docs/PHASES.md`: node names updated; "Not built" section lists the checkpointer, `BaseStore`, N7 and the live half of P8.
- Fixture figures recomputed by hand from `tests/fixtures/nps_survey_fictional.csv` (overall +7.5 on 17/9/14, monthly +40.0, +8.3, -30.8, MOE 27.5, Sept Mobile App -57.1, house 29.25 lakh, login fix +15.0, top 10 callbacks 84.9 lakh). All matched the docs; no number changed.

**Open issues**
- Quotes from comments can appear in the saved brief (DESIGN open question 9).
- Live run, eval table and latency and cost numbers are not done (PHASES P8).
- Postgres checkpointer, `BaseStore` memory and N7 follow-ups are not built (PHASES).
- `X-User-Id` is still trusted as given (DESIGN section 8).
- Provider timeouts and retries are still open (DESIGN open question 2).
