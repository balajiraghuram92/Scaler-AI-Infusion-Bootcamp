"""Auditor in plain Python: every headline figure must appear in the brief, sign included."""

import re
from typing import Any, Literal

from app import config
from app.schemas import FactCheckResult

_NUM = re.compile(r"[+-]?\d+(?:\.\d+)?")


def expected_numbers(state: dict[str, Any]) -> dict[str, str]:
    """Figures as the writer must print them. The same strings go into the writer prompt."""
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
    text = brief.replace("−", "-")  # the writer may use a Unicode minus
    found = set(_NUM.findall(text))
    failures = [f"{label}: expected {value}" for label, value in expected.items() if value not in found]
    return FactCheckResult(passed=not failures, failures=failures, checked=len(expected))


def route_after_fact_check(state: dict[str, Any]) -> Literal["retry", "ok"]:
    result = state.get("fact_check") or {}
    if result.get("passed"):
        return "ok"
    if int(state.get("writer_attempts", 0)) < config.MAX_WRITER_ATTEMPTS:
        return "retry"
    return "ok"  # limit reached: the brief ships with a warning banner
