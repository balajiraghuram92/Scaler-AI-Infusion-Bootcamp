"""Lesson quizzes: choices without answers, and server-side grading. Only for lessons approved at the learner's level."""

import asyncio

from fastapi import APIRouter, Depends, HTTPException

from app import repository_learning as rl
from app.container import Container
from app.deps import CurrentLearner, get_container, get_current_learner
from app.domain import LessonNotFound
from app.quiz import grade_answer
from app.schemas import AnswerIn, AnswerOut, QuizQuestionOut

router = APIRouter(prefix="/lessons/{lesson_id}/quiz")


async def _require_approved(container: Container, lesson_id: str, level: str) -> None:
    try:
        version = await container.lesson_service.approved_version(lesson_id, level)
    except LessonNotFound as exc:
        raise HTTPException(status_code=404, detail="lesson not found") from exc
    if version is None:
        raise HTTPException(status_code=404, detail="lesson is not approved for your level yet")


@router.get("", response_model=list[QuizQuestionOut])
async def list_quiz(
    lesson_id: str,
    learner: CurrentLearner = Depends(get_current_learner),
    container: Container = Depends(get_container),
):
    await _require_approved(container, lesson_id, learner.level)
    items = await asyncio.to_thread(rl.quiz_for_lesson, container.session_factory, lesson_id, learner.level)
    return [QuizQuestionOut(question_id=i.question_id, prompt=i.prompt, choices=i.choices) for i in items]


@router.post("/{question_id}/answer", response_model=AnswerOut)
async def answer(
    lesson_id: str,
    question_id: str,
    body: AnswerIn,
    learner: CurrentLearner = Depends(get_current_learner),
    container: Container = Depends(get_container),
):
    await _require_approved(container, lesson_id, learner.level)
    result = await grade_answer(
        container.session_factory, container.gateway, learner.learner_id, lesson_id, question_id, body.answer
    )
    if result is None:
        raise HTTPException(status_code=404, detail="question not found for this lesson")
    return AnswerOut(
        question_id=result.question_id,
        is_correct=result.is_correct,
        feedback=result.feedback,
        feedback_source=result.feedback_source,
    )
