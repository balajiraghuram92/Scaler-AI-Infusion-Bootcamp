"""Pydantic v2 contracts for admin routes: generation (sync and async jobs) and review operations."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas import Level


class SyncGenerateIn(BaseModel):
    """Small batches only: the route rejects counts above SYNC_GENERATION_MAX (default 5)."""

    model_config = ConfigDict(extra="forbid")

    level: Level
    count: int = Field(ge=1, le=50)


class GenerateOut(BaseModel):
    count_generated: int
    status: str = "pending_review"
    variant_ids: list[int]


class JobIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    level: Level
    count: int = Field(ge=1, le=500)


class JobOut(BaseModel):
    job_id: str
    status: str  # PENDING | PROCESSING | COMPLETED | PARTIAL | FAILED
    progress: str
    requested: int
    accepted: int
    status_url: str
    results_url: str | None = None  # set once the job is COMPLETED or PARTIAL


class BatchReviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    variant_ids: list[int] = Field(min_length=1, max_length=100)
    decision: Literal["approved", "rejected"]
    reason: str = Field(default="", max_length=500)


class BatchReviewOut(BaseModel):
    updated: int
    unchanged: list[int]
    conflicts: list[int]
    missing: list[int]


class VariantEditIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    body_md: str = Field(min_length=40, max_length=8000)
    reason: str = Field(default="", max_length=500)


class VariantEditOut(BaseModel):
    variant_id: int
    superseded_id: int
    status: str


class VariantDetailOut(BaseModel):
    variant_id: int
    lesson_id: str
    title: str
    level: str
    version: int
    status: str
    body_md: str
