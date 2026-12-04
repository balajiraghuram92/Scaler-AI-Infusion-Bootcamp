# P03 NPS Analyst — Micro-Stage Tracker (25 Stages)

Reference roadmap: [p03 STAGES.md](../../AWS-Capstone-Projects/p03-nps-analyst/docs/STAGES.md) · Design: [p03 DESIGN.md](../../AWS-Capstone-Projects/p03-nps-analyst/docs/DESIGN.md)

Status: `☐` not started · `◐` in progress · `☑` verified

| Stage | Phase | Micro-Stage Title | Target Files | Status | Evidence (what was run) |
|---|---|---|---|---|---|
| 0.1 | P0 Scaffold | Package, config and health route | `app/__init__.py`, `app/config.py`, `app/main.py` | ☑ | `TestClient(create_app()).get('/health')` → `{'status': 'ok'}`; `survey_path()` & `database_url()` raise `ValueError` without failing on import |
| 0.2 | P0 Scaffold | One-node graph (`NPSState` + `build_graph`) | `app/state.py`, `app/graph.py`, `app/main.py`, `tests/test_p0.py` | ☑ | `build_graph().invoke(...)` → `'NPS analyst ready'`; `pytest -v tests/test_p0.py`: 2 passed |
| 1.1 | P1 Data by hand | Guard decorator (`never_raise`) and cached survey loader | `app/tools/__init__.py`, `app/tools/guard.py`, `app/tools/survey.py` | ☑ | `load_survey` → 40 rows (`17/9/14`); `never_raise` preserves `__name__` and returns `{'error': ...}` |
| 1.2 | P1 Data by hand | `nps_stats`, `get_nps_overview`, P1 hand-count tests | `app/tools/survey.py`, `tests/conftest.py`, `tests/test_nps_maths.py` | ☐ | |
| 2.1 | P2 Hands | Segment NPS (`get_nps_by_segment`) & keyword themes | `app/tools/survey.py`, `app/tools/themes.py` | ☐ | |
| 2.2 | P2 Hands | Money in `Decimal` & risk/mismatch/callback tools | `app/tools/risk.py` | ☐ | |
| 2.3 | P2 Hands | What-if ranking, error contract & full P2 tests | `app/tools/whatif.py`, `tests/test_hands.py` | ☐ | |
| 3.1 | P3 One analyst | Pydantic schemas (`ScoreReport`, `ScoreNarrative`) & LLM helpers | `app/schemas.py`, `app/core/__init__.py`, `app/core/llminfo.py` | ☐ | |
| 3.2 | P3 One analyst | Prompts & `score_analyst` node on routed fake LLM | `app/prompts.py`, `app/nodes/__init__.py`, `app/nodes/analysts.py` | ☐ | |
| 4.1 | P4 The team | `ask_settings` interrupt card & parallel analysts | `app/nodes/analysts.py`, `app/prompts.py` | ☐ | |
| 4.2 | P4 The team | `action_planner`, `alert.py` (`churn_verdict`), `report_writer` | `app/alert.py`, `app/nodes/team.py`, `tests/test_alert.py` | ☐ | |
| 4.3 | P4 The team | Wire fan-out/fan-in graph & check pause | `app/graph.py`, `tests/test_analysts.py` | ☐ | |
| 5.1 | P5 Trust | Expected figures & deterministic `fact_check` | `app/fact_check.py`, `tests/test_fact_check.py` | ☐ | |
| 5.2 | P5 Trust | `check_facts` retry node, banner & assumptions line | `app/nodes/team.py`, `app/graph.py`, `tests/test_graph_flow.py` | ☐ | |
| 5.3 | P5 Trust | Label-aware fact check refinement | `app/fact_check.py`, `tests/test_fact_check.py` | ☐ | |
| 6.1 | P6 Human gate | SQLAlchemy 2.0 store models (`NpsRun`, `NpsCallback`) | `app/store.py` | ☐ | |
| 6.2 | P6 Human gate | `callback_approval`, `payload_hash` HMAC check & `save_run` | `app/nodes/team.py`, `app/graph.py`, `tests/test_graph_flow.py` | ☐ | |
| 7.1 | P7 Failure suite | FastAPI routes, `X-User-Id` dependency & thread namespacing | `app/api.py` | ☐ | |
| 7.2 | P7 Failure suite | Full `create_app()` factory wiring & offline API/failure suite | `app/main.py`, `tests/test_api.py`, `tests/test_provider_failure.py` | ☐ | |
| 8.1 | P8 Scripts & CLI | Milestone scripts M0 (`nps_by_hand.py`) & M1 (`try_tools.py`) | `nps_by_hand.py`, `try_tools.py`, `tests/test_scripts.py` | ☐ | |
| 8.2 | P8 Scripts & CLI | LangChain trace callback & CLI runner (M3) | `app/trace.py`, `app/cli.py`, `tests/test_cli.py` | ☐ | |
| 9.1 | P9 Ship & retro | Project README & clean-room offline run | `README.md` | ☐ | |
| 9.2 | P9 Ship & retro | Live run on course CSV & 3-run eval table (learner-run) | `README.md` | ☐ | |
| 10.1 | P10 Durability | Env-selectable Checkpointer (memory / sqlite / postgres) | `app/core/checkpoint.py`, `app/main.py`, `tests/test_checkpoint.py` | ☐ | |
| 10.2 | P10 Durability | Per-user `BaseStore` memory & follow-up Q&A | `app/memory.py`, `app/followup.py`, `tests/test_followup.py` | ☐ | |
