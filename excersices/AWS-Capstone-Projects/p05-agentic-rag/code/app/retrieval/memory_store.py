"""In-memory store for tests and the 3-page fixture. Ranks by term coverage, with no embeddings."""

from collections.abc import Sequence

from app.core.text import content_terms, coverage
from app.retrieval.store import Passage


class MemoryChunkStore:
    def __init__(self) -> None:
        self._passages: list[Passage] = []

    def add(self, passages: Sequence[Passage]) -> int:
        self._passages.extend(passages)
        return len(passages)

    def search(self, query: str, k: int) -> list[Passage]:
        if k < 1:
            raise ValueError("k must be at least 1")
        terms = content_terms(query)
        scored = []
        for index, passage in enumerate(self._passages):
            score = coverage(terms, passage.text)
            if score > 0:
                scored.append((-score, index, passage))  # best score first, then insertion order
        scored.sort(key=lambda row: (row[0], row[1]))
        return [passage for _, _, passage in scored[:k]]
