"""Issue-intelligence RAG package (CA4)."""

from bots.issue_intel.rag.schemas import (
    Citation,
    CorpusRecord,
    IntelSynthesis,
    Scope,
    ScopedSynthesisSection,
    ScoredRecord,
    SourceKind,
    load_corpus,
)

__all__ = [
    "Citation",
    "CorpusRecord",
    "IntelSynthesis",
    "Scope",
    "ScopedSynthesisSection",
    "ScoredRecord",
    "SourceKind",
    "load_corpus",
]
