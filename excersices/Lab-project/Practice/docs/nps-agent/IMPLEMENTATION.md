# NPS Agent: implementation details

How to build each phase in [PHASES.md](PHASES.md). Format for each piece: **Why → names to look up → pseudocode → reference card (collapsed; try first)**. Reference cards show only the tricky parts, never whole files.

## File layout (all under `Practice/api/`)

```
bots/nps_agent/
  __init__.py
  router.py              # 3 lines: build_bot_router(nps_graph)         (N0)
  graph.py               # NPSState, nodes, edges, compile               (N0, N3–N7)
  config.py              # thresholds, churn scenarios, segment columns  (N2)
  schemas.py             # Pydantic hand-off forms                       (N3–N4)
  prompts.py             # one prompt string per agent                   (N3–N4)
  fact_check.py          # the auditor, pure Python                      (N5)
  store.py               # NpsRun, NpsCallback SQLAlchemy models         (N6)
  tools/
    __init__.py
    survey_tools.py      # load, nps_stats, overview, segments, revenue at risk, mismatches, callbacks
    theme_tools.py       # keyword themes
    whatif_tools.py      # estimate_fix_impact
  data/nps_survey.csv    # you download it                               (N1)
  scripts/
    nps_by_hand.py       # N1
    try_tools.py         # N2
tests/
  test_nps_tools.py      # N2, no LLM, no DB
```
**Rule:** `tools/` imports **only** pandas and `config`. It must not import `core.users` (which needs `DATABASE_URL`) or any LLM, so it stays testable anywhere.

Run commands from `Practice/api` so `bots...` imports resolve: `python -m bots.nps_agent.scripts.try_tools`, `python -m pytest tests/test_nps_tools.py`.

---

## N0 · Scaffold

**Why:** prove the platform claim first. A new bot is one folder plus one line per layer.

**Pseudocode:**
1. Create the package with an empty `__init__.py`.
2. In `graph.py`: `NPSState` with just `message` and `reply`; one node `hello` returning `{"reply": "NPS agent ready"}`; START → hello → END; compile with the shared checkpointer (S5).
3. `router.py`: `router = build_bot_router(nps_graph)`.
4. Add `("nps-agent", nps_agent_router)` to `bots/__init__.py`.
5. In `bots.ts` (Claude can edit it): an `nps-agent` entry, `status: "ready"`.

**Names:** `StateGraph`, `START`, `END`, `.compile(checkpointer=...)`.

**Verify:** `/docs` lists `/api/nps-agent/chat`; the UI shows the reply.

---

## N1 · Data by hand

**Why:** know the right answer **before** any agent touches it. Every later number gets checked against this.

**Pseudocode:**
1. `df = read_csv(path)`.
2. Promoters = score ≥ 9, detractors = score ≤ 6 (boolean masks).
3. NPS = (promoters − detractors) / total × 100, rounded to 1 decimal.
4. Repeat per month with `groupby("month")`.

**Names:** `pd.read_csv`, `df["score"] >= 9`, `.sum()` on booleans, `groupby(...).apply` or a loop over `groupby`.

**Expected:** overall **+18.5** from 268 / 175 / 157. Jul ≈ **+32**, Sep ≈ **−6.5** (the course states these; confirm them yourself).

---

## N2 · Hands (tools)

**Why:** "code computes, agents reason". Every number the brief can contain is produced here and unit-tested.

### config.py
- `PROMOTER_MIN = 9`, `PASSIVE_MIN = 7`, `LOW_SAMPLE = 30`, `Z_95 = 1.96`
- `SEGMENT_COLUMNS = ["month", "product", "channel", "tenure"]`
- `CHURN_SCENARIOS = {"house": {"promoter": 0.03, "passive": 0.10, "detractor": 0.25}, "pessimistic": {"promoter": 0.05, "passive": 0.15, "detractor": 0.35}}`
- `SURVEY_PATH` from env `NPS_SURVEY_PATH`, defaulting to `data/nps_survey.csv` next to this file (`Path(__file__).parent`).
- `THEMES`: dict of theme → keywords, e.g. `"otp_login": ["otp", "login", "log in", "update"]`. Start with 6–8 themes, reading 30 comments to pick them.

### survey_tools.py functions

