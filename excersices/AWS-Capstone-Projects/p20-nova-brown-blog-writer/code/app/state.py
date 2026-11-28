"""Graph state (TypedDict) and the dependencies injected into every node."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import TypedDict

from langchain_core.runnables import Runnable

from app.config import Settings
from app.core.schemas import CitationReport, Review, TrustedSource
from app.core.tracing import NoopTracer, Tracer
from app.fetch import PageFetcher
from app.search.base import SearchClient
from app.tools.media import RepoReader, TranscriptReader


class BlogState(TypedDict, total=False):
    topic: str
    brief: str
    rounds_done: int              # Nova loop counter; the graph stops at NOVA_ROUNDS
    queries: list[str]
    sources: list[TrustedSource]  # deduplicated by URL, ids S1..Sn, excerpt filled by the scrape step
    research: str                 # the text of research.md
    media: list[str]              # Mermaid blocks made before writing
    feedback: str                 # Brown's review comments, used by the next edit
    draft: str
    review: Review
    edits: int                    # Brown's edit counter; the graph stops at settings.max_edits
    citations: CitationReport
    status: str


@dataclass
class Deps:
    search: SearchClient
    llm: Runnable                 # writer, reviewer, editor and diagrams
    planner_llm: Runnable         # Nova's query planner (a stronger model in the live config)
    settings: Settings
    style_guide: str              # the profiles block, built by app/config.py
    examples: list[str] = field(default_factory=list)
    tracer: Tracer = field(default_factory=NoopTracer)
    fetcher: PageFetcher | None = None  # None means the scrape step is skipped
    today: date = field(default_factory=date.today)
    article_dir: Path | None = None     # where research.md and article_NNN.md are written, and .nova/ lives
    repos: RepoReader | None = None     # GitHub reader (27 Nov pass); None skips GitHub links
    videos: TranscriptReader | None = None  # YouTube reader; None skips YouTube links
