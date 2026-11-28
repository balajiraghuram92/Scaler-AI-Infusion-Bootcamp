"""Pydantic v2 contracts shared by ingestion, retrieval, answering and the API."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_serializer


Status = Literal["active", "archived"]


class SourceDoc(BaseModel):
    model_config = ConfigDict(frozen=True)

    tenant_id: str
    doc_id: str
    title: str
    url: str
    markdown: str
    access: list[str] = Field(default_factory=lambda: ["public"])
    status: Status = "active"


class Chunk(BaseModel):
    model_config = ConfigDict(frozen=True)

    chunk_id: str
    tenant_id: str
    doc_id: str
    title: str
    url: str
    heading_path: list[str]
    ordinal: int
    text: str
    access: list[str] = Field(default_factory=lambda: ["public"])
    status: Status = "active"
    # Set when the chunk held an instruction-like line at ingest. Kept for audit, never retrieved.
    quarantined: bool = False


class Hit(BaseModel):
    chunk: Chunk
    score: float


class Citation(BaseModel):
    source_label: str
    chunk_id: str
    doc_id: str
    title: str
    url: str


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    top_k: int = Field(default=3, ge=1, le=5)


class AnswerResult(BaseModel):
    trace_id: str
    answer: str
    grounded: bool
    citations: list[Citation]
    candidates: int
    injection_lines_stripped: int
    reranker_fallback: bool
    tokens_in: int
    tokens_out: int
    token_source: Literal["provider", "estimate", "none"]
    cost_usd: Decimal
    stage_ms: dict[str, float]
    # True when the answer came from the semantic cache: no LLM call, so tokens and cost are zero.
    cache_hit: bool = False

    @field_serializer("cost_usd")
    def _cost_as_string(self, value: Decimal) -> str:
        return str(value)
