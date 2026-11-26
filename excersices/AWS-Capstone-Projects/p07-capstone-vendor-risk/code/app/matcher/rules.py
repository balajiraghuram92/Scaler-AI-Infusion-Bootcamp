"""Rule matcher: control answers in, verdict out. Pure Python, no model.

answers maps a control keyword to "yes" or "no". A control with no answer is unknown, never met. Rule findings carry no
citations: a yes or no is a self-declared answer, so the questionnaire step asks for evidence.
"""

from typing import Literal

from app.schemas import Finding, Requirement


def match_requirement(requirement: Requirement, answers: dict[str, str]) -> Finding:
    if not requirement.controls:
        return _finding(requirement, "unknown", "No controls are listed, so nothing can be matched.")
    values = {control: answers.get(control, "").strip().lower() for control in requirement.controls}
    failed = sorted(c for c, v in values.items() if v == "no")
    if failed:
        return _finding(requirement, "not_met", f"Answered no: {', '.join(failed)}.")
    missing = sorted(c for c, v in values.items() if v != "yes")
    if missing:
        return _finding(requirement, "unknown", f"No yes/no answer for: {', '.join(missing)}.")
    return _finding(requirement, "met", f"All controls answered yes: {', '.join(sorted(values))}.")


def _finding(requirement: Requirement, verdict: Literal["met", "not_met", "unknown"], rationale: str) -> Finding:
    return Finding(requirement_id=requirement.requirement_id, verdict=verdict, rationale=rationale)
