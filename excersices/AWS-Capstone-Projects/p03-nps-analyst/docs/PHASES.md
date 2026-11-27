# p03 NPS analyst: phases

Build bottom-up: data, then tools, then one agent, then the team, then trust, then the human gate, then the failure-mode suite, then the scripts and the terminal run, then ship. Each phase ends with something runnable and covered by offline tests. Rows marked **(extra)** are not in Trip Buddy. The design is in [DESIGN.md](DESIGN.md); the site-scope rows (S1 to S54) are in DESIGN section 0.

Test files follow the phases (fix pass, 27 Nov): a phase's test file imports only that phase's modules and earlier ones.

| Phase | Build | Done when (testable) | Concepts | Time |
|---|---|---|---|---|
| **P0 Scaffold** | `app/` package, `create_app` factory, `/health`, a one-node graph that replies "NPS analyst ready" | `pytest` collects; `GET /health` returns `{"status": "ok"}` (`test_api.py::test_health_is_open`) | Package layout, app factory, `StateGraph`, `START`, `END` | 30 min |
| **P1 Data by hand (extra)** | `app/tools/survey.py`: `_read` (cached), `nps_stats`, `get_nps_overview` on the fixture | Overall **+7.5** from 17 / 9 / 14 and monthly **+40.0, +8.3, -30.8**; MOE **27.5** (`test_nps_maths.py::test_overall_counts_and_nps_match_hand_count`, `test_monthly_nps_matches_hand_values`) | pandas `read_csv`, boolean masks, `groupby`, `std(ddof=1)`, rounding | 1 h |
| **P2 Hands: tools that never raise (extra)** | `get_nps_by_segment`, `themes.py`, `risk.py` (revenue at risk, mismatches, callback list), `whatif.py` (fix impact, ranking), `guard.py` | Hand values hold: Sept worst channel Mobile App at -57.1; house at risk **29.25** lakh; login fix **+15.0** points; top 10 callbacks total **84.9** lakh; bad inputs return error dicts (`test_hands.py`) | Pure functions, `functools.wraps`, error dicts as a tool contract, `lru_cache` | 2 h |
| **P3 One analyst: facts in code, words from the LLM (extra)** | `schemas.py` (`ScoreReport`, `ScoreNarrative`), `core/llminfo.py` (`get_llm`, `enquire_text`, `enquire_llm`, `parse_model`), `prompts.py`, `score_analyst` node | The node's `score_report` numbers equal the tool output; a non-JSON reply raises `ValueError` (`test_analysts.py::test_score_report_numbers_equal_the_tool_output`, `test_bad_reply_raises_no_json_object`) | Pydantic v2 `model_validate`, LangChain `invoke`, fail-fast `ValueError`, JSON extraction | 1 h |
| **P4 The team (extra for parallel, alert and churn verdict)** | `ask_settings` input interrupt with preflight, three analysts in parallel, fan-in `action_planner`, `alert_level` and `churn_verdict` (Python), `report_writer`; `churn_risk` adds segment NPS by product (27 Nov) | The graph pauses on the input card; the state shows three analyst keys, the alert `RED` with reasons, and a brief. Invalid settings fall back to house with a warning (`test_graph_flow.py::test_invalid_settings_fall_back_to_house_with_a_warning`). Churn: `nps_by_product` and `risk_verdict` `HIGH` (`test_analysts.py::test_churn_report_carries_segment_nps_by_product`); alert and verdict boundaries (`test_alert.py`) | `add_edge([...], node)` fan-in, `interrupt()` input card, `Command(resume=...)`, `get_state`, share-of-revenue thresholds | 2.5 h |
| **P5 Trust: fact check and retry (extra)** | `fact_check.py` (`expected_numbers`, `fact_check`, `route_after_fact_check`), label-aware matching (27 Nov), `check_facts` node, retry edge (max 2 writer attempts), banner, assumptions line above every brief | A brief with `+7.5` changed to `7.5` fails with `overall NPS: expected +7.5`; a retry fixes it; two failures ship with the banner. A right figure on another line does not pass a wrong labelled figure (`test_fact_check.py`, and the retry tests in `test_graph_flow.py`) | Regex extraction, sign as part of a fact, labelled-line matching, conditional edges, loop limits | 1.5 h |
| **P6 Human gate and save (extra for the run and callback tables)** | `callback_approval` (approval interrupt bound to `payload_hash`), `save_run`, `store.py` (`NpsRun`, `NpsCallback`, `persist_run`, `list_runs`) | Approve: 10 `nps_callbacks` rows equal the card ids and one `nps_runs` row exists. Reject or a changed hash: zero rows (`test_graph_flow.py::test_save_happens_only_after_approve_and_rows_equal_the_card`, `test_reject_saves_nothing_and_says_so`, `test_approval_with_a_different_payload_hash_is_not_saved`) | SQLAlchemy 2.0 `Mapped`, `session.begin()`, `hmac.compare_digest`, approval bound to payload | 1.5 h |
| **P7 Failure-mode suite and API gate (extra)** | `api.py` (`X-User-Id` dependency, thread key namespaced by user, 502 on bad model output), `main.py` | 401 without the header; a full chat, resume, approve round trip saves; `list_runs` for another user is empty (`test_api.py`). The whole suite passes offline: `python -m pytest` | FastAPI `Depends`, `Header`, `TestClient`, per-user filters | 1.5 h |
| **P8 Scripts and terminal run (extra, new 27 Nov)** | `nps_by_hand.py` (M0), `try_tools.py` (M1), `app/trace.py` (CALL and OUTPUT lines from a LangChain callback), `app/cli.py` (`--question`, `--survey`, `--trace`, `--verbose`, `--log-dir`, `--user`; answers both cards on stdin) | M0 prints `Overall NPS +7.5 on 40 answers` on the fixture (`test_scripts.py`); M1 has no `[ERROR]` line; the trace shows the three analyst CALLs before the planner CALL; reject saves nothing; a log file is written (`test_cli.py`) | LangChain callbacks and `langgraph_node` metadata, `argparse`, injected `input_fn` for offline tests, `Command(resume=...)` loop | 2 h |
| **P9 Ship and retro (extra)** | `README.md` (done), `docs/` (done), a live run on the course CSV, a live eval table (3 runs) in the README. **Live part not run in this build.** | Someone can run the offline suite from the README in 10 minutes. Live: fact check 3 of 3; three hidden stories in 3 of 3 runs; overall +18.5 on the course file; latency, cost and the `--trace` file recorded | Writing for reviewers, live evals versus offline tests, retro | 2 h |
| **P10 Durability (extra; needs live Postgres; reference code not written)** | Postgres checkpointer behind `build_graph(checkpointer=...)` in `app/core/checkpoint.py` (new), wired in `app/main.py`. Reference code is not written in this build; Stage 10.1 is the plan | A live restart keeps the open approval and the resume saves one run (`tests/test_durability.py`, live marker, not run) | Checkpointer, `PostgresSaver.setup`, thread key, durable interrupts | 2 h |

