"""Pydantic v2 contracts shared by tools, nodes, servers and tests."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class SearchHit(BaseModel):
    url: str
    title: str = ""
    snippet: str = ""
    published: date | None = None
    excerpt: str = ""  # filled only when page fetch is enabled


class TrustedSource(SearchHit):
    id: str  # S1, S2, ... assigned by Nova when merging rounds


class DroppedHit(BaseModel):
    url: str
    reason: str


class FilterResult(BaseModel):
    kept: list[SearchHit] = Field(default_factory=list)
    dropped: list[DroppedHit] = Field(default_factory=list)


class ResearchRoundResult(BaseModel):
    round_no: int
    query: str
    kept: list[SearchHit] = Field(default_factory=list)
    dropped: int = 0


class QueryPlan(BaseModel):
    query: str = Field(min_length=3, max_length=200)


class Review(BaseModel):
    passed: bool
    issues: list[str] = Field(default_factory=list)


class CitationReport(BaseModel):
    ok: bool
    uncited_paragraphs: list[int] = Field(default_factory=list)  # 1-based, body paragraphs only
    unknown_ids: list[str] = Field(default_factory=list)


class ArticleResult(BaseModel):
    status: Literal["passed", "needs_work", "citation_failed", "no_sources"]
    draft: str = ""
    edits: int = 0
    review: Review | None = None
    citations: CitationReport | None = None
    sources: list[TrustedSource] = Field(default_factory=list)
    rounds: int = 0
    queries: list[str] = Field(default_factory=list)
