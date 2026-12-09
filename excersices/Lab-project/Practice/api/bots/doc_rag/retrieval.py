"""Hybrid retrieval primitives: ChunkStore protocol, ACL visibility, BM25, RRF fusion, and InMemoryChunkStore."""

import math
import re
from collections import Counter, defaultdict
from collections.abc import Sequence
from typing import Protocol

from bots.doc_rag.schemas import Chunk, Hit
from bots.doc_rag.security import check_groups, check_tenant_id

_TOKEN = re.compile(r"[a-z0-9]+")
_STOP = frozenset(
    {
        "a", "an", "the", "of", "to", "in", "on", "at", "by", "for", "with", "and", "or",
        "is", "are", "be", "it", "if", "my", "i", "do", "can", "how", "what", "does",
        "you", "your", "we", "our", "this", "that", "there",
    }
)


def tokenize(text: str) -> list[str]:
    return [token for token in _TOKEN.findall(text.lower()) if token not in _STOP]


def retrievable(chunk: Chunk, groups: frozenset[str], include_archived: bool = False) -> bool:
    """Fail-closed visibility rule: quarantined chunks never return; groups must intersect."""
    if chunk.quarantined:
        return False
    if not include_archived and chunk.status != "active":
        return False
    return bool(groups & set(chunk.access))


class ChunkStore(Protocol):
    def replace_document(
        self,
        tenant_id: str,
        doc_id: str,
        chunks: Sequence[Chunk],
        vectors: Sequence[list[float]],
        embedding_model: str,
    ) -> int: ...

    def delete_document(self, tenant_id: str, doc_id: str) -> int: ...

    def list_chunks(self, tenant_id: str, groups: frozenset[str], include_archived: bool = False) -> list[Chunk]: ...

    def vector_search(
        self,
        tenant_id: str,
        vector: list[float],
        k: int,
        groups: frozenset[str],
        embedding_model: str,
        include_archived: bool = False,
    ) -> list[Hit]: ...

    def keyword_search(
        self,
        tenant_id: str,
        query: str,
        k: int,
        groups: frozenset[str],
        include_archived: bool = False,
    ) -> list[Hit]: ...


class Bm25Index:
    """Pure-Python Okapi BM25 over visible chunks (used by InMemoryChunkStore for offline tests)."""

    def __init__(self, chunks: Sequence[Chunk], k1: float = 1.5, b: float = 0.75) -> None:
        self._chunks = list(chunks)
        self._k1 = k1
        self._b = b
        self._tf = [Counter(tokenize(chunk.text)) for chunk in self._chunks]
        self._length = [sum(tf.values()) for tf in self._tf]
        self._avg_length = sum(self._length) / len(self._length) if self._length else 0.0
        doc_freq: Counter[str] = Counter()
        for tf in self._tf:
            doc_freq.update(tf.keys())
        n = len(self._chunks)
        self._idf = {
            term: math.log((n - count + 0.5) / (count + 0.5) + 1.0) for term, count in doc_freq.items()
        }

    def search(self, query: str, k: int) -> list[Hit]:
        terms = set(tokenize(query))
        hits: list[Hit] = []
        for chunk, tf, length in zip(self._chunks, self._tf, self._length):
            score = 0.0
            norm = self._k1 * (1 - self._b + self._b * length / self._avg_length) if self._avg_length else self._k1
            for term in terms:
                freq = tf.get(term, 0)
                if freq:
                    score += self._idf[term] * freq * (self._k1 + 1) / (freq + norm)
            if score > 0:
                hits.append(Hit(chunk=chunk, score=score))
        hits.sort(key=lambda h: (-h.score, h.chunk.chunk_id))
        return hits[:k]


# PATCH-POINT SA1-b: Tune or implement Reciprocal Rank Fusion (RRF) scoring.
# Formula: score(item) = sum over rankings of 1 / (k + rank), 1-indexed, deduplicated per ranking.
# Deterministic tie-break on chunk_id keeps retrieval reproducible across runs.
def rrf_fuse(rankings: Sequence[Sequence[str]], k: int = 60) -> list[tuple[str, float]]:
    if k <= 0:
        raise ValueError("k must be positive")
    scores: dict[str, float] = {}
    for ranking in rankings:
        seen: set[str] = set()
        for rank, item in enumerate(ranking, start=1):
            if item in seen:
                continue
            seen.add(item)
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))


