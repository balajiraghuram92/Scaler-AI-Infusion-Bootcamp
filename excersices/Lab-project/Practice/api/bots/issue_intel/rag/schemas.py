"""Pydantic schemas and corpus fixture loader for issue-intelligence RAG ([REAL] + [DESIGN])."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

Scope = Literal["public", "internal", "restricted"]
SourceKind = Literal["legacy_tracker", "jira", "zendesk", "slack", "git_commit", "docs"]

CORPUS_PATH = Path(__file__).resolve().parent.parent / "fixtures" / "corpus" / "records.json"


class CorpusRecord(BaseModel):
    """One synthetic issue-intelligence record across tracker, chat, git, or docs."""

    record_id: str
    source_kind: SourceKind
    title: str
    text: str
    scope: Scope = "internal"
    summary_only: bool = False
    links: list[str] = Field(default_factory=list)
    author: str = "engineer"
    is_bot_comment: bool = False
    sha: str | None = None


class ScoredRecord(BaseModel):
    """Search hit returned by vector or keyword search."""

    record: CorpusRecord
    score: float


class Citation(BaseModel):
    """Validated citation mapping a marker like `[ACME-123]` to a retrieved record."""

    marker: str
    record_id: str
    source_kind: SourceKind
    scope: Scope
    title: str


class ScopedSynthesisSection(BaseModel):
    """One scope-isolated synthesis block (prevents cross-scope leakage)."""

    scope: Scope
    summary: str
    citations: list[Citation] = Field(default_factory=list)
    record_ids: list[str] = Field(default_factory=list)


class IntelSynthesis(BaseModel):
    """Full synthesis split into per-scope sections."""

    question: str
    sections: list[ScopedSynthesisSection] = Field(default_factory=list)
    retrieved_ids: list[str] = Field(default_factory=list)
    stripped_injection_lines: int = 0


def load_corpus(path: Path | str = CORPUS_PATH) -> list[CorpusRecord]:
    """Load the synthetic issue-intelligence corpus JSON."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return [CorpusRecord.model_validate(row) for row in payload["records"]]
