"""Chunk store interface. Every method takes tenant_id and groups as required arguments with no
default, so no call can run unscoped. Implementations: InMemoryChunkStore (tests) and PgVectorChunkStore.
"""

from collections.abc import Sequence
from typing import Protocol

from app.schemas import Chunk, Hit


class ChunkStore(Protocol):
    def replace_document(
        self,
        tenant_id: str,
        doc_id: str,
        chunks: Sequence[Chunk],
        vectors: Sequence[list[float]],
        embedding_model: str,
    ) -> int:
        """Delete every chunk of doc_id in this tenant, then insert the new ones, in one transaction."""
        ...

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
