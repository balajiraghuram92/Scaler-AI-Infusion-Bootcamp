# P03 NPS Analyst — 10-Part Tracker

Reference roadmap: [p03 STAGES.md](../../AWS-Capstone-Projects/p03-nps-analyst/docs/STAGES.md) · Design: [p03 DESIGN.md](../../AWS-Capstone-Projects/p03-nps-analyst/docs/DESIGN.md)

Status: `☐` not started · `◐` in progress · `☑` verified

| Part | Phases / Ref Stages | Part Title | Target Files | Status | Evidence (what was run) |
|---|---|---|---|---|---|
| 1 | P0 (`0.1–0.2`) | Scaffold, fail-fast config, `/health` & 1-node `NPSState` graph | `app/__init__.py`, `app/config.py`, `app/main.py`, `app/state.py`, `app/graph.py`, `tests/test_p0.py` | ☑ | Committed (`1f16700`, `78da337`); `/health` `{'status': 'ok'}`; `pytest`: 2 passed |
| 2 | P1 (`1.1–1.2`) | Guard decorator (`never_raise`), cached CSV loader, NPS & MOE maths | `app/tools/__init__.py`, `app/tools/guard.py`, `app/tools/survey.py`, `tests/conftest.py`, `tests/test_nps_maths.py` | ☑ | `ede8b24` + Stage 1.2 verified (`nps=7.5`, `moe_95=27.5`, monthly); `pytest`: 6 passed |
| 3 | P2 (`2.1–2.3`) | Analytical tools: segments, themes, `Decimal` risk/callbacks, what-if & `require_ok` | `app/tools/survey.py`, `app/tools/themes.py`, `app/tools/risk.py`, `app/tools/whatif.py`, `app/tools/guard.py`, `tests/test_hands.py` | ☑ | `pytest -v tests/`: 16 passed (Mobile App `-57.1`, risk `29.25`/`42.08` lakh, `login_otp` `+15.0`, callbacks `84.9` lakh, `require_ok` + error dicts) |
| 4 | P3 (`3.1–3.2`) | Schemas (`ScoreReport`, `ScoreNarrative`), LLM helpers, prompts & `score_analyst` | `app/schemas.py`, `app/core/__init__.py`, `app/core/llminfo.py`, `app/prompts.py`, `app/nodes/analysts.py` | ☑ | `4569261` + Part 4B (`prompts.py`, `score_analyst`, `RoutedFakeChat`); `pytest -v tests/`: 26 passed |
| 5 | P4 (`4.1–4.3`) | Parallel 3-analyst fan-out/fan-in, `ask_settings` interrupt, `alert.py`, planner & writer | `app/nodes/analysts.py`, `app/alert.py`, `app/nodes/team.py`, `app/graph.py`, `tests/test_alert.py`, `tests/test_analysts.py` | ☑ | `b690ad2` + Chunk B Non-AI; `pytest -v tests/`: 71 passed |
| 6 | P5 (`5.1–5.3`) | Trust: label-aware deterministic `fact_check`, retry loop, caveat banner & assumptions | `app/fact_check.py`, `app/nodes/team.py`, `app/graph.py`, `tests/test_fact_check.py` | ☑ | `b690ad2` + Chunk B Non-AI; `pytest -v tests/`: 71 passed |
| 7 | P6 (`6.1–6.2`) | Human gate & persistence: SQLAlchemy 2.0 `NpsRun`/`NpsCallback`, HMAC `payload_hash` | `app/store.py`, `app/nodes/team.py`, `app/graph.py`, `tests/test_graph_flow.py` | ☑ | `b690ad2` + Chunk B Non-AI; `pytest -v tests/`: 71 passed |
| 8 | P7 (`7.1–7.2`) | FastAPI routes, `X-User-Id` isolation, full `create_app()` & API/failure suite | `app/api.py`, `app/main.py`, `tests/test_api.py`, `tests/test_provider_failure.py` | ☑ | `b690ad2` + Chunk B Non-AI; `pytest -v tests/`: 71 passed |
| 9 | P8 + P9 (`8.1–9.2`) | Milestone scripts M0/M1, `--trace` callback, CLI runner & `README.md` / live eval guide | `nps_by_hand.py`, `try_tools.py`, `app/trace.py`, `app/cli.py`, `README.md`, `tests/test_scripts.py`, `tests/test_cli.py` | ☑ | `b690ad2` + Chunk B Non-AI; `pytest -v tests/`: 71 passed |
| 10 | P10 (`10.1–10.2`) | Durability & memory: env Checkpointer (`memory/sqlite/postgres`) & `BaseStore` Q&A | `app/core/checkpoint.py`, `app/memory.py`, `app/followup.py`, `tests/test_checkpoint.py`, `tests/test_followup.py` | ◐ | Part 10 `[AI]` in progress |
