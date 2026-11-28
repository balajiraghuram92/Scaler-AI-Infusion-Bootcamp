"""Claims API: create, read and resume. Reads are scoped to the authenticated user_id. Resume needs the reviewer role."""

import hmac
import logging
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from langgraph.types import Command

from app.auth import get_current_user, require_reviewer
from app.domain.extract import ExtractionError
from app.domain.motor_route import approval_blocked_by_policy, override_needs_note
from app.graph.nodes_review import OwnerReviewError, PayloadMismatchError, PolicyFailedApprovalError
from app.schemas import ClaimDetail, ClaimIn, ClaimOut, ReviewerAction

router = APIRouter(prefix="/claims", tags=["claims"])
log = logging.getLogger(__name__)


def _config(claim_id: str, user_id: UUID) -> dict[str, Any]:
    """thread_id is the claim id; user_id comes from the authenticated request only."""
    return {"configurable": {"thread_id": claim_id, "user_id": str(user_id)}}


def _out(row: dict[str, Any], claim_id: str) -> ClaimOut:
    return ClaimOut(claim_id=claim_id, status=row["status"], decision=row["decision"], payable=row["payable"])


@router.post("", response_model=ClaimOut, status_code=201)
def create_claim(body: ClaimIn, request: Request, user_id: UUID = Depends(get_current_user)) -> ClaimOut:
    deps, graph, uid = request.app.state.deps, request.app.state.graph, str(user_id)
    claim_id = str(uuid4())
    claim = body.model_dump(mode="json")
    deps.repo.create(claim_id=claim_id, user_id=uid, claim=claim)
    try:
        result = graph.invoke({"claim_id": claim_id, "claim": claim}, _config(claim_id, user_id))
    except (ExtractionError, ValueError):
        log.warning("claim %s rejected during intake or extraction", claim_id)
        deps.repo.update(claim_id, uid, status="failed")
        raise HTTPException(status_code=422, detail="claim could not be processed") from None
    except Exception:
        log.exception("claim %s failed in the graph", claim_id)
        deps.repo.update(claim_id, uid, status="failed")
        raise HTTPException(status_code=503, detail="claim processing is temporarily unavailable") from None
    if "__interrupt__" in result:
        deps.repo.update(claim_id, uid, status="awaiting_review")
    return _out(deps.repo.get_for_user(claim_id, uid), claim_id)


@router.get("", response_model=list[ClaimOut])
def list_claims(request: Request, user_id: UUID = Depends(get_current_user)) -> list[ClaimOut]:
    """Only the caller's own claims. The query filters by user_id from the header, so another user's rows never appear."""
    deps = request.app.state.deps
    return [_out(row, row["claim_id"]) for row in deps.repo.list_for_user(str(user_id))]


@router.get("/{claim_id}", response_model=ClaimDetail)
def get_claim(claim_id: str, request: Request, user_id: UUID = Depends(get_current_user)) -> ClaimDetail:
    deps, graph = request.app.state.deps, request.app.state.graph
    row = deps.repo.get_for_user(claim_id, str(user_id))
    if row is None:  # 404 for another user's claim too, so ids cannot be probed
        raise HTTPException(status_code=404, detail="claim not found")
    values = graph.get_state(_config(claim_id, user_id)).values
    review = _review_view(values) if row["status"] == "awaiting_review" else None
    return ClaimDetail(
        **_out(row, claim_id).model_dump(), audit=values.get("audit", []), review=review, letter=values.get("letter")
    )


def _review_view(values: dict[str, Any]) -> dict[str, Any]:
    """The same fields the interrupt payload shows the reviewer, including the hash they must echo back."""
    verdict = values.get("verdict", {})
    return {
        "decision": values.get("decision"),
        "queue": values.get("queue"),
        "payable": values.get("payable"),
        "fraud_flags": values.get("fraud_flags", []),
        "clause_ids": verdict.get("clause_ids", []),
        "reason": verdict.get("reason", ""),
        "payload_hash": values.get("payload_hash"),
    }


@router.post("/{claim_id}/resume", response_model=ClaimOut)
def resume_claim(
    claim_id: str,
    body: ReviewerAction,
    request: Request,
    reviewer_id: UUID = Depends(require_reviewer),
) -> ClaimOut:
    """Only a reviewer who does not own the claim can resume it. The owner gets 403 even with the reviewer role."""
    deps, graph = request.app.state.deps, request.app.state.graph
    row = deps.repo.get_for_reviewer(claim_id)  # no owner filter: the reviewer role was checked first
    if row is None:
        raise HTTPException(status_code=404, detail="claim not found")
    owner = row["user_id"]
    if owner == str(reviewer_id):
        raise HTTPException(status_code=403, detail="the claim owner cannot review their own claim")
    config = _config(claim_id, reviewer_id)  # the audit names the reviewer as the actor
    pending = graph.get_state(config).values
    pending_hash = pending.get("payload_hash", "")
    if not pending_hash or not hmac.compare_digest(body.payload_hash, pending_hash):
        raise HTTPException(status_code=409, detail="payload hash does not match the decision shown")
    # Overriding the AI needs a written note. Checked before begin_resume, so a 400 leaves the claim awaiting review.
    # A missing AI recommendation is "" and never equals APPROVE or REJECT, so the note is then required.
    if override_needs_note(pending.get("ai_recommendation", ""), body.action, body.note):
        raise HTTPException(status_code=400, detail="a written note is required to override the AI recommendation")
    # Item 16: a claim that failed the policy check has no coverage and no amount, so it cannot be approved.
    if approval_blocked_by_policy(pending.get("policy_issues", []), body.action):
        raise HTTPException(status_code=400, detail="a claim that failed the policy check cannot be approved")
    if not deps.repo.begin_resume(claim_id, owner):  # atomic: a double click gets 409 here
        raise HTTPException(status_code=409, detail="claim is not waiting for review")
    try:
        graph.invoke(Command(resume=body.model_dump()), config)
    except OwnerReviewError:
        deps.repo.update(claim_id, owner, status="awaiting_review")
        raise HTTPException(status_code=403, detail="the claim owner cannot review their own claim") from None
    except PayloadMismatchError:
        deps.repo.update(claim_id, owner, status="awaiting_review")
        raise HTTPException(status_code=409, detail="payload hash does not match the decision shown") from None
    except PolicyFailedApprovalError:
        deps.repo.update(claim_id, owner, status="awaiting_review")
        raise HTTPException(status_code=400, detail="a claim that failed the policy check cannot be approved") from None
    except Exception:
        log.exception("resume failed for claim %s", claim_id)
        deps.repo.update(claim_id, owner, status="awaiting_review")  # the interrupt is still pending
        raise HTTPException(status_code=503, detail="resume is temporarily unavailable") from None
    return _out(deps.repo.get_for_user(claim_id, owner), claim_id)
