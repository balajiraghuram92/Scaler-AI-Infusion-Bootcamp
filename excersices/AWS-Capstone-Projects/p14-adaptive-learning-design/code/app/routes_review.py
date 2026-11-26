"""Human review endpoints. Only allow-listed reviewers (X-Reviewer-Id) may call them."""

import asyncio

from fastapi import APIRouter, Depends, HTTPException, Query

from app import repository
from app.container import Container
from app.deps import get_container, get_reviewer
from app.domain import ReviewConflict
from app.reviews import decide_variant
from app.schemas import PendingReviewOut, ReviewIn, ReviewOut

router = APIRouter(prefix="/reviews")


@router.get("/pending", response_model=list[PendingReviewOut])
async def list_pending(
    limit: int = Query(20, ge=1, le=100),
    _reviewer: str = Depends(get_reviewer),
    container: Container = Depends(get_container),
):
    return await asyncio.to_thread(repository.pending_variants, container.session_factory, limit)


@router.post("/{variant_id}", response_model=ReviewOut)
async def decide(
    variant_id: int,
    body: ReviewIn,
    reviewer: str = Depends(get_reviewer),
    container: Container = Depends(get_container),
):
    try:
        result = await asyncio.to_thread(
            decide_variant, container.session_factory, variant_id, reviewer, body.decision, body.reason
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="variant not found") from exc
    except ReviewConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    container.lesson_service.invalidate(result.lesson_id, result.level)
    return ReviewOut(variant_id=result.variant_id, status=result.status, changed=result.changed)
