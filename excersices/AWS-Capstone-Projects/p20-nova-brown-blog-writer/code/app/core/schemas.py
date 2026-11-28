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
    excerpt: str = ""  # filled only after the scrape step (Phase 6)


class TrustedSource(SearchHit):
    id: str  # S1, S2, ... assigned by Nova when merging rounds
    query: str = ""  # the Nova query that found it; research.md groups sources by this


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


class LinkSet(BaseModel):
    github: list[str] = Field(default_factory=list)
    youtube: list[str] = Field(default_factory=list)
    web: list[str] = Field(default_factory=list)
    local: list[str] = Field(default_factory=list)


class QueryPlan(BaseModel):
    query: str = Field(min_length=3, max_length=200)


class ReviewItem(BaseModel):
    profile: str  # which profile the comment relies on, for example "structure"
    location: str  # section and paragraph, for example "Introduction, second paragraph"
    comment: str  # one specific fix


class Review(BaseModel):
    reviews: list[ReviewItem] = Field(default_factory=list)

    @property
    def passed(self) -> bool:
        """An empty review list means the reviewer has nothing to say, so the loop stops early."""
        return not self.reviews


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


class MediaNote(BaseModel):
    """One GitHub or YouTube reference, read and turned into text (27 Nov pass). `error` is set when it failed."""

    url: str
    kind: Literal["github", "youtube"]
    text: str = ""
    error: str = ""
