"""Lesson reads (approved content only) and the next-lesson pointer for the learner."""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse

from app.container import Container
from app.deps import CurrentLearner, get_container, get_current_learner
from app.domain import LessonNotFound
from app.schemas import Level, LessonOut, NextLessonOut

router = APIRouter()


@router.get("/lessons/{lesson_id}", response_model=LessonOut)
async def get_lesson(
    lesson_id: str,
    level: Level,
    container: Container = Depends(get_container),
):
    try:
        result = await container.lesson_service.get_lesson(lesson_id, level)
    except LessonNotFound as exc:
        raise HTTPException(status_code=404, detail="lesson not found") from exc
    if result.state == "ready":
        return result.lesson
    status = 202 if result.state == "pending_review" else 503
    return JSONResponse(
        status_code=status,
        content={"state": result.state, "lesson_id": lesson_id, "level": level},
    )


@router.get("/me/next-lesson", response_model=NextLessonOut)
async def next_lesson(
    learner: CurrentLearner = Depends(get_current_learner),
    container: Container = Depends(get_container),
):
    nxt = await container.lesson_service.next_lesson(learner.learner_id, learner.level)
    if nxt is None:
        raise HTTPException(status_code=404, detail="no approved lesson available for your level yet")
    return nxt
