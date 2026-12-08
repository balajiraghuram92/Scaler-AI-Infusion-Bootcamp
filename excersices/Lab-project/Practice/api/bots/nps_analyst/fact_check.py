"""Auditor in plain Python: every headline figure must appear on the brief line carrying its label, sign included.

Label-aware: a figure counts only on a line that holds its label. The same number on another line of the
brief does not rescue a wrong figure on the labelled line.
"""

import re
from typing import Any, Literal

from bots.nps_analyst import config
from bots.nps_analyst.schemas import FactCheckResult

_NUM = re.compile(r"[+-]?\d+(?:\.\d+)?")

# Lower-case words that must appear on the same line as the figure. A label with no entry
# is matched by its own lower-cased text.
LABEL_ANCHORS: dict[str, str] = {
    "overall NPS": "overall nps",
    "latest month NPS": "latest month nps",
    "total at risk (lakh)": "at risk",
    "top fix NPS points": "fix",
}


def expected_numbers(state: dict[str, Any]) -> dict[str, str]:
    """Build exact stringified figures the writer must echo. The same dict feeds prompts.writer_user."""
    score = state.get("score_report") or {}
    churn = state.get("churn_report") or {}
    plan = state.get("action_plan") or {}
    expected: dict[str, str] = {}
    if score.get("overall_nps") is not None:
        expected["overall NPS"] = f"{score['overall_nps']:+.1f}"
    with_nps = [m for m in score.get("monthly", []) if m.get("nps") is not None]
    if with_nps:
        expected["latest month NPS"] = f"{with_nps[-1]['nps']:+.1f}"
    if churn.get("total_at_risk_lakh") is not None:
        expected["total at risk (lakh)"] = f"{churn['total_at_risk_lakh']:.2f}"
    fixes = plan.get("fixes_by_nps") or []
    if fixes:
        expected["top fix NPS points"] = f"{fixes[0]['nps_points_gained']:+.1f}"
    return expected


def fact_check(brief: str, expected: dict[str, str]) -> FactCheckResult:
    """Verify each expected figure appears on a line carrying its label anchor, normalizing Unicode minus."""
    text = brief.replace("−", "-")  # the writer may use a Unicode minus
    lines = text.splitlines()
    failures: list[str] = []
    for label, value in expected.items():
        anchor = LABEL_ANCHORS.get(label, label.lower())
        labelled = [line for line in lines if anchor in line.lower()]
        if not any(value in _NUM.findall(line) for line in labelled):
            failures.append(f"{label}: expected {value}")
    return FactCheckResult(passed=not failures, failures=failures, checked=len(expected))


def route_after_fact_check(state: dict[str, Any]) -> Literal["retry", "ok"]:
    """Route back to report_writer while attempts remain; otherwise forward with caveat banner."""
    result = state.get("fact_check") or {}
    if result.get("passed"):
        return "ok"
    if int(state.get("writer_attempts", 0)) < config.MAX_WRITER_ATTEMPTS:
        return "retry"
    return "ok"
