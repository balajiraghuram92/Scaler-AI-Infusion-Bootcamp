"""Questionnaire drafts and the final review. The review is assembled from state. Nothing here calls a model."""

from datetime import UTC, datetime

from app.graph.state import ReviewState
from app.questionnaire.draft import draft_questionnaire
from app.schemas import Finding, QuestionnaireItem, Requirement, RiskReview, Vendor, VendorCheck


def _notes(state: ReviewState) -> list[str]:
    """Why research was skipped, and the exception type of each failed search. Not in the approval hash (ADR-002)."""
    notes = [state["route_reason"]] if state.get("route_reason") else []
    return notes + [f"search error: {name}" for name in state.get("research_errors", [])]


def assemble(state: ReviewState, *, generated_at: datetime) -> RiskReview:
    """Build the RiskReview from state. The approval payload hash reads only findings, checks and risk."""
    return RiskReview(
        review_id=state["review_id"],
        user_id=state["user_id"],
        vendor=Vendor.model_validate(state["vendor"]),
        findings=[Finding.model_validate(f) for f in state.get("findings", [])],
        checks=[VendorCheck.model_validate(c) for c in state.get("checks", [])],
        questionnaire=[QuestionnaireItem.model_validate(d) for d in state.get("drafts", [])],
        risk_level=state["risk"],
        needs_human_approval=state["needs_human_approval"],
        approval_status=state.get("approval_status", "pending"),
        reviewer_id=state.get("reviewer_id"),
        stopped_reason=state.get("stopped_reason"),
        notes=_notes(state),
        generated_at=generated_at,
    )


def questionnaire(state: ReviewState) -> dict:
    findings = [Finding.model_validate(f) for f in state.get("findings", [])]
    requirements = [Requirement.model_validate(r) for r in state["requirements"]]
    items = draft_questionnaire(findings, requirements)
    return {"drafts": [item.model_dump(mode="json") for item in items]}


def finish(state: ReviewState) -> dict:
    review = assemble(state, generated_at=datetime.now(UTC))
    return {"review": review.model_dump(mode="json")}
