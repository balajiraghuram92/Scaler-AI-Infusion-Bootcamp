# p03 NPS analyst in a box: system design

Project 3 of the AWS AI Capstone set, rebuilt as a standalone work assignment. Decisions D1 to D8 come from the learner's own design in [../../../Lab-project/Practice/docs/nps-agent/DESIGN.md](../../../Lab-project/Practice/docs/nps-agent/DESIGN.md). This doc keeps them and records where this standalone build differs (section 4, rows marked **changed** or **new**).

## 1. Problem framing

> Head of CX, Monday: "Quarterly NPS dropped. On Thursday the CEO will ask how bad it is, why, how much money is at risk, and what we are doing. Two analysts took three days in Excel last quarter. Can the agents do the first draft before lunch?"

- **Who asks:** a CX lead at a fictional bank, chatting with the analyst in one thread.
- **Input:** a survey CSV with columns `response_id, date, month, product, tenure, channel, score, comment, annual_revenue_inr`. The course file (about 600 answers, Jul to Sep 2026) is not in the repo; the code reads its path from `NPS_SURVEY_PATH`. Tests use a 40-row fictional fixture.
- **Output:** a one-page brief with a RED, AMBER or GREEN alert, two fix rankings (NPS points and rupees), a callback list that a human approves, and data caveats.
- **Good looks like:** every number in the brief comes from code and passes a fact check. The brief names the three hidden stories: the drop cause (login and OTP failures), where the money sits (Wealth detractors), and a data-quality problem in the scores (positive comments on very low scores).

## 2. Requirements

**Functional**
- F1. One chat message ("Why did NPS drop this quarter?") starts a run that answers the four CEO questions and produces the brief.
- F2. The run starts with a settings card: churn scenario (`house` or `pessimistic`) and an optional focus. Skip uses the house defaults. The chosen rates are shown in the brief.
- F3. Two rankings of fixes: most NPS points recovered, and most rupees saved (lakh).
- F4. Segments with fewer than 30 answers carry `low_sample: true` and are never called best or worst. Score and comment mismatches are flagged, never silently corrected.
- F5. Nothing is queued for the RM team until a human approves the callback list (approval card with a payload hash).
- F6. Approved callbacks and the run are saved to `nps_runs` and `nps_callbacks`. A rejected or stale approval saves nothing.
- F7. Tools never raise. Bad input returns an error dict. A survey that cannot be scored ends the run with a plain message.

**Non-functional (numbers)**
- Correctness first: NPS, counts, margins and rupee figures come from pandas. The LLM does no arithmetic. Offline tests match hand counts exactly on the fixture (overall +7.5, monthly +40.0, +8.3, -30.8).
- Latency: full live run under 60 s p95 on the 600-row CSV. The three analysts run in parallel, so the wait is the slowest analyst, then planner, alert, writer. Offline suite under 10 s.
- Cost: under ₹5 per run on Haiku, about 5 to 6 LLM calls per run (section 11). Measured live, not in this build.
- Quality: the fact check passes in 3 of 3 runs with the same settings. All three hidden stories appear in 3 of 3 runs (live eval, section 10).
- Data retention: runs and callbacks are kept for audit. Callback rows store the theme reason and no comment text; the 60-character snippet is shown on the approval card only. The saved brief may quote short comment fragments (open question 9). No automatic deletion in v1 (open question 4).
- Testable without an LLM: every tool is a pure function; the graph runs offline with a routed fake model.

**Out of scope (v1):** CSV upload from the UI, real email or CRM sending, dashboards, follow-up Q&A on a finished brief, LLM theme tagging, per-user memory.

## 3. What we reuse from Trip Buddy

Trip Buddy is the learner's shared app. This project is standalone, so it copies patterns, not modules.

