"""Admin generation: a sync route for small batches, and async jobs (202 + polling) for big ones.

Admin routes use the reviewer allow-list (get_reviewer). That stands in for an admin token until
Entra ID roles exist (DESIGN section 8).
"""

import asyncio

from fastapi import APIRouter, Depends, HTTPException, Query

from app import repository_admin as ra
from app.container import Container
from app.cost_cap import DailyCapExceeded
from app.deps import get_container, get_reviewer
from app.domain import NothingToGenerate
from app.jobs import JobView
from app.schemas import PendingReviewOut
from app.schemas_admin import GenerateOut, JobIn, JobOut, SyncGenerateIn

router = APIRouter(prefix="/admin")


def _job_out(view: JobView) -> JobOut:
    done = view.status in ("COMPLETED", "PARTIAL")
    return JobOut(
        job_id=view.job_id,
        status=view.status,
        progress=view.progress,
        requested=view.requested,
        accepted=view.accepted,
        status_url=f"/admin/generation-jobs/{view.job_id}",
        results_url=f"/admin/generation-jobs/{view.job_id}/variants" if done else None,
    )


@router.post("/generation", response_model=GenerateOut)
async def generate_now(
    body: SyncGenerateIn,
    _reviewer: str = Depends(get_reviewer),
    container: Container = Depends(get_container),
):
    if body.count > container.settings.sync_generation_max:
        raise HTTPException(422, "too many for a sync call; use POST /admin/generation-jobs")
    lessons = await asyncio.to_thread(
        ra.lessons_needing_variant, container.session_factory, body.level, body.count
    )
    if not lessons:
        raise HTTPException(422, "every lesson already has an approved or pending variant at this level")
    variant_ids: list[int] = []
    try:
        for lesson_id in lessons:
            variant_ids.append(await container.generator.generate(lesson_id, body.level))
    except DailyCapExceeded as exc:
        raise HTTPException(503, "daily LLM cap reached") from exc
    except Exception as exc:
        raise HTTPException(503, f"generation failed after {len(variant_ids)} variants") from exc
    return GenerateOut(count_generated=len(variant_ids), variant_ids=variant_ids)


@router.post("/generation-jobs", status_code=202, response_model=JobOut)
async def start_job(
    body: JobIn,
    _reviewer: str = Depends(get_reviewer),
    container: Container = Depends(get_container),
):
    try:
        created = await container.jobs.create(body.level, body.count)
    except NothingToGenerate as exc:
        raise HTTPException(422, str(exc)) from exc
    view = await container.jobs.status(created.job_id)
    return _job_out(view)


@router.get("/generation-jobs/{job_id}", response_model=JobOut)
async def job_status(
    job_id: str,
    _reviewer: str = Depends(get_reviewer),
    container: Container = Depends(get_container),
):
    view = await container.jobs.status(job_id)
    if view is None:
        raise HTTPException(404, "job not found")
    return _job_out(view)


@router.get("/generation-jobs/{job_id}/variants", response_model=list[PendingReviewOut])
async def job_variants(
    job_id: str,
    limit: int = Query(50, ge=1, le=200),
    _reviewer: str = Depends(get_reviewer),
    container: Container = Depends(get_container),
):
    if await container.jobs.status(job_id) is None:
        raise HTTPException(404, "job not found")
    return await asyncio.to_thread(ra.pending_variants_for_job, container.session_factory, job_id, limit)