def fuse_hits(
    vector_hits: Sequence[Hit],
    keyword_hits: Sequence[Hit],
    limit: int,
    rrf_k: int = 60,
) -> list[Chunk]:
    rankings = [
        [hit.chunk.chunk_id for hit in vector_hits],
        [hit.chunk.chunk_id for hit in keyword_hits],
    ]
    by_id = {hit.chunk.chunk_id: hit.chunk for hit in [*vector_hits, *keyword_hits]}
    fused = rrf_fuse(rankings, k=rrf_k)
    return [by_id[chunk_id] for chunk_id, _ in fused[:limit]]


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    return dot / (norm_a * norm_b) if norm_a and norm_b else 0.0


class InMemoryChunkStore:
    """In-memory ChunkStore fake for offline unit tests (zero SQLite/Chroma/FAISS)."""

    def __init__(self, dim: int) -> None:
        self._dim = dim
        self._rows: dict[str, dict[str, tuple[Chunk, list[float], str]]] = defaultdict(dict)

    def replace_document(
        self,
        tenant_id: str,
        doc_id: str,
        chunks: Sequence[Chunk],
        vectors: Sequence[list[float]],
        embedding_model: str,
    ) -> int:
        check_tenant_id(tenant_id)
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors differ in length")
        for chunk, vector in zip(chunks, vectors):
            if chunk.tenant_id != tenant_id or chunk.doc_id != doc_id:
                raise ValueError("chunk does not belong to this tenant and document")
            if len(vector) != self._dim:
                raise ValueError(f"vector has {len(vector)} dims, store expects {self._dim}")
        rows = self._rows[tenant_id]
        for chunk_id in [cid for cid, (chunk, _, _) in rows.items() if chunk.doc_id == doc_id]:
            del rows[chunk_id]
        for chunk, vector in zip(chunks, vectors):
            rows[chunk.chunk_id] = (chunk, list(vector), embedding_model)
        return len(chunks)

    def delete_document(self, tenant_id: str, doc_id: str) -> int:
        check_tenant_id(tenant_id)
        rows = self._rows.get(tenant_id, {})
        doomed = [cid for cid, (chunk, _, _) in rows.items() if chunk.doc_id == doc_id]
        for chunk_id in doomed:
            del rows[chunk_id]
        return len(doomed)

    def list_chunks(self, tenant_id: str, groups: frozenset[str], include_archived: bool = False) -> list[Chunk]:
        check_tenant_id(tenant_id)
        check_groups(groups)
        rows = self._rows.get(tenant_id, {}).values()
        visible = [chunk for chunk, _, _ in rows if retrievable(chunk, groups, include_archived)]
        return sorted(visible, key=lambda c: (c.doc_id, c.ordinal))

    def vector_search(
        self,
        tenant_id: str,
        vector: list[float],
        k: int,
        groups: frozenset[str],
        embedding_model: str,
        include_archived: bool = False,
    ) -> list[Hit]:
        check_tenant_id(tenant_id)
        check_groups(groups)
        rows = self._rows.get(tenant_id, {}).values()
        scored = [
            Hit(chunk=chunk, score=_cosine(vector, stored))
            for chunk, stored, model in rows
            if model == embedding_model and retrievable(chunk, groups, include_archived)
        ]
        scored.sort(key=lambda h: (-h.score, h.chunk.chunk_id))
        return scored[:k]

    def keyword_search(
        self,
        tenant_id: str,
        query: str,
        k: int,
        groups: frozenset[str],
        include_archived: bool = False,
    ) -> list[Hit]:
        visible = self.list_chunks(tenant_id, groups, include_archived)
        return Bm25Index(visible).search(query, k)


class HybridRanker:
    """Runs vector search + keyword search under tenant/ACL filters and fuses via RRF."""

    def __init__(self, store: ChunkStore, embedding_model: str, candidate_k: int = 10, rrf_k: int = 60) -> None:
        self._store = store
        self._model = embedding_model
        self._candidate_k = candidate_k
        self._rrf_k = rrf_k

    def visible(
        self, tenant_id: str, groups: frozenset[str], include_archived: bool = False
    ) -> list[Chunk]:
        return self._store.list_chunks(tenant_id, groups, include_archived)

    def rank(
        self,
        tenant_id: str,
        question: str,
        vector: list[float],
        k: int,
        groups: frozenset[str],
        include_archived: bool = False,
    ) -> list[Chunk]:
        depth = max(k, self._candidate_k)
        vector_hits = self._store.vector_search(tenant_id, vector, depth, groups, self._model, include_archived)
        keyword_hits = self._store.keyword_search(tenant_id, question, depth, groups, include_archived)
        return fuse_hits(vector_hits, keyword_hits, limit=k, rrf_k=self._rrf_k)
