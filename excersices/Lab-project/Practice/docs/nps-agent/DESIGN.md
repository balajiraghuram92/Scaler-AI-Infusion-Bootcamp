# NPS Agent: design doc

Bot id `nps-agent` · route `/api/nps-agent` · folder `api/bots/nps_agent/` · written 23 Nov 2026.
Course reference: Project 3, "NPS analyst in a box" (fictional Future with Shivank Bank). This doc is **my own design** for the same problem, built on the shared platform ([../PLATFORM.md](../PLATFORM.md)).

## 1. Problem framing (the work ask)
> Head of CX, Monday: "Quarterly NPS dropped. On Thursday the CEO will ask how bad it is, why, how much money is at risk, and what we're doing. Two analysts took 3 days in Excel last quarter. Can agents do the first draft before lunch?"

- **User:** a CX lead who chats with the bot in the playground.
- **Input:** `nps_survey.csv`, 600 answers from Jul–Sep 2026, 536 with comments. Columns: `response_id, date, month, product, tenure, channel, score, comment, annual_revenue_inr`.
- **Output:** a one-page **NPS brief** with a RED/AMBER/GREEN alert, two fix rankings and a callback list that a human approves.
- **Success:** every number in the brief comes from code and passes a fact check, and the brief finds the 3 hidden stories (what caused the drop, where the money at risk sits, a data-quality problem in the scores).

## 2. Requirements

**Functional**
1. Answer the 4 CEO questions plus the one-page brief, from a single chat message such as "Why did NPS drop this quarter?".
2. Show the **assumptions** (churn rates) and let the user choose a scenario before the run (input card).
3. Two rankings: **most NPS points** to recover and **most ₹ at risk**.
4. Flag low-sample segments (n < 30) and score/comment mismatches. Never silently "fix" data.
5. **Callback list approval:** nothing is "sent" to the RM team until a human approves (approval card).
6. Follow-up questions in the same thread ("which channel was worst in Sept?") are answered from the run's results, without re-running everything (N7).

**Non-functional**
- **Correctness first:** code computes, agents reason. No LLM arithmetic.
- **Latency:** full run under 60 s; the 3 analysts run **in parallel**.
- **Cost:** under ₹5 per run on Haiku. Track it in LangSmith and `nps_runs`.
- **Testable without an LLM:** every tool is a plain function with pytest tests.
- **Never crash:** tools return `{"error": ...}` on bad input; the stream always ends with `done`/`error`.

**Out of scope (v1):** uploading your own CSV from the UI (use `NPS_SURVEY_PATH`), real email or CRM sending, dashboards.

## 3. Course approach vs my design (decisions)

| # | Decision | Course | Mine | Why |
|---|---|---|---|---|
| D1 | Orchestration | LLM orchestrator calling agents `.as_tool()` | **LangGraph `StateGraph` with fixed edges**: parallel fan-out → join → planner → writer | Parallelism is guaranteed, not up to the LLM; fewer tokens; deterministic order you can test and trace. The trade-off is less flexibility, which this fixed workflow doesn't need. |
| D2 | Framework | OpenAI Agents SDK | LangChain `ChatAnthropic` (Azure Foundry) + LangGraph | Repo rule; same platform as Trip Buddy |
| D3 | Hand-offs | JSON in prompts | **Pydantic schemas** via `.with_structured_output()` | Typed contract between agents; validation errors surface early |
| D4 | Alert level | Writer reads a table | **Python computes** GREEN/AMBER/RED and the writer only phrases it | Verdicts from rules, not moods |
| D5 | Fact check | Script after the run | A **graph node** with a retry edge back to the writer (max 2) | The guardrail is part of the workflow and visible in the steps |
| D6 | Human in the loop | Stretch goal | **Core**: callback list via the approval card | Banks don't contact customers without sign-off; reuses the platform card |
| D7 | Data storage | pandas over CSV | **pandas over CSV** (cached), results saved to Postgres (`nps_runs`, `nps_callbacks`) | 600 rows don't need SQL aggregation; persisted results make runs auditable |
| D8 | Assumptions | `config.py` | `config.py` defaults **plus a scenario picker in the input card**, echoed in every tool result and under DATA CAVEATS | An assumption someone can see is one they can challenge |

## 4. Architecture

```mermaid
flowchart LR
    START((start)) --> route{route_start}
    route -- "new run" --> settings[settings<br/>input interrupt]
    route -- "follow-up and a brief exists" --> qa[qa]
    settings --> score[score_analyst]
    settings --> voc[voice_of_customer]
    settings --> churn[churn_risk]
    score --> planner[action_planner]
    voc --> planner
    churn --> planner
    planner --> alert[alert_level<br/>python]
    alert --> writer[report_writer]
    writer --> fc[fact_check<br/>python]
    fc -- "fail and attempts < 2" --> writer
    fc -- "pass or limit" --> cb[callback_approval<br/>approval interrupt]
    cb --> save[save_run<br/>python]
    save --> END((end))
    qa --> END
```