## Milestones from the site (M0 to M5), mapped to phases

| Site milestone | What the site asks | Where we build it | Done when (offline) |
|---|---|---|---|
| M0 Data | venv, `nps_by_hand.py` prints Overall NPS and the three months | P1 numbers; P8 script | `test_scripts.py::test_nps_by_hand_prints_the_fixture_numbers` |
| M1 Hands | config, three tool files, `try_tools.py` agrees with M0 | P1 and P2; P8 script | `test_hands.py`, `test_scripts.py::test_try_tools_runs_every_tool_without_an_error` |
| M2 One brain | `ScoreAnalystAgent` alone copies its numbers exactly | P3 | `test_analysts.py::test_score_report_numbers_equal_the_tool_output` |
| M3 The team | other four agents, orchestrator, `main.py --trace` shows three CALLs before any OUTPUT | P4 graph; P8 trace and CLI | `test_cli.py::test_trace_shows_the_three_analysts_before_the_planner` (fan-in order; timing is live) |
| M4 Trust | `fact_check.py`, 3 runs, fact check passes every time | P5; live runs in P9 | `test_fact_check.py`; the three runs are the learner's |
| M5 Present | the brief plus one slide the learner can defend | The brief's WHAT WE FIX FIRST section (P4 and P5). The slide is not built (presentation) | The brief has both rankings (`test_graph_flow.py` and the live run) |

## Checkpoints for the learner
- **Before P2:** write down the three hidden stories you expect from the data (drop cause, money location, data quality). After P4, compare them with what the brief says.
- **After P4:** record latency for the three analysts and for the whole run. The parallel branches should overlap in the trace.
- **After P5:** note the fact-check failures you saw during live runs and how you changed the writer prompt. That is interview material.
- **After P8:** run `python -m app.cli --trace --log-dir logs` on the course file and keep the trace file. That file is the rubric's "parallel phase verified" evidence.
- **After P7:** run the offline suite with no network. If anything needs the network, it is a bug in the test.

## Import order
- `tests/conftest.py` imports only `app.tools.survey` at the top; `app.store` is imported inside the `sessions` fixture.
- `tests/test_nps_maths.py` (P1) imports only `app.tools.survey`. `test_hands.py` (P2) imports P1 and P2 modules. `test_analysts.py` (P3 and P4) imports nodes and tools. `test_alert.py` (P4) and `test_fact_check.py` (P5) import only their modules.
- `tests/test_llminfo.py` (P3) imports only `app.core.llminfo`. `tests/test_provider_failure.py` (P4 to P6) imports the graph and the store, so it collects only after those files exist.
- **Known limit:** `app/graph.py` and `app/nodes/team.py` import the P5 fact check and the P6 store at the top, so a graph test (P4 onward) collects only after those files exist. Tests of P0 to P3 and the alert and fact-check tests do not depend on them.

## Not built in this project
- **NOT BUILT: Postgres checkpointer.** `MemorySaver` in v1, so a restart loses open approvals (DESIGN section 4, C4, and section 9). Phase 10 holds the plan; the reference code is not written, because the check needs a live Postgres (open question 1).
- **NOT BUILT: `BaseStore` memory.** No per-user memory in v1 (DESIGN section 3). Learner decision: DESIGN open question 11.
- **NOT BUILT: follow-up Q&A on a finished brief (learner's N7).** It needs a `route_start` node and reads of checkpoint state (DESIGN section 4, C3).
- **NOT BUILT: `--stream`.** Token streaming is UI work; the writer returns in one call (DESIGN C7, S35).
- **NOT BUILT: the M5 slide** (S41, presentation).
- **NOT BUILT: stretch picks beyond the two chosen.** LLM theme tagger, close-the-loop drafts and month-on-month view are not picked (S43, S44, S46). The two picks are the guardrail (P5) and the label-aware fact check (P5, Stage 5.3).
- **NOT RUN: live half of P9.** The live run on the course CSV, the 3-run eval table, the latency and cost numbers, and the `--trace` file need the real file and Azure values. The offline half is built.
