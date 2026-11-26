"""Graph state (TypedDict) and the dependencies injected into every node."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import TypedDict

from langchain_core.language_models import BaseChatModel

from app.config import Settings
from app.core.schemas import CitationReport, Review, TrustedSource
from app.core.tracing import NoopTracer, Tracer
from app.fetch import PageFetcher
from app.search.base import SearchClient


class BlogState(TypedDict, total=False):
    topic: str
    brief: str
    rounds_done: int              # Nova loop counter; the graph stops at NOVA_ROUNDS
    queries: list[str]
    sources: list[TrustedSource]  # deduplicated by URL, ids S1..Sn
    feedback: str                 # Brown's review issues, used by the next write
    draft: str
    review: Review
    edits: int                    # Brown's edit counter; the graph stops at MAX_EDITS
    citations: CitationReport
    status: str


@dataclass
class Deps:
    search: SearchClient
    llm: BaseChatModel
    settings: Settings
    style_guide: str
    tracer: Tracer = field(default_factory=NoopTracer)
    fetcher: PageFetcher | None = None
    today: date = field(default_factory=date.today)
