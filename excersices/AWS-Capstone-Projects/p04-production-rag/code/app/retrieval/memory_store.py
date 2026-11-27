"""In-memory chunk store for tests and local runs. Same contract as PgVectorChunkStore."""

import math
from collections import defaultdict
from collections.abc import Sequence

from app.access import check_groups
from app.retrieval.acl import retrievable
from app.schemas import Chunk, Hit
from app.tenant import check_tenant_id


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    return dot / (norm_a * norm_b) if norm_a and norm_b else 0.0


class InMemoryChunkStore:
    def __init__(self, dim: int) -> None:
        self._dim = dim
        # tenant -> chunk_id -> (chunk, vector, embedding_model)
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
        # Stale chunks of this document (for example after an edit) go; the new set replaces them.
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
        # Filter before scoring, as the SQL WHERE does, so hidden rows never compete for the top k.
        scored = [
            Hit(chunk=chunk, score=_cosine(vector, stored))
            for chunk, stored, model in rows
            if model == embedding_model and retrievable(chunk, groups, include_archived)
        ]
        scored.sort(key=lambda h: (-h.score, h.chunk.chunk_id))
        return scored[:k]