| Trip Buddy part | Status here | Note |
|---|---|---|
| FastAPI router with `X-User-Id` dependency | **changed** | Own `app/api.py`; header trust is a v1 shortcut (section 8). |
| LangGraph `StateGraph`, `interrupt()` and `Command(resume=...)` | **reused** pattern | Fixed fan-out and a retry loop are new (section 4). |
| `get_llm` / `enquire_llm` in `core/llminfo.py` | **changed** | Takes the model as an argument so tests pass a fake through the same function. JSON text is parsed into Pydantic (ADR-002). |
| Approved payload hashed, checked with `hmac.compare_digest` | **reused** | Hash is over sorted response ids (ADR-003). |
| SQLAlchemy 2.0 models and `DATABASE_URL` | **changed** | Own models: `nps_runs`, `nps_callbacks`. SQLite in tests. |
| Postgres checkpointer and `BaseStore` memories | **not reused** | v1 uses `MemorySaver`; no per-user memory is needed for a one-off brief. |
| pgvector hybrid RAG and `eval_rag.py` | **not reused** | No corpus to retrieve from; the evals here are numeric and rubric-based. |

## 4. Decisions and trade-offs

| # | Decision | Alternatives | Chosen | Why |
|---|---|---|---|---|
| D1 | Orchestration | LLM orchestrator calls agents as tools | **Fixed-edge `StateGraph`**: fan-out, fan-in, retry loop | Parallelism is guaranteed, the order is testable, and token use is lower. Trade-off: less flexibility, which this workflow does not need. |
| D2 | Framework | OpenAI Agents SDK | LangChain `ChatAnthropic` (Azure AI Foundry) + LangGraph | Repo rule, same platform as Trip Buddy. |
| D3 | Hand-offs | JSON in prompts | **Pydantic contracts** | Typed hand-offs fail early. **Changed:** transport is JSON text parsed by Pydantic, not `with_structured_output` (ADR-002). |
| D4 | Alert level | Writer reads a table and decides | **Python computes RED / AMBER / GREEN** | Verdicts come from rules. The writer phrases them and cannot change them. |
| D5 | Fact check | Script after the run | **Graph node with a retry edge**, max 2 writer attempts | Guardrail is visible in the trace. **Changed:** "max 2" means two writer attempts (one retry), as in the learner's N5. |
| D6 | Human in the loop | Stretch goal | **Core:** approval interrupt for the callback list | Banks do not contact customers without sign-off. Binds approval to a payload hash (ADR-003). |
| D7 | Data storage | Pandas only, or SQL aggregation | **Pandas over CSV**, results saved with SQLAlchemy | 600 rows do not need SQL aggregation. Saved runs make results auditable. |
| D8 | Assumptions | Hard-coded in code | **`config.py` defaults plus a scenario picker**, echoed above every brief with any settings warning | An assumption a person can see is one they can challenge. |
| C1 | **Changed from learner N3:** the analysts call no tools | Learner N3: each analyst is a tool-calling agent (`bind_tools`, `response_format`) that chooses its own drill-downs | **Code computes every number; the LLM writes a short JSON narrative** (ADR-001). The analysts do not call tools, and the LLM never sets a number, rate or rank. | Stops the LLM copying numbers, which cannot be tested offline. Trade-off: the analysts are less agentic and the drill-downs are fixed (worst month by channel and product). The learner can bring back `bind_tools` for the score analyst (open question 6). |
| C2 | Churn analyst tools | Learner: revenue, mismatches and segment NPS | Revenue and mismatches only | Segment NPS already comes from the score analyst; fewer moving parts. |
| C3 | Follow-up Q&A (learner N7) | Build now | **Not built** | Out of this build. Needs a `route_start` and reads of checkpoint state. |
| C4 | Checkpointer | Postgres (Trip Buddy) | **`MemorySaver` in v1** | A local demo does not need durable state. A restart loses open approvals (section 9). |
| C5 | Thread key | Client thread id as given | **Namespaced by user id** (`user:thread`) | One user cannot resume another user's run by guessing a thread id. |
| C6 | Writer model | Same model as analysts | **Separate instance with `max_tokens=1500`** | Learner's S4 advice: the brief is longer than the analyst JSON. |

## 5. Architecture

