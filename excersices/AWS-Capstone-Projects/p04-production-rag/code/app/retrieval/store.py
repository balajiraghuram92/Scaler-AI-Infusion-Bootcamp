"""Chunk store interface. Every method takes tenant_id as a required argument with no default,
so no call can run unscoped. Implementations: InMemoryChunkStore (tests) and PgVectorChunkStore.
"""

from collections.abc import Sequence
from typing import Protocol

from app.schemas import Chunk, Hit


class ChunkStore(Protocol):
    def upsert(self, tenant_id: str, chunks: Sequence[Chunk], vectors: Sequence[list[float]]) -> int: ...

    def list_chunks(self, tenant_id: str) -> list[Chunk]: ...

    def vector_search(self, tenant_id: str, vector: list[float], k: int) -> list[Hit]: ...
