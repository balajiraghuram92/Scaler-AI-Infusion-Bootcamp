"""Pydantic v2 contracts for HTTP bodies and for the LLM's JSON output."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Level = Literal["beginner", "intermediate", "advanced"]


class ProgressIn(BaseModel):
    # extra="forbid": a learner_id in the body is rejected with 422. Identity is the header only.
    model_config = ConfigDict(extra="forbid")

    lesson_id: str = Field(min_length=1, max_length=64)
    event_type: Literal["started", "completed", "quiz_passed", "quiz_failed"]
    score: int | None = Field(default=None, ge=0, le=100)


class ProgressOut(BaseModel):
    event_id: str
    lesson_id: str
    event_type: str


class LessonOut(BaseModel):
    lesson_id: str
    level: str
    version: int
    title: str
    body_md: str


class NextLessonOut(BaseModel):
    lesson_id: str
    title: str
    level: str


class ReviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["approved", "rejected"]
    reason: str = Field(default="", max_length=500)


class ReviewOut(BaseModel):
    variant_id: int
    status: str
    changed: bool


class PendingReviewOut(BaseModel):
    variant_id: int
    lesson_id: str
    title: str
    level: str
    version: int
    body_md: str
    status: str = "pending_review"


class GeneratedLesson(BaseModel):
    """The only shape the LLM may return: JSON {"body_md": "..."}."""

    body_md: str = Field(min_length=40, max_length=8000)


class LessonSessionOut(BaseModel):
    lesson_session_id: str
    path: Literal["warm", "cold"]
    lesson_id: str
    title: str
    level: str


class QuizQuestionOut(BaseModel):
    """No answer field on purpose: the answer key stays on the server."""

    question_id: str
    prompt: str
    choices: list[str]


class AnswerIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer: str = Field(min_length=1, max_length=200)


class AnswerOut(BaseModel):
    question_id: str
    is_correct: bool
    feedback: str
    feedback_source: Literal["llm", "fallback"]
