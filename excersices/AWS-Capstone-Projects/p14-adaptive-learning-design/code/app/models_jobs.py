"""Tables for async generation jobs. A job is split into batches; a batch is one queue message.

A job has no stored status column. Its status is derived from the batch rows, so there is no second
copy of the truth to drift out of step (see jobs.py, job_status).
"""

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.domain import utc_now


class GenerationJob(Base):
    __tablename__ = "generation_jobs"

    job_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    level: Mapped[str] = mapped_column(String(16))
    requested: Mapped[int] = mapped_column(Integer)  # what the admin asked for
    accepted: Mapped[int] = mapped_column(Integer)  # lessons actually queued (may be fewer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class GenerationBatch(Base):
    __tablename__ = "generation_batches"
    __table_args__ = (Index("ix_batch_job", "job_id"),)

    batch_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("generation_jobs.job_id"))
    lesson_ids: Mapped[str] = mapped_column(Text)  # comma-separated, at most JOB_BATCH_SIZE ids
    status: Mapped[str] = mapped_column(String(16))  # queued | running | done | dead
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[str] = mapped_column(Text, default="")
    # Epoch seconds, set by claim_batch (a float avoids SQLite's timezone loss). Only running rows are swept (leases.py).
    lease_expires_at: Mapped[float] = mapped_column(Float, default=0.0)
