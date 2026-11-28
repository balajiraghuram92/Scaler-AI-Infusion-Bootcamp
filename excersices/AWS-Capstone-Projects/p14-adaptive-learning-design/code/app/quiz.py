"""Server-side grading for lesson quizzes. The learner sees choices; the answer key never leaves the server.

Quiz items are only served for lessons with approved content, so a learner is never quizzed on text
a reviewer has not approved. Each graded answer writes one progress event (quiz_passed or quiz_failed).
"""

import asyncio
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import sessionmaker

from app import repository_learning as rl
from app.feedback import write_feedback
from app.grading import is_correct
from app.progress import record_progress
from app.schemas import ProgressIn


@dataclass(frozen=True)
class GradeResult:
    question_id: str
    is_correct: bool
    feedback: str
    feedback_source: str


async def grade_answer(
    sf: sessionmaker,
    gateway: Any,
    learner_id: str,
    lesson_id: str,
    question_id: str,
    answer: str,
) -> GradeResult | None:
    """Return None when the question does not belong to this lesson (the route maps that to 404)."""
    item = await asyncio.to_thread(rl.quiz_item, sf, question_id)
    if item is None or item.lesson_id != lesson_id:
        return None
    correct = is_correct(item.answer, answer)
    question_text = f"Question: {item.prompt}\nLearner answer: {answer}"
    feedback = await write_feedback(gateway, question_text, correct, item.answer)
    event = ProgressIn(
        lesson_id=lesson_id,
        event_type="quiz_passed" if correct else "quiz_failed",
        score=100 if correct else 0,
    )
    await asyncio.to_thread(record_progress, sf, learner_id, event)
    return GradeResult(question_id, correct, feedback.text, feedback.source)

