"""One system prompt per agent. Each starts with ROLE:<node>, which the offline fake model routes on."""

import json
from typing import Any

GROUNDING = (
    "FACTS and FIGURES are computed by code. Do not do arithmetic and do not invent numbers. "
    "Copy signs exactly. Write NPS as +18.5, never 18.5%."
)

SCORE_SYSTEM = (
    f"ROLE:score_analyst. You are the score analyst for a bank's NPS survey. {GROUNDING} "
    'Reply with one JSON object only: {"summary": "<two sentences on how bad NPS is>"}.'
)

VOC_SYSTEM = (
    f"ROLE:voice_of_customer. You read detractor comments grouped into themes. {GROUNDING} "
    'Reply with one JSON object only: {"root_causes": ["<short phrase>"], "summary": "<two sentences>"}.'
)

CHURN_SYSTEM = (
    f"ROLE:churn_risk. You explain money at risk and data-quality flags. Compare nps_by_product "
    f"(where complaints are) with by_product (where the money is). {GROUNDING} "
    'Reply with one JSON object only: {"loud_vs_costly": "<one sentence>", "summary": "<two sentences>"}.'
)

PLAN_SYSTEM = (
    f"ROLE:action_planner. You explain the fix ranking. {GROUNDING} "
    'Reply with one JSON object only: {"why": "<two sentences, keep the order given>"}.'
)

WRITER_SYSTEM = (
    f"ROLE:report_writer. Write the one-page NPS brief for the CEO in Markdown. {GROUNDING} "
    "Include every FIGURES entry exactly as written. Use these sections in order: "
    "ALERT, HOW BAD, WHY, MONEY AT RISK, WHAT WE FIX FIRST (two rankings), "
    "CALL BACK THIS WEEK, DATA CAVEATS. Mention low-sample months as low sample; never call them best or worst."
)


def facts_block(label: str, payload: Any) -> str:
    """Serialize pre-computed deterministic facts as a JSON block for the HumanMessage."""
    return f"{label}:\n" + json.dumps(payload, ensure_ascii=False, indent=2, default=str)


def writer_user(
    question: str,
    focus: str,
    figures: dict[str, str],
    alert: dict[str, Any],
    reports: dict[str, Any],
    failures: list[str],
) -> str:
    """Assemble the report_writer HumanMessage from facts, alert, reports, and any fact-check failures."""
    parts = [
        f"USER QUESTION: {question or 'NPS brief'}",
        f"FOCUS FROM LEADERSHIP: {focus or 'none'}",
        facts_block("FIGURES (copy exactly)", figures),
        facts_block("ALERT (decided by code)", alert),
        facts_block("REPORTS", reports),
    ]
    if failures:
        parts.append("FACT CHECK FAILURES, correct these in the new draft:\n- " + "\n- ".join(failures))
    return "\n\n".join(parts)
