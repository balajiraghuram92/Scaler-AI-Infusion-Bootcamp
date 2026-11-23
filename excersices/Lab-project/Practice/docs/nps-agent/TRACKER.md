# NPS Agent: tracker

Status: ☐ not started · ◐ in progress · ☑ done (reviewed). Fill in **Evidence** with what was actually *run* (a command or a screenshot), not just written.
Target: N0–N6 by **Thu 26 Nov 2026** (see [../README.md](../README.md)).

## Phases

| Phase | Task | Status | Date | Evidence |
|---|---|---|---|---|
| N0 | `bots/nps_agent/` package + 3-line router + hello graph | ☐ | | |
| N0 | Registered in `bots/__init__.py` (`nps-agent`) and `bots.ts` | ☐ | | |
| N1 | `nps_survey.csv` downloaded to `bots/nps_agent/data/` | ☐ | | |
| N1 | `nps_by_hand.py` prints +18.5 and the 3 monthly values | ☐ | | |
| N2 | `config.py` (thresholds, scenarios, themes) | ☐ | | |
| N2 | `survey_tools.py` (7 functions) | ☐ | | |
| N2 | `theme_tools.py`, `whatif_tools.py` | ☐ | | |
| N2 | `try_tools.py` output agrees with N1 | ☐ | | |
| N2 | `tests/test_nps_tools.py` passes (no LLM, no DB) | ☐ | | |
| N3 | `schemas.py`: `ScoreReport` | ☐ | | |
| N3 | `score_analyst` agent with tools + structured output | ☐ | | |
| N4 | `settings` input interrupt (scenario, focus) | ☐ | | |
| N4 | `voice_of_customer`, `churn_risk`, `action_planner` | ☐ | | |
| N4 | `alert_level` python rule | ☐ | | |
| N4 | `report_writer` with fixed sections | ☐ | | |
| N4 | Fan-out / fan-in wiring; LangSmith shows the 3 analysts overlapping | ☐ | | |
| N5 | `fact_check.py` + node + retry edge (max 2) + ⚠️ banner | ☐ | | |
| N5 | 3 runs: fact check passes 3/3 | ☐ | | |
| N6 | `store.py`: `NpsRun`, `NpsCallback`; tables created | ☐ | | |
| N6 | `callback_approval` approval card, deterministic id | ☐ | | |
| N6 | Approve → rows saved equal the payload; Reject → none | ☐ | | |
| N7 | `route_start` + `qa` follow-ups | ☐ | | |
| N7 | `evals/run_evals.py` table | ☐ | | |
| N8 | Stretch 1: | ☐ | | |
| N8 | Stretch 2: | ☐ | | |
| N9 | README with diagram, decisions, numbers | ☐ | | |

## Numbers for the README (fill in from real runs)

| Metric | Value | How measured |
|---|---|---|
| Overall NPS (±MOE) | | `try_tools.py` |
| Jul → Sep NPS | | `try_tools.py` |
| Revenue at risk (house / pessimistic) | ₹ lakh / ₹ lakh | `get_revenue_at_risk` |
| Fact-check pass rate | /3 | `run_evals.py` |
| Hidden stories found | /3 per run | rubric |
| Latency per full run | s | `nps_runs.latency_ms` |
| Cost per run | ₹ | LangSmith |

## Hidden stories: my hypothesis vs what the agents found

| Story | My hypothesis (before N2) | What the agents found (after N4) |
|---|---|---|
| What caused the drop | | |
| Where the money at risk sits | | |
| Data-quality problem | | |

## Decisions I can defend in an interview
1. Fixed LangGraph edges instead of an LLM orchestrator. Why:
2. Assumptions applied in code, never as LLM arguments. Why:
3. Fact check as a graph node with a retry limit. Why:

## Issues log

| Date | Problem | Cause | Fix |
|---|---|---|---|
| | | | |
