"""Hybrid candidate ranking for one question: the visible chunk set, vector search, BM25, then RRF.

RagService asks this class for the visible set once, so the cache key and the ranking read the same set.
No LLM call happens here.
"""

from app.obs import StageTimer
from app.retrieval.bm25 import Bm25Index
from app.retrieval.hybrid import fuse_hits
from app.retrieval.store import ChunkStore
from app.schemas import Chunk


class HybridRanker:
    def __init__(self, store: ChunkStore, embedding_model: str, candidate_k: int, rrf_k: int) -> None:
        self._store = store
        self._model = embedding_model
        self._candidate_k = candidate_k
        self._rrf_k = rrf_k

    def visible(
        self, tenant_id: str, groups: frozenset[str], include_archived: bool, timer: StageTimer
    ) -> list[Chunk]:
        with timer.stage("list_visible"):
            return self._store.list_chunks(tenant_id, groups, include_archived)

    def rank(
        self,
        tenant_id: str,
        question: str,
        vector: list[float],
        visible: list[Chunk],
        k: int,
        groups: frozenset[str],
        include_archived: bool,
        timer: StageTimer,
    ) -> list[Chunk]:
        depth = max(k, self._candidate_k)
        with timer.stage("retrieve_vector"):
            vector_hits = self._store.vector_search(tenant_id, vector, depth, groups, self._model, include_archived)
        with timer.stage("retrieve_keyword"):
            keyword_hits = Bm25Index(visible).search(question, depth)
        with timer.stage("fuse_rrf"):
            return fuse_hits(vector_hits, keyword_hits, limit=k, rrf_k=self._rrf_k)