- **Hands (tools, plain Python):** `tools/survey_tools.py`, `tools/theme_tools.py`, `tools/whatif_tools.py` over a cached DataFrame.
- **Brains (LLM nodes):** `score_analyst`, `voice_of_customer`, `churn_risk`, `action_planner`, `report_writer`, `qa`. Each gets only the tools it needs.
- **Auditor:** `fact_check.py`, plain Python.
- **Manager:** the graph edges themselves (D1).

### Agents and their tools

| Node | Answers | Tools | Output schema |
|---|---|---|---|
| `score_analyst` | How bad is it? | `get_nps_overview`, `get_nps_by_segment` | `ScoreReport` |
| `voice_of_customer` | Why? | `get_comment_themes` | `VocReport` |
| `churn_risk` | How much money? Can we trust the data? | `get_revenue_at_risk`, `find_score_comment_mismatches`, `get_nps_by_segment` | `ChurnReport` |
| `action_planner` | What do we fix first? Who do we call? | `estimate_fix_impact`, `get_callback_list` | `ActionPlan` |
| `report_writer` | One page for the CEO | none (synthesis only) | Markdown `brief` |
| `qa` (N7) | Follow-up questions | read-only over state + `get_nps_by_segment` | text reply |

## 5. State and contracts

```python
class NPSState(TypedDict, total=False):
    message: str
    settings: dict[str, Any]        # scenario, churn_rates, survey_path
    score_report: dict[str, Any]    # ScoreReport.model_dump()
    voc_report: dict[str, Any]
    churn_report: dict[str, Any]
    action_plan: dict[str, Any]
    alert: dict[str, Any]           # {"level": "RED", "reasons": [...]}
    brief: str
    fact_check: dict[str, Any]      # {"passed": bool, "failures": [...]}
    writer_attempts: int
    callbacks: list[dict[str, Any]]
    reply: str
```
The parallel nodes write **different keys**, so no reducer is needed. If two parallel nodes ever write the same key, use `Annotated[list, operator.add]`.

**Interrupts used (existing platform cards only):**
- `input`: "Run settings", with fields `scenario` (select: `House (3/10/25%)`, `Pessimistic (5/15/35%)`) and `focus` (text, optional: "anything leadership asked about?", passed to the writer), plus `allow_skip: true` (skip = house defaults). A month filter is a stretch goal.

**Rule: assumptions are never LLM arguments.** Churn rates come from `settings` and are applied in code. The LLM can choose *where to drill down* (segment column, month) but never *what the assumptions are*.
- `approval`: "Send callback list to RM team". `details` = top 10 detractors by revenue (id · product · ₹ · reason), `total` = "₹X lakh across N customers", `payload` = the exact list of response_ids.

## 6. Data

| Table | Columns | Purpose |
|---|---|---|
| `nps_runs` | `run_id` uuid PK, `user_id` FK, `thread_id`, `settings` JSONB, `metrics` JSONB, `alert_level`, `brief` text, `fact_check_passed` bool, `latency_ms`, `created_at` | Audit trail plus numbers for the README |
| `nps_callbacks` | `id` PK, `run_id` FK, `response_id`, `product`, `annual_revenue_inr`, `reason`, `status` (`queued`), `approved_by` FK users, `created_at` | What the human approved, bound to the payload |

The survey CSV lives at `api/bots/nps_agent/data/nps_survey.csv` (download it yourself from the course page). It's small and fictional, so committing it is OK.

## 7. Guardrails and security
- **Grounding rule** in every prompt: use only numbers from tool results, copy signs, write NPS as "+18.5", never "18.5%".
- **Low-sample rule:** segments with n < 30 carry `low_sample: true` and must never be called best or worst.
- **Fact check** after writing (D5). On final failure the brief is still shown, with a ⚠️ banner listing the failed checks.
- **Scope guardrail:** the `route_start` classifier sends off-topic questions to a short "I analyse NPS surveys only" reply.
- **PII:** the comments are fictional, but treat them as customer data. The callback card shows a 60-character comment snippet, not the full text.

## 8. Eval plan (decide before building)

| Metric | How | Target |
|---|---|---|
| Tool correctness | pytest: overall NPS == +18.5; monthly values; counts 268/175/157 | 100% |
| Fact-check pass rate | 3 runs, same settings | 3/3 |
| Hidden stories found | Rubric checklist on each brief: drop cause · money location · data-quality issue | 3/3 stories in 3/3 runs |
| Parallelism | LangSmith trace: 3 analyst spans overlap | Yes |
| Latency / cost | `nps_runs.latency_ms`; LangSmith token cost | < 60 s, < ₹5 |

## 9. Risks and open questions
- Haiku may hit `max_tokens` on the brief. Use `get_chat_model(max_tokens=1500)` for the writer (platform S4).
- Keyword themes miss synonyms. Stretch: an LLM tagger restricted to `Literal[...]` themes, cached to CSV, compared with the keyword rules.
- `updates` streaming shows parallel nodes only as each one finishes. Fine for v1; `stream_mode="custom"` can add progress later.
