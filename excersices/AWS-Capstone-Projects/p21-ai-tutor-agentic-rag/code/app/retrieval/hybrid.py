"""Hybrid retrieval: keyword and vector candidates merged with Reciprocal Rank Fusion (k=60).

Reused from Trip Buddy (rag.py, eval_rag.py): the RRF formula and the k=60 constant.
New here: the coverage score that the grade node reads.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.retrieval.store import StoredChunk, TutorStore
from app.retrieval.text import coverage, query_terms

RRF_K = 60
POOL = 8    # candidates taken from each list before fusion
TOP_K = 4   # hits returned to the grade and answer nodes


class QueryEmbedder(Protocol):
    def embed_query(self, text: str) -> list[float]: ...


@dataclass(frozen=True)
class Hit:
    chunk_id: str
    source: str
    section: str
    text: str
    score: float     # RRF score
    coverage: float  # share of query terms present in the text


def rrf_fuse(lists: list[list[StoredChunk]], k: int = RRF_K) -> list[tuple[StoredChunk, float]]:
    """Sum 1/(k + rank) for each list a chunk appears in. Ties keep first-seen order."""
    scores: dict[str, float] = {}
    rows: dict[str, StoredChunk] = {}
    for candidates in lists:
        for rank, row in enumerate(candidates, start=1):
            scores[row.chunk_id] = scores.get(row.chunk_id, 0.0) + 1.0 / (k + rank)
            rows[row.chunk_id] = row
    ordered = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    return [(rows[chunk_id], score) for chunk_id, score in ordered]


def hybrid_search(
    query: str,
    *,
    user_id: str,
    store: TutorStore,
    embedder: QueryEmbedder,
    top_k: int = TOP_K,
    pool: int = POOL,
) -> list[Hit]:
    """Keyword and vector candidates for this user, fused and cut to top_k."""
    terms = query_terms(query)
    keyword = store.keyword_candidates(query, user_id, pool)
    vector = store.vector_candidates(embedder.embed_query(query), user_id, pool)
    fused = rrf_fuse([keyword, vector])[:top_k]
    return [
        Hit(
            chunk_id=row.chunk_id,
            source=row.source,
            section=row.section,
            text=row.text,
            score=score,
            coverage=coverage(terms, row.text),
        )
        for row, score in fused
    ]
