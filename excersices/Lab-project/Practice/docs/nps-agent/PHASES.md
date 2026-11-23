# NPS Agent: phases

Each phase ends with something that **works and is committed**. Build bottom-up: data → tools → one agent → team → trust → human gate → polish. How-to details for each phase are in [IMPLEMENTATION.md](IMPLEMENTATION.md); tick progress in [TRACKER.md](TRACKER.md).

**Prerequisite:** platform S1–S5 done ([../PLATFORM.md](../PLATFORM.md)).

| Phase | Build | Done when | Concepts you practise | Time | Weekend MVP |
|---|---|---|---|---|---|
| **N0 · Scaffold** | `bots/nps_agent/` package, 3-line `router.py`, a 1-node graph that replies "NPS agent ready", registered in `bots/__init__.py` and `bots.ts` | The UI picker shows NPS Agent and a message gets the reply at `/api/nps-agent/chat` | Package layout, router factory reuse | 30 min | ✅ |
| **N1 · Data by hand** | Download `nps_survey.csv`; `scripts/nps_by_hand.py` in plain pandas | Prints overall **+18.5** (268/175/157) and the 3 monthly NPS values (Jul ≈ +32, Sep ≈ −6.5) | pandas `read_csv`, boolean masks, `groupby`, `value_counts` | 30 min | ✅ |
| **N2 · Hands (tools)** | `config.py`; `tools/survey_tools.py`, `theme_tools.py`, `whatif_tools.py`; `scripts/try_tools.py`; pytest | `try_tools.py` prints every tool's JSON, the numbers agree with N1, and `pytest` passes with no LLM | Pure functions, `functools.lru_cache`, margin of error, expected loss, "never crash" returns | 2 h | ✅ |
| **N3 · One brain** | `schemas.py` (`ScoreReport`); `score_analyst` node = tool-calling agent with `response_format` | The ScoreReport copies every number exactly, with signs; the LangSmith trace shows the tool calls | `@tool`, `bind_tools` / `create_agent`, structured output | 1 h | ✅ |
| **N4 · The team** | `voice_of_customer`, `churn_risk`, `action_planner`, `alert_level` (python), `report_writer`; `settings` input interrupt; parallel fan-out + join | UI steps: settings card → 3 analyst nodes → planner → alert → writer → brief in chat | `StateGraph` fan-out/fan-in, `add_edge([...], node)`, `interrupt()` input card | 2.5 h | ✅ |
| **N5 · Trust** | `fact_check.py` + node + retry edge to the writer (max 2) + ⚠️ banner on final failure | 3 runs: wording differs, fact check passes every time; a test where a deliberately wrong number gets caught | Regex number extraction, conditional edges, guardrail loops with limits | 1 h | ✅ |
| **N6 · Human gate** | `callback_approval` (approval interrupt) + `save_run` → `nps_runs`, `nps_callbacks` | Approve → rows in `nps_callbacks` equal the card's payload; Reject → nothing saved, polite reply | Approval binding to the payload, SQLAlchemy models, idempotency | 1 h | ✅ |
| **N7 · Follow-ups + evals** | `route_start` + `qa` node; `evals/run_evals.py` (3 runs → rubric table) | "Which channel was worst in Sept?" answered from state in under 10 s; eval table pasted into the README | Conditional entry, reading checkpoint state, eval harness | 2 h | after |
| **N8 · Stretch (pick 2)** | LLM theme tagger with `Literal[...]` + CSV cache; label-aware fact check; month-on-month brief; your own CSV via `NPS_SURVEY_PATH` | Comparison table of keyword vs LLM themes | Classification with fixed labels, caching, A/B evaluation | 2 h each | after |
| **N9 · Ship** | README (problem, design diagram, 3 decisions, eval numbers, cost/latency), demo script | Someone can run it from the README in 10 minutes | Writing for reviewers | 1 h | Sun |

## Work-assignment checkpoints
- **Before N2:** write down the 3 hidden stories you *expect* (a hypothesis). After N4, compare them with what the agents found.
- **After N4:** record latency and cost from LangSmith in TRACKER.md (the baseline).
- **After N5:** note the fact-check failures you saw and how you fixed the prompt (interview material).