| Function | Returns (a dict, JSON-safe) |
|---|---|
| `load_survey(path=SURVEY_PATH)` | DataFrame plus a `group` column (promoter/passive/detractor). Cached. |
| `nps_stats(scores)` | `n, promoters, passives, detractors, promoter_pct, detractor_pct, nps, moe_95, low_sample` |
| `get_nps_overview()` | overall `nps_stats` + a `monthly` list + `change_first_to_last` |
| `get_nps_by_segment(column, month=None)` | rows per segment value, sorted by NPS; `{"error": ...}` if the column isn't in `SEGMENT_COLUMNS` |
| `get_revenue_at_risk(churn_rates, group_by="product")` | `total_at_risk_lakh`, a by-segment list, by-group (detractor/passive/promoter) totals, and **`assumptions` echoed back** |
| `find_score_comment_mismatches()` | rows where score ≤ 3 but the comment is positive (and score ≥ 9 but negative), plus `nps_if_low_scores_meant_10` |
| `get_callback_list(limit=10)` | detractors sorted by `annual_revenue_inr` desc: id, product, channel, revenue, theme, 60-char snippet |

**Names:** `functools.lru_cache`, `Series.map`, `Series.std(ddof=1)`, `math.sqrt`, `round`, `groupby`, `sort_values`, `DataFrame.to_dict("records")`, `pathlib.Path`.

**Margin of error idea:** map each score to +1 / 0 / −1. NPS is the mean × 100; the 95% margin is `1.96 × std / √n × 100`. For 600 answers that gives about **±6.6**.