```mermaid
flowchart LR
    START((start)) --> ask_settings[ask_settings<br/>preflight, then input card]
    ask_settings -- "survey error" --> END1((end))
    ask_settings --> score[score_analyst]
    ask_settings --> voc[voice_of_customer]
    ask_settings --> churn[churn_risk]
    score --> planner[action_planner]
    voc --> planner
    churn --> planner
    planner --> alert[alert_level<br/>python]
    alert --> writer[report_writer]
    writer --> fc[check_facts<br/>python]
    fc -- "fail, attempts below 2" --> writer
    fc -- "pass, or limit reached" --> cb[callback_approval<br/>approval card]
    cb --> save[save_run<br/>python, only if approved]
    save --> END2((end))
```

**Components**
- **Hands (tools, pandas):** `app/tools/survey.py` (NPS stats, overview, segments), `themes.py` (keyword themes), `risk.py` (revenue at risk, mismatches, callback list), `whatif.py` (fix impact, ranking). All wrapped by `guard.py`.
- **Brains (LLM nodes):** `score_analyst`, `voice_of_customer`, `churn_risk`, `action_planner`, `report_writer`. Each has one system prompt in `prompts.py` and one Pydantic narrative model.
- **Auditor:** `fact_check.py` (expected figures, regex check, retry route) and `alert.py` (thresholds).
- **Manager:** the edges in `graph.py` (D1).
- **Gate and store:** `nodes/team.py` (approval, save) and `store.py` (models, persist, list).
- **Edge:** `api.py` (`/nps/chat`, `/nps/resume`) and `main.py` (`create_app`, a factory).

## 6. State and contracts

```python
class NPSState(TypedDict, total=False):
    message: str                 # the leader's question
    settings: dict[str, Any]     # scenario, focus, rates (from CHURN_SCENARIOS), warning
    run_error: str               # set when the survey cannot be scored; the run ends
    score_report: dict[str, Any]
    voc_report: dict[str, Any]
    churn_report: dict[str, Any]
    action_plan: dict[str, Any]
    alert: dict[str, Any]        # {"level": "RED", "reasons": [...]}
    writer_attempts: int
    brief: str
    fact_check: dict[str, Any]   # {"passed", "failures", "checked"}
    reply: str                   # the only text shown in chat
    approved: bool
    approval_status: str         # approved | rejected | stale
    approval_hash: str
    callbacks: list[dict[str, Any]]
```

The three analysts write different keys, so no reducer is needed.

**Who writes what**

| Node | Numbers (code) | Words (LLM, JSON → Pydantic) |
|---|---|---|
| `score_analyst` | overall, monthly, worst month, drill-downs | `ScoreNarrative(summary)` |
| `voice_of_customer` | themes, counts, shares, quotes | `VocNarrative(root_causes, summary)` |
| `churn_risk` | at risk (lakh), by product and group, mismatches | `ChurnNarrative(loud_vs_costly, summary)` |
| `action_planner` | both fix rankings, first fix (top NPS points), callback ids | `PlanNarrative(why)` |
| `report_writer` | none (copies FIGURES) | Markdown brief (plain text) |

**HTTP contract**
- `POST /nps/chat` with header `X-User-Id` and body `{message, thread_id}` returns `{status: "interrupted", card}` or `{status: "done", reply, alert, fact_check}`.
- `POST /nps/resume` with the same header and body `{thread_id, value}` answers the card. Settings card value: `{scenario, focus}` or `{action: "skip"}`. Approval value: `{decision: "approve" | "reject", payload_hash}`.
- Errors: 401 without `X-User-Id`; 502 when the model output is unusable (nothing saved).

## 7. Data and memory

| Table | Columns | Purpose |
|---|---|---|
| `nps_runs` | `run_id` (uuid), `user_id`, `thread_id`, `settings` (JSON), `metrics` (JSON), `alert_level`, `brief`, `fact_check_passed`, `approval_hash`, `created_at` | Audit trail and the numbers for the README. |
| `nps_callbacks` | `id`, `run_id` (FK), `response_id`, `product`, `annual_revenue_inr`, `reason` (theme or `untagged`), `status` (`queued`), `approved_by` (user id), `created_at` | Exactly what the human approved. |

