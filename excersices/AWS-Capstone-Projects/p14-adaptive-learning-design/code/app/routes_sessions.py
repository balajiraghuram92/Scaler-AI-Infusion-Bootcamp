"""Start a lesson session: warm path from the playlist, cold path as a fallback. Never calls the LLM."""

import asyncio

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from app import repository
from app.container import Container
from app.deps import CurrentLearner, get_container, get_current_learner
from app.schemas import LessonSessionOut

router = APIRouter(prefix="/me")


@router.post("/lesson-sessions", status_code=201, response_model=LessonSessionOut)
async def start_session(
    background: BackgroundTasks,
    learner: CurrentLearner = Depends(get_current_learner),
    container: Container = Depends(get_container),
):
    pick = await container.adaptive.pick_session(learner.learner_id, learner.level)
    if pick is None:
        raise HTTPException(status_code=404, detail="no approved lesson available for your level yet")
    if container.adaptive.needs_refill(learner.learner_id, learner.level):
        background.add_task(container.adaptive.refill_if_low, learner.learner_id, learner.level)
    brief = await asyncio.to_thread(repository.get_lesson_brief, container.session_factory, pick.lesson_id)
    return LessonSessionOut(
        lesson_session_id=pick.session_id,
        path=pick.path,
        lesson_id=pick.lesson_id,
        title=brief.title,
        level=learner.level,
    )
