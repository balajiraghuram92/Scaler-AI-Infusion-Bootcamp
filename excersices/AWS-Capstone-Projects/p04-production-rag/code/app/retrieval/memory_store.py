"""In-memory chunk store for tests and local runs. Same contract as PgVectorChunkStore."""

import math
from collections import defaultdict
from collections.abc import Sequence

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
        self._rows: dict[str, dict[str, tuple[Chunk, list[float]]]] = defaultdict(dict)

    def upsert(self, tenant_id: str, chunks: Sequence[Chunk], vectors: Sequence[list[float]]) -> int:
        check_tenant_id(tenant_id)
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors differ in length")
        for chunk, vector in zip(chunks, vectors):
            if chunk.tenant_id != tenant_id:
                raise ValueError("chunk tenant does not match the tenant being written")
            if len(vector) != self._dim:
                raise ValueError(f"vector has {len(vector)} dims, store expects {self._dim}")
            self._rows[tenant_id][chunk.chunk_id] = (chunk, list(vector))
        return len(chunks)

    def list_chunks(self, tenant_id: str) -> list[Chunk]:
        check_tenant_id(tenant_id)
        rows = self._rows.get(tenant_id, {}).values()
        return sorted((chunk for chunk, _ in rows), key=lambda c: (c.doc_id, c.ordinal))

    def vector_search(self, tenant_id: str, vector: list[float], k: int) -> list[Hit]:
        check_tenant_id(tenant_id)
        rows = self._rows.get(tenant_id, {}).values()
        scored = [Hit(chunk=chunk, score=_cosine(vector, stored)) for chunk, stored in rows]
        scored.sort(key=lambda h: (-h.score, h.chunk.chunk_id))
        return scored[:k]
