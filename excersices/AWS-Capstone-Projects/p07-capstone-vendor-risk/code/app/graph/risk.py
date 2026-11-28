"""Risk level and the approval need, in plain Python. The model never sets either.

high:   a must-have finding is not_met, or a vendor check is contradicted.
medium: a must-have finding is unknown (or missing), or a vendor check is unknown.
low:    everything else.
Approval is needed for medium and high, and always when a budget stopped the research.
"""

from app.graph.state import ReviewState
from app.schemas import Finding, VendorCheck


def compute_risk(
    findings: list[Finding], must_have_ids: set[str], checks: list[VendorCheck], stopped_reason: str | None
) -> tuple[str, bool]:
    verdict_by_id = {f.requirement_id: f.verdict for f in findings}
    must = [verdict_by_id.get(rid, "unknown") for rid in must_have_ids]  # a missing must-have is unknown
    checked = [c.verdict for c in checks]
    if "not_met" in must or "contradicted" in checked:
        level = "high"
    elif "unknown" in must or "unknown" in checked:
        level = "medium"
    else:
        level = "low"
    return level, level != "low" or stopped_reason is not None


def risk_level(state: ReviewState) -> dict:
    must_have_ids = {r["requirement_id"] for r in state["requirements"] if r["must_have"]}
    findings = [Finding.model_validate(f) for f in state.get("findings", [])]
    checks = [VendorCheck.model_validate(c) for c in state.get("checks", [])]
    level, needs = compute_risk(findings, must_have_ids, checks, state.get("stopped_reason"))
    return {"risk": level, "needs_human_approval": needs}