- `user_id` is a string from the header; there is no users table in this standalone build.
- Every per-user read filters by `user_id` (`list_runs`). The isolation test is in `tests/test_api.py`.
- Callback rows store no comment text. The approval card shows a 60-character snippet, which is not saved. The run's `brief` is saved and may quote short comment fragments (open question 9).
- Survey data is read-only from the CSV, cached per path with `lru_cache`.

## 8. Security and isolation

- `user_id` comes only from the request header, passed to the graph as `config["configurable"]["user_id"]`. The LLM never chooses ids, rates or amounts.
- Churn rates come from `settings`. A bad scenario falls back to house rates with a warning shown in the brief (test: `test_invalid_settings_fall_back_to_house_with_a_warning`).
- The thread key is `user:thread`, so a second user cannot resume the first user's run.
- The approval binds to a SHA-256 of the sorted response ids. A changed list between card and resume gives `stale`, and nothing is saved (ADR-003).
- Money maths is plain Python. The writer copies figures from a list the code builds.
- No side effect above an interrupt. Nothing is written before the approval decision (test: `test_nothing_is_saved_before_the_approval_decision`).
- **v1 shortcut:** `X-User-Id` is trusted as given. Before any deployment, replace it with a verified identity claim (Entra ID token) in `get_current_user`.
- Secrets live in environment variables. Their names are in `.env.example`; values never go in files.

## 9. Failure modes

| Failure | Handling | Proof |
|---|---|---|
| Server restart mid-approval | `MemorySaver` loses the paused run. The learner must start again. | Untested (by design in v1). Fix: Postgres checkpointer (open question 1). |
| Double click on approve | The first resume saves and ends the thread. A second resume has no open interrupt and fails. | Untested here. Fix: idempotency key on the run (open question 5). |
| Bad LLM output (not JSON, wrong shape) | `parse_model` raises `ValueError`. API returns 502. Nothing saved. | `test_unusable_model_output_raises_and_saves_nothing` (graph), `test_unusable_model_output_is_a_502_and_saves_nothing` (API) |
| Provider timeout or outage | Exception propagates. No canned fallback text (repo rule). `max_tokens` bounds the response. | Untested. Open question 2 (timeouts and retry policy). |
| Wrong figure in the brief | Fact check fails, writer retries once with the failures listed. At the limit, the brief ships behind a warning banner. | `test_wrong_figure_is_caught_and_the_writer_retries_once`, `test_two_failed_fact_checks_ship_with_a_warning_banner` |
| Sign dropped (`+7.5` written as `7.5`) | The sign is part of the expected string, so it fails. | `test_deliberately_wrong_sign_is_caught` |
| Cross-user access | Runs filtered by `user_id`. Thread keys namespaced. | `test_round_trip_saves_only_after_approve_and_lists_per_user` |
| Stale or tampered approval | Hash mismatch gives `stale`. Nothing saved. | `test_approval_with_a_different_payload_hash_is_not_saved` |
| Reject | Nothing saved; brief stays visible with a note. | `test_reject_saves_nothing_and_says_so` |
| Survey missing or malformed | Tools return error dicts. The run ends before any question. | `test_missing_survey_ends_the_run_before_any_question`, `test_missing_env_and_bad_scores_return_error_dicts` |
| Money maths drift | All rupee figures are `Decimal` sums in `risk.py` and `whatif.py`, rounded half-up to lakh; floats appear only at the return boundary. Churn rates are validated (0 to 1). | `test_revenue_at_risk_house_and_pessimistic_match_hand_sums`, `test_invalid_inputs_return_error_dicts_and_never_raise` |
| Low-sample segment called best or worst | Flag on every segment; prompt rule. A rule-based guard in the writer is not built. | Partly tested (`test_monthly_nps_matches_hand_values` checks the flags). Writer behaviour: live eval. |
| Score and comment disagree | Flagged in `data_quality_flags`, never corrected. | `test_mismatch_finds_the_one_positive_comment_with_score_two` |

