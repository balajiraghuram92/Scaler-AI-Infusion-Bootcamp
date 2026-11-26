"""Human approval. Pauses with interrupt() only when needs_human_approval is true.

A refused answer (own review, wrong hash) is not raised. The node records the reason and routes back here, so the
graph pauses again and the next payload says why. Nothing above the interrupt writes anything: the only side
effect is the pause itself. Nodes re-run from the top on resume, so the payload is rebuilt from checkpointed state.
"""

from datetime import UTC, datetime

from langgraph.types import interrupt

from app.gate import decide, payload_hash_of
from app.graph.finish import assemble
from app.graph.state import ReviewState


def approval(state: ReviewState) -> dict:
    if not state.get("needs_human_approval"):
        return {}
    review = assemble(state, generated_at=datetime.now(UTC))  # generated_at is not hashed, so re-runs agree
    payload = {
        "kind": "approval",
        "review_id": review.review_id,
        "risk_level": review.risk_level,
        "stopped_reason": review.stopped_reason,
        "payload_hash": payload_hash_of(review),
        "refused": state.get("approval_error"),
        "review": review.model_dump(mode="json"),
    }
    answer = interrupt(payload)
    if not isinstance(answer, dict):
        return {"approval_error": "resume value must be an object with decision, reviewer_id and payload_hash"}
    try:
        decided = decide(
            review,
            reviewer_id=str(answer.get("reviewer_id") or ""),
            decision=str(answer.get("decision") or ""),
            payload_hash=str(answer.get("payload_hash") or ""),
        )
    except ValueError as exc:
        return {"approval_error": str(exc)}
    return {"approval_status": decided.approval_status, "reviewer_id": decided.reviewer_id, "approval_error": None}


def route_after_approval(state: ReviewState) -> str:
    return "approval" if state.get("approval_error") else "finish"