**Expected loss idea:** revenue at risk = Σ (revenue × churn chance for that customer's group). Report it in **lakh** (÷ 1,00,000) so the LLM never counts zeros.

<details><summary>Reference: nps_stats and get_nps_by_segment</summary>

```python
import math
from functools import lru_cache
import pandas as pd
from bots.nps_agent import config


def _bucket(score: int) -> str:
    if score >= config.PROMOTER_MIN:
        return "promoter"
    if score >= config.PASSIVE_MIN:
        return "passive"
    return "detractor"


@lru_cache(maxsize=4)
def load_survey(path: str = str(config.SURVEY_PATH)) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["comment"] = df["comment"].fillna("")
    df["group"] = df["score"].map(_bucket)
    return df


def nps_stats(scores: pd.Series) -> dict:
    n = int(scores.size)
    if n == 0:
        return {"n": 0, "nps": None, "moe_95": None, "low_sample": True}
    values = scores.map(lambda s: 1 if s >= config.PROMOTER_MIN else (0 if s >= config.PASSIVE_MIN else -1))
    moe = config.Z_95 * values.std(ddof=1) / math.sqrt(n) * 100 if n > 1 else None
    return {
        "n": n,
        "promoters": int((values == 1).sum()),
        "passives": int((values == 0).sum()),
        "detractors": int((values == -1).sum()),
        "promoter_pct": round((values == 1).mean() * 100, 1),
        "detractor_pct": round((values == -1).mean() * 100, 1),
        "nps": round(values.mean() * 100, 1),
        "moe_95": round(moe, 1) if moe is not None else None,
        "low_sample": n < config.LOW_SAMPLE,
    }


def get_nps_by_segment(column: str, month: str | None = None) -> dict:
    if column not in config.SEGMENT_COLUMNS:
        return {"error": f"column must be one of {config.SEGMENT_COLUMNS}"}
    df = load_survey()
    if month:
        df = df[df["month"] == month]
        if df.empty:
            return {"error": f"no answers for month {month}"}
    rows = [{column: key, **nps_stats(g["score"])} for key, g in df.groupby(column)]
    rows.sort(key=lambda r: r["nps"])
    return {"column": column, "month": month, "segments": rows,
            "note": "segments with low_sample=true must not be called best or worst"}
```
</details>

### theme_tools.py
- `tag_themes(comment) -> list[str]`: lowercase the comment, return every theme whose keyword appears.
- `get_comment_themes(group="detractor", top_n=5)`: count themes within that group; for each, `count`, `share_pct` of the group, and 2 short quotes.

### whatif_tools.py
- `estimate_fix_impact(theme, churn_rates)`: "if we fix theme X, its detractors become passives".
  - NPS points gained = k / n × 100, where k = detractors tagged with X.
  - ₹ saved = Σ revenue of those k × (churn_detractor − churn_passive) ÷ 1e5 (lakh).
  - Return both, plus k and the assumptions. Rank all themes **both ways** in the planner.

**Pytest ideas (no LLM):** overall NPS is 18.5; counts 268/175/157; a bad column returns `"error"`; MOE for overall is about 6.6; revenue at risk with all churn rates set to 0 is 0; `estimate_fix_impact("not_a_theme")` returns `"error"`, not a crash.

---

## N3 · One brain (score_analyst)

**Why:** learn the tool-calling loop on one agent before building the team.

**Pseudocode:**
1. `schemas.py`: `MonthNps(month, nps, n)`, `SegmentFinding(column, value, nps, n, low_sample)`, `ScoreReport(overall_nps, moe_95, monthly: list[MonthNps], worst_month, drill_down: list[SegmentFinding], summary)`.
2. Wrap the tool functions for the LLM with `@tool` (or `StructuredTool.from_function`). The docstring is what the LLM reads, so make it precise.
3. Build the agent: model = `get_chat_model()`, tools = [overview, by_segment], `response_format=ScoreReport`.
4. Node: invoke it with a prompt ("1) get the overview 2) find the worst month 3) drill into it by channel and product 4) fill the report; copy numbers exactly, signs included"); return `{"score_report": result["structured_response"].model_dump()}`.

**Names:** `langchain_core.tools.tool`, `langchain.agents.create_agent(model, tools, response_format=...)` (LangChain 1.x; older versions: `langgraph.prebuilt.create_react_agent`, same arguments), `result["structured_response"]`, `BaseModel.model_dump()`, `Field(description=...)`.

**Verify:** run the node alone in a scratch script; every number in `ScoreReport` matches `try_tools.py`. LangSmith shows 2–4 tool calls.

---

## N4 · The team (parallel → dependent → synthesis)

**Why:** three analyses don't depend on each other, so run them at once. The planner needs their results; the writer needs everything.

**Pseudocode:**
1. `settings` node: `interrupt(input card)` → resume value → `{"settings": {...}, "writer_attempts": 0}`. Skip → house defaults.
2. `voice_of_customer`: agent with `get_comment_themes`; output `VocReport(themes[name, count, share_pct, quotes], root_causes[])`.
3. `churn_risk`: **in code** first, call `get_revenue_at_risk(settings churn rates)`. Then the agent gets that result in its prompt, plus tools `find_score_comment_mismatches` and `get_nps_by_segment`. Output `ChurnReport(total_at_risk_lakh, top_segments, loud_vs_costly, data_quality_flags, nps_if_low_scores_meant_10, assumptions)`.
4. `action_planner`: reads `voc_report` top themes, calls `estimate_fix_impact` for each and `get_callback_list`. Output `ActionPlan(fixes_by_nps[], fixes_by_money[], first_fix, why, callback_ids[])`.
5. `alert_level` (python, no LLM): latest month NPS < 0 **or** a drop of 20+ points → RED; a drop of 10+ **or** overall < 20 → AMBER; else GREEN. Return reasons.
6. `report_writer`: no tools; model with `max_tokens≈1500`; prompt with all reports as JSON plus the alert, `focus` and fixed sections: `ALERT · HOW BAD · WHY · MONEY AT RISK · WHAT WE FIX FIRST (two rankings) · CALL BACK THIS WEEK · DATA CAVEATS`. Return `{"brief": text, "writer_attempts": +1}`.
7. Wire the edges (card below).

**Names:** `interrupt`, `add_edge(["a", "b", "c"], "next")` (waits for all three), `add_conditional_edges`, `json.dumps(report, ensure_ascii=False)`.

<details><summary>Reference: graph wiring</summary>

```python
builder = StateGraph(NPSState)
for name, fn in [("settings", settings), ("score_analyst", score_analyst),
                 ("voice_of_customer", voice_of_customer), ("churn_risk", churn_risk),
                 ("action_planner", action_planner), ("alert_level", alert_level),
                 ("report_writer", report_writer), ("fact_check", fact_check_node),
                 ("callback_approval", callback_approval), ("save_run", save_run)]:
    builder.add_node(name, fn)

builder.add_edge(START, "settings")              # N7 replaces this with add_conditional_edges(START, route_start, ...)
for analyst in ("score_analyst", "voice_of_customer", "churn_risk"):
    builder.add_edge("settings", analyst)        # fan-out: the 3 run in the same step
builder.add_edge(["score_analyst", "voice_of_customer", "churn_risk"], "action_planner")  # fan-in
builder.add_edge("action_planner", "alert_level")
builder.add_edge("alert_level", "report_writer")
builder.add_edge("report_writer", "fact_check")
builder.add_conditional_edges("fact_check", after_fact_check, {"retry": "report_writer", "ok": "callback_approval"})
builder.add_edge("callback_approval", "save_run")
builder.add_edge("save_run", END)

nps_graph = builder.compile(checkpointer=checkpointer)
```
</details>

**Verify:** UI steps show `settings` → 3 analysts (in any order) → `action_planner` → `alert_level` → `report_writer` → `fact_check`. The LangSmith timeline shows the 3 analyst spans overlapping.

---

## N5 · Trust (fact check)

**Why:** a demo becomes something you can send a CEO only once code re-checks the headline numbers.

**Pseudocode:**
1. `expected_numbers(state)` builds a dict of label → string as it must appear: overall NPS `f"{x:+.1f}"`, latest month NPS (signed), total at risk in lakh `f"{x:.1f}"`, the first fix's NPS points.
2. `fact_check(brief, expected)`: normalise the Unicode minus `−` to `-`, then extract all numbers with a regex, keeping the sign. Each expected value must appear → otherwise add a failure string.
3. Node: run the check. Pass → `{"fact_check": ..., "reply": brief}`. Fail and attempts < 2 → `{"fact_check": ...}` and the router sends it back to the writer, **with the failures included in the writer prompt**. Fail at the limit → `reply = "⚠️ Fact check failed: ...\n\n" + brief`.
4. `after_fact_check(state)` returns `"retry"` or `"ok"`.

**Why `reply` is set here and not in the writer:** the shared streamer streams any `reply`. If the writer set it, a retried brief would stream twice.

**Names:** `re.findall(r"[+-]?\d+(?:\.\d+)?", text)`, `str.replace`, f-string format spec `:+.1f`.

<details><summary>Reference: fact_check.py</summary>

```python
import re

_NUM = re.compile(r"[+-]?\d+(?:\.\d+)?")


def fact_check(brief: str, expected: dict[str, str]) -> dict:
    text = brief.replace("−", "-")          # the writer may use a Unicode minus
    found = set(_NUM.findall(text))
    failures = [f"{label}: expected {value}" for label, value in expected.items() if value not in found]
    return {"passed": not failures, "failures": failures, "checked": len(expected)}
```
Test it with a brief where you change "+18.5" to "18.5": it must fail, because the sign is part of the fact.
</details>

---

## N6 · Human gate (callback approval) and persistence

**Why:** the bank doesn't contact customers without sign-off, and what gets "sent" must equal exactly what was approved.

**Pseudocode:**
1. `callback_approval`: build the approval card from `get_callback_list(10)`: details rows "R0123 · Wealth · ₹3,00,000 · 'New advisory fee…'", total "₹X lakh across N customers", `payload = {"response_ids": [...]}`. Then `decision = interrupt(card)`.
2. Approve → `{"callbacks": card payload rows}`. Reject → `{"callbacks": [], "reply": "Okay, nothing was sent."}`.
3. `save_run`: insert an `NpsRun` (settings, key metrics, alert, brief, fact_check passed); insert an `NpsCallback` per approved id with status `queued` and `approved_by = user_id` from `config["configurable"]`. Reply "Queued N callbacks for the RM team."
4. Tables: reuse `Base` and `SessionLocal` from `core.users`; create them once with `Base.metadata.create_all(engine)` in a small script.

**Watch out: interrupts re-run the node.** On resume, LangGraph runs `callback_approval` again from the top, so everything **before** `interrupt()` must give the same result. Build the card id from stable data (e.g. a hash of the thread id and the response ids), not `uuid4()`, and don't write to the DB before the interrupt.

**Names:** `interrupt`, `RunnableConfig`, `config["configurable"]["user_id"]`, `Mapped`, `mapped_column(JSONB)`, `ForeignKey("users.user_id")`, `hashlib.sha256`.

**Verify:** approve → `SELECT count(*) FROM nps_callbacks WHERE run_id = ...` equals the number of card rows. Reject → no new rows.

---

## N7 · Follow-ups and evals

**Pseudocode:**
1. `route_start(state)`: if there's no `brief` in state → `"run"`; else classify the message with structured output `Literal["run", "qa", "off_topic"]`.
2. `qa` node: prompt = the question + all reports (JSON) from state + tool `get_nps_by_segment`; reply in 2–5 sentences, numbers only from the reports or tools.
3. `evals/run_evals.py`: invoke the graph 3 times with a fixed message, auto-approve both interrupts (`Command(resume=...)`), and record fact_check passed, latency, alert level and story checks (simple keyword checks: "otp"/"login" in WHY, "wealth" in MONEY, "mismatch"/"meant 10" in CAVEATS). Print a Markdown table and paste it into the README.

**Names:** `add_conditional_edges(START, route_start, {...})`, `graph.get_state(config)`, `graph.invoke(Command(resume=...), config)`, `time.perf_counter`.
