"""SQLAlchemy 2.0 tables. Variants and review rows are immutable history; progress is append-only."""

from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.domain import utc_now


class Learner(Base):
    __tablename__ = "learners"

    learner_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(120))
    level: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Concept(Base):
    __tablename__ = "concepts"

    concept_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    position: Mapped[int] = mapped_column(Integer)


class Lesson(Base):
    __tablename__ = "lessons"

    lesson_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    concept_id: Mapped[str] = mapped_column(ForeignKey("concepts.concept_id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    objective: Mapped[str] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer, index=True)


class LessonVariant(Base):
    __tablename__ = "lesson_variants"
    __table_args__ = (
        UniqueConstraint("lesson_id", "level", "version", name="uq_variant_version"),
        Index("ix_variant_lookup", "lesson_id", "level", "status"),
    )

    variant_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lesson_id: Mapped[str] = mapped_column(ForeignKey("lessons.lesson_id"))
    level: Mapped[str] = mapped_column(String(16))
    version: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20))  # pending_review | approved | rejected
    body_md: Mapped[str] = mapped_column(Text)
    model_name: Mapped[str] = mapped_column(String(120))
    input_tokens: Mapped[int] = mapped_column(Integer)
    output_tokens: Mapped[int] = mapped_column(Integer)
    cost_paise: Mapped[int] = mapped_column(Integer)
    job_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)  # set by async jobs
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class ProgressEvent(Base):
    __tablename__ = "progress_events"
    __table_args__ = (Index("ix_progress_learner_type", "learner_id", "event_type"),)

    event_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    learner_id: Mapped[str] = mapped_column(ForeignKey("learners.learner_id"))
    lesson_id: Mapped[str] = mapped_column(ForeignKey("lessons.lesson_id"))
    event_type: Mapped[str] = mapped_column(String(20))
    score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class ReviewDecision(Base):
    __tablename__ = "review_decisions"

    decision_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    variant_id: Mapped[int] = mapped_column(ForeignKey("lesson_variants.variant_id"), index=True)
    reviewer_id: Mapped[str] = mapped_column(String(64))
    decision: Mapped[str] = mapped_column(String(20))  # approved | rejected
    reason: Mapped[str] = mapped_column(Text, default="")
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class LlmSpendDaily(Base):
    __tablename__ = "llm_spend_daily"

    spend_date: Mapped[date] = mapped_column(Date, primary_key=True)
    spent_paise: Mapped[int] = mapped_column(Integer, default=0)
    reserved_paise: Mapped[int] = mapped_column(Integer, default=0)


class QuizQuestion(Base):
    """Human-written quiz items with a server-side answer key. The answer never leaves the server."""

    __tablename__ = "quiz_questions"
    __table_args__ = (Index("ix_quiz_lesson_level", "lesson_id", "level"),)

    question_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    lesson_id: Mapped[str] = mapped_column(ForeignKey("lessons.lesson_id"))
    level: Mapped[str] = mapped_column(String(16))
    prompt: Mapped[str] = mapped_column(Text)
    choices_json: Mapped[str] = mapped_column(Text)  # JSON list of strings, shown to the learner
    answer: Mapped[str] = mapped_column(String(200))  # the answer key; server side only
