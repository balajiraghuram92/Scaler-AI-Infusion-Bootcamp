# P03 NPS Analyst — 10-Part Tracker

Reference roadmap: [p03 STAGES.md](../../../../AWS-Capstone-Projects/p03-nps-analyst/docs/STAGES.md) · Design: [p03 DESIGN.md](../../../../AWS-Capstone-Projects/p03-nps-analyst/docs/DESIGN.md)

Status: `☐` not started · `◐` in progress · `☑` verified

| Part | Phases / Ref Stages | Part Title | Target Files (`bots/nps_analyst/`) | Status | Evidence (what was run) |
|---|---|---|---|---|---|
| 1 | P0 (`0.1–0.2`) | Scaffold, fail-fast config, `/health` & 1-node `NPSState` graph | `__init__.py`, `config.py`, `main.py`, `state.py`, `graph.py`, `tests/nps_analyst/test_p0.py` | ☑ | Committed (`1f16700`, `78da337`); `/health` `{'status': 'ok'}`; `pytest`: 2 passed |
| 2 | P1 (`1.1–1.2`) | Guard decorator (`never_raise`), cached CSV loader, NPS & MOE maths | `tools/__init__.py`, `tools/guard.py`, `tools/survey.py`, `tests/nps_analyst/conftest.py`, `test_nps_maths.py` | ☑ | `ede8b24` + Stage 1.2 verified (`nps=7.5`, `moe_95=27.5`, monthly); `pytest`: 6 passed |
| 3 | P2 (`2.1–2.3`) | Analytical tools: segments, themes, `Decimal` risk/callbacks, what-if & `require_ok` | `tools/survey.py`, `tools/themes.py`, `tools/risk.py`, `tools/whatif.py`, `tools/guard.py`, `test_hands.py` | ☑ | `pytest`: 16 passed (Mobile App `-57.1`, risk `29.25`/`42.08` lakh, `login_otp` `+15.0`, callbacks `84.9` lakh) |
| 4 | P3 (`3.1–3.2`) | Schemas (`ScoreReport`, `ScoreNarrative`), LLM helpers, prompts & `score_analyst` | `schemas.py`, `core/__init__.py`, `core/llminfo.py`, `prompts.py`, `nodes/analysts.py` | ☑ | `4569261` + `5f667bc`; `pytest`: 26 passed |
| 5 | P4 (`4.1–4.3`) | Parallel 3-analyst fan-out/fan-in, `ask_settings` interrupt, `alert.py`, planner & writer | `nodes/analysts.py`, `alert.py`, `nodes/team.py`, `graph.py`, `test_alert.py`, `test_analysts.py` | ☑ | `b690ad2` + `cf511c0`; `pytest`: 71 passed |
| 6 | P5 (`5.1–5.3`) | Trust: label-aware deterministic `fact_check`, retry loop, caveat banner & assumptions | `fact_check.py`, `nodes/team.py`, `graph.py`, `test_fact_check.py` | ☑ | `b690ad2` + `cf511c0`; `pytest`: 71 passed |
| 7 | P6 (`6.1–6.2`) | Human gate & persistence: PostgreSQL `RunStore`/`NpsRun`/`NpsCallback`, HMAC `payload_hash` | `store.py`, `nodes/team.py`, `graph.py`, `test_graph_flow.py` | ☑ | `12bf1c0` (`PostgresRunStore` + `InMemoryRunStore`); `pytest`: 84 passed |
| 8 | P7 (`7.1–7.2`) | FastAPI routes, shared Help Bots platform mount (`S2`/`S3`), `X-User-Id` isolation & failure suite | `api.py`, `main.py`, `router.py`, `test_api.py`, `test_provider_failure.py`, `test_platform_mount.py` | ☑ | `cf511c0` + `9e913f1` + unified mount tests passing |
| 9 | P8 + P9 (`8.1–9.2`) | Milestone scripts M0/M1, `--trace` callback, CLI runner & `README.md` | `nps_by_hand.py`, `try_tools.py`, `trace.py`, `cli.py`, `README.md`, `test_scripts.py`, `test_cli.py` | ☑ | `cf511c0`; `pytest`: 71 passed |
| 10 | P10 (`10.1–10.2`) | Durability & memory: PostgreSQL-only Checkpointer (`memory`/`postgres`) & `BaseStore` Q&A | `core/checkpoint.py`, `memory.py`, `followup.py`, `test_checkpoint.py`, `test_followup.py` | ☑ | **86 passed** (`84` unit + `2` SSE mount; zero SQLite; unified in `Practice/api/bots/nps_analyst/`) |
