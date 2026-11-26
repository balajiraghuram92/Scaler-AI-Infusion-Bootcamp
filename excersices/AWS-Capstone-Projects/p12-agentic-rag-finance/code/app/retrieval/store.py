"""In-memory chunk store: BM25 for keywords, cosine for vectors. Tests and the CLI use it.
A pgvector store would implement the same ChunkStore methods."""

import math

from app.retrieval.bm25 import BM25Index, tokenize
from app.schemas import Chunk


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


def _top_k(hits: list[tuple[Chunk, float]], k: int) -> list[tuple[Chunk, float]]:
    # Ties are broken by chunk_id so the same question always gives the same order.
    return sorted(hits, key=lambda hit: (-hit[1], hit[0].chunk_id))[:k]


class InMemoryChunkStore:
    def __init__(self) -> None:
        self._chunks: list[Chunk] = []
        self._vectors: list[list[float]] = []
        self._index: BM25Index | None = None

    def add(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        if len(chunks) != len(vectors):
            raise ValueError("need exactly one vector per chunk")
        new_ids = [c.chunk_id for c in chunks]
        existing_ids = {c.chunk_id for c in self._chunks}
        if len(set(new_ids)) != len(new_ids) or existing_ids & set(new_ids):
            raise ValueError("duplicate chunk_id")
        existing_dims = {len(self._vectors[0])} if self._vectors else set()
        if len({len(v) for v in vectors} | existing_dims) > 1:
            raise ValueError("all vectors must share one dimension")
        self._chunks.extend(chunks)
        self._vectors.extend(vectors)
        self._index = BM25Index([tokenize(f"{c.title} {c.text}") for c in self._chunks])

    def _allowed(self, domains: set[str] | None) -> list[int]:
        if domains is not None and not domains:
            raise ValueError("empty domain filter; pass None to search every domain")
        return [i for i, c in enumerate(self._chunks) if domains is None or c.domain in domains]

    def keyword_search(
        self, query: str, k: int, domains: set[str] | None = None
    ) -> list[tuple[Chunk, float]]:
        if self._index is None:
            return []
        scores = self._index.scores(tokenize(query))
        hits = [(self._chunks[i], scores[i]) for i in self._allowed(domains) if scores[i] > 0]
        return _top_k(hits, k)

    def vector_search(
        self, query_vec: list[float], k: int, domains: set[str] | None = None
    ) -> list[tuple[Chunk, float]]:
        hits = [(self._chunks[i], _cosine(query_vec, self._vectors[i])) for i in self._allowed(domains)]
        return _top_k(hits, k)

    def domains(self) -> list[str]:
        return sorted({c.domain for c in self._chunks})
