"""Progress writes. Append-only; the learner comes from the X-User-Id header."""

import asyncio

from fastapi import APIRouter, Depends, HTTPException

from app.container import Container
from app.deps import CurrentLearner, get_container, get_current_learner
from app.domain import LessonNotFound
from app.progress import record_progress
from app.schemas import ProgressIn, ProgressOut

router = APIRouter()


@router.post("/progress", status_code=201, response_model=ProgressOut)
async def post_progress(
    body: ProgressIn,
    learner: CurrentLearner = Depends(get_current_learner),
    container: Container = Depends(get_container),
):
    try:
        return await asyncio.to_thread(record_progress, container.session_factory, learner.learner_id, body)
    except LessonNotFound as exc:
        raise HTTPException(status_code=404, detail="lesson not found") from exc
