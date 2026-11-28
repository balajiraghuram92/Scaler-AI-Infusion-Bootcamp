"""Hybrid retrieval: BM25 and vector rankings fused with reciprocal rank fusion (RRF)."""

from langchain_core.embeddings import Embeddings

from app.config import CANDIDATE_POOL, RETRIEVAL_K, RRF_K
from app.retrieval.base import ChunkStore
from app.schemas import RetrievedChunk


def rrf_fuse(rankings: list[list[str]], k: int = RRF_K) -> dict[str, float]:
    """Each ranking adds 1 / (k + rank) for every item it lists. Rank starts at 0, so the top item adds 1 / k."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, item_id in enumerate(ranking):
            scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (k + rank)
    return scores


class HybridRetriever:
    def __init__(self, store: ChunkStore, embeddings: Embeddings, pool: int = CANDIDATE_POOL) -> None:
        self._store = store
        self._embeddings = embeddings
        self._pool = pool

    def domains(self) -> list[str]:
        return self._store.domains()

    def retrieve(
        self, query: str, k: int = RETRIEVAL_K, domains: set[str] | None = None
    ) -> list[RetrievedChunk]:
        if k < 1:
            raise ValueError("k must be at least 1")
        pool = max(self._pool, k)
        keyword_hits = self._store.keyword_search(query, pool, domains)
        vector_hits = self._store.vector_search(self._embeddings.embed_query(query), pool, domains)
        by_id = {chunk.chunk_id: chunk for chunk, _ in keyword_hits + vector_hits}
        fused = rrf_fuse(
            [
                [chunk.chunk_id for chunk, _ in keyword_hits],
                [chunk.chunk_id for chunk, _ in vector_hits],
            ]
        )
        ranked = sorted(fused.items(), key=lambda item: (-item[1], item[0]))[:k]
        return [RetrievedChunk(chunk=by_id[cid], score=score) for cid, score in ranked]
