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

What the tests cover: NPS maths against hand counts, alert boundaries, the fact check catching a wrong sign, the retry and banner, save only after approve, stale approval payload, invalid input returning error dicts, bad LLM output saving nothing, and per-user run listing.

## Live run (needs real values in .env)

```bash
uvicorn app.main:create_app --factory --reload
curl -s -X POST localhost:8000/nps/chat -H "X-User-Id: demo-cx-lead" \
     -H "Content-Type: application/json" -d '{"message": "Why did NPS drop?", "thread_id": "t1"}'
```

Then answer the input card and the approval card with `POST /nps/resume`. The approval value must echo `payload_hash` from the card.

## Not tested here

Gradio, Streamlit and React screens are not part of this code. The checkpointer is in-memory (`MemorySaver`): a restart loses open approvals. A Postgres checkpointer is the production swap (see the design doc).
