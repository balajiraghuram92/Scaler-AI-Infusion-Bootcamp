"""Human review endpoints. Only allow-listed reviewers (X-Reviewer-Id) may call them.

Route order matters: /pending and /batch are registered before /{variant_id}, so they are not read as ids.
"""

import asyncio

from fastapi import APIRouter, Depends, HTTPException, Query

from app import repository
from app.container import Container
from app.deps import get_container, get_reviewer
from app.domain import ReviewConflict
from app.repository_admin import variant_detail
from app.reviews import decide_many, decide_variant, edit_variant
from app.schemas import PendingReviewOut, ReviewIn, ReviewOut
from app.schemas_admin import BatchReviewIn, BatchReviewOut, VariantDetailOut, VariantEditIn, VariantEditOut

router = APIRouter(prefix="/reviews")


@router.get("/pending", response_model=list[PendingReviewOut])
async def list_pending(
    limit: int = Query(20, ge=1, le=100),
    _reviewer: str = Depends(get_reviewer),
    container: Container = Depends(get_container),
):
    return await asyncio.to_thread(repository.pending_variants, container.session_factory, limit)


@router.post("/batch", response_model=BatchReviewOut)
async def decide_batch(
    body: BatchReviewIn,
    reviewer: str = Depends(get_reviewer),
    container: Container = Depends(get_container),
):
    result = await asyncio.to_thread(
        decide_many, container.session_factory, body.variant_ids, reviewer, body.decision, body.reason
    )
    for changed in result.changed:
        container.lesson_service.invalidate(changed.lesson_id, changed.level)
    return BatchReviewOut(
        updated=len(result.changed),
        unchanged=result.unchanged,
        conflicts=result.conflicts,
        missing=result.missing,
    )


@router.get("/{variant_id}", response_model=VariantDetailOut)
async def get_variant(
    variant_id: int,
    _reviewer: str = Depends(get_reviewer),
    container: Container = Depends(get_container),
):
    found = await asyncio.to_thread(variant_detail, container.session_factory, variant_id)
    if found is None:
        raise HTTPException(status_code=404, detail="variant not found")
    return VariantDetailOut(
        variant_id=found.variant_id,
        lesson_id=found.lesson_id,
        title=found.title,
        level=found.level,
        version=found.version,
        status=found.status,
        body_md=found.body_md,
    )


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


@router.patch("/{variant_id}", response_model=VariantEditOut)
async def edit(
    variant_id: int,
    body: VariantEditIn,
    reviewer: str = Depends(get_reviewer),
    container: Container = Depends(get_container),
):
    try:
        result = await asyncio.to_thread(
            edit_variant, container.session_factory, variant_id, reviewer, body.body_md, body.reason
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="variant not found") from exc
    except ReviewConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return VariantEditOut(
        variant_id=result.new_variant_id, superseded_id=result.superseded_id, status="pending_review"
    )