## 10. Evaluation plan

**Offline (pytest, no network, no LLM):**

| Check | How | Target |
|---|---|---|
| NPS, counts, monthly, MOE | Hand counts from the fixture | Exact match |
| Alert thresholds | Boundary cases (0, -10, -20, 20) | Exact match |
| Fact check | Wrong sign, wrong value, Unicode minus | Catches wrong, accepts right |
| Save after approve | Row counts before and after decision | 0 before, equal to card after |
| Invalid input | Bad column, month, rates, limit, CSV | Error dict, never an exception |

**Live (run by the learner on the course CSV, not in this build):**
- Fact check pass rate: 3 runs, same settings. Target 3 of 3.
- Hidden stories: keyword rubric on each brief. WHY mentions login or OTP; MONEY mentions Wealth; DATA CAVEATS mentions the score-comment mismatch. Target 3 of 3 runs.
- Tool correctness on the real file: overall NPS +18.5 with counts 268, 175 and 157 (the learner's N1 check).
- Latency and cost from LangSmith or logs: under 60 s and under ₹5.

## 11. Cost and latency budget

| Step | LLM calls | Rough input / output tokens per call | Note |
|---|---|---|---|
| score, voc, churn analysts | 3 (parallel) | ~1,500 / ~150 | Facts are small JSON. |
| action planner | 1 | ~1,500 / ~150 | |
| report writer | 1 (2 with a retry) | ~3,000 / ~900 | `max_tokens=1500`. |
| **Total** | **5 to 6** | | |

- Cost per run = calls × tokens × price per token. Fill the price from the current Azure sheet when measured; this build does not quote a price.
- Latency ≈ slowest analyst + planner + writer (+ one writer retry). Parallel analysts save two analyst waits.
- Measured baseline goes into the README at P8 (phases file).

## 12. Open questions

1. **Durability:** swap `MemorySaver` for a Postgres checkpointer so a restart keeps open approvals?
2. **Timeouts and retry:** what timeout and retry policy does the provider need? Today a failure raises.
3. **Identity:** which claim replaces `X-User-Id` (Entra ID token)?
4. **Retention:** how long must `nps_runs` and `nps_callbacks` be kept, and who deletes them?
5. **Idempotency:** should a run id be the approval key, so a double click cannot queue twice?
6. **Analyst agency:** does the LLM ever need to choose drill-downs? If yes, bring back `bind_tools` for the score analyst (ADR-001 revisit).
7. **Themes:** keyword themes miss synonyms. An LLM tagger with fixed labels, cached to CSV, could be compared with keywords (stretch).
8. **Follow-ups:** the learner's N7 (questions about a finished brief) needs a router and checkpoint reads.
9. **Quotes in the saved brief:** the voc quotes carry up to 120 characters of a comment, and the writer may copy them into the brief. `nps_runs.brief` then stores that fragment. Decide whether to strip quotes before saving, or accept it and widen the retention note.

## 13. Senior interview questions (grounded in this design)

1. **Why do the three analysts run in parallel, and what does the planner wait for?** *Hint:* fan-out and fan-in edges; the planner needs all three reports; latency is the slowest branch plus the sequential tail. Say what breaks if one analyst writes a key another also writes.
2. **If the LLM writes "+7.5" but the code computed "7.5", what catches it and what happens next?** *Hint:* the fact check compares expected strings with the sign; one retry with the failures in the prompt; then a banner. Be blunt: a banner is a warning, not a fix.
3. **A user approves a callback list, then the survey file is replaced. What is saved?** *Hint:* the approval hash is over the response ids shown on the card; the resume recomputes the list; a mismatch gives `stale` and nothing is written. Name the gap: the card does not show the file's version.
4. **Why is the alert set in Python rather than by the writer, and what does that cost you?** *Hint:* verdicts must be reproducible and testable at the boundaries (0, -10, -20, 20). The cost is rigidity: a new rule means a code change and a test, not a prompt edit.
