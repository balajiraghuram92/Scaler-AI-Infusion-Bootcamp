"""pgvector-backed chunk store. Every query starts with WHERE tenant_id = :tenant and filters on
access groups, status, quarantine and embedding model.

The table and its schema are in pgvector_schema.py. The constructor refuses a different dimension, so a
model change fails fast instead of writing bad vectors. ChunkRow and create_schema are re-exported here
so older imports keep working.
"""

from collections.abc import Sequence

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, sessionmaker

from app.access import check_groups
from app.retrieval.acl import retrievable
from app.retrieval.pgvector_schema import VECTOR_DIM, ChunkRow, Base, create_schema, to_chunk  # noqa: F401
from app.schemas import Chunk, Hit
from app.tenant import check_tenant_id


class PgVectorChunkStore:
    def __init__(self, session_factory: sessionmaker[Session], dim: int) -> None:
        if dim != VECTOR_DIM:
            raise ValueError(f"store dimension {dim} does not match table dimension {VECTOR_DIM}")
        self._sessions = session_factory
        self._dim = dim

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
        # One transaction: the old chunks go and the new ones arrive together, or neither happens.
        with self._sessions() as session:
            session.execute(delete(ChunkRow).where(ChunkRow.tenant_id == tenant_id, ChunkRow.doc_id == doc_id))
            for chunk, vector in zip(chunks, vectors):
                session.add(
                    ChunkRow(
                        chunk_id=chunk.chunk_id,
                        tenant_id=tenant_id,
                        doc_id=chunk.doc_id,
                        title=chunk.title,
                        url=chunk.url,
                        heading_path=chunk.heading_path,
                        ordinal=chunk.ordinal,
                        text=chunk.text,
                        access=list(chunk.access),
                        status=chunk.status,
                        quarantined=chunk.quarantined,
                        embedding_model=embedding_model,
                        embedding=list(vector),
                    )
                )
            session.commit()
        return len(chunks)

    def delete_document(self, tenant_id: str, doc_id: str) -> int:
        check_tenant_id(tenant_id)
        with self._sessions() as session:
            result = session.execute(
                delete(ChunkRow).where(ChunkRow.tenant_id == tenant_id, ChunkRow.doc_id == doc_id)
            )
            session.commit()
        return int(result.rowcount or 0)

    def list_chunks(self, tenant_id: str, groups: frozenset[str], include_archived: bool = False) -> list[Chunk]:
        check_tenant_id(tenant_id)
        check_groups(groups)
        stmt = (
            select(ChunkRow)
            .where(
                ChunkRow.tenant_id == tenant_id,
                ChunkRow.access.overlap(sorted(groups)),
                ChunkRow.quarantined.is_(False),
            )
            .order_by(ChunkRow.doc_id, ChunkRow.ordinal)
        )
        if not include_archived:
            stmt = stmt.where(ChunkRow.status == "active")
        with self._sessions() as session:
            chunks = [to_chunk(row) for row in session.scalars(stmt).all()]
        return [chunk for chunk in chunks if retrievable(chunk, groups, include_archived)]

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
        distance = ChunkRow.embedding.cosine_distance(vector)
        stmt = (
            select(ChunkRow, distance)
            .where(
                ChunkRow.tenant_id == tenant_id,
                ChunkRow.access.overlap(sorted(groups)),
                ChunkRow.embedding_model == embedding_model,
                ChunkRow.quarantined.is_(False),
            )
            .order_by(distance)
            .limit(k)
        )
        if not include_archived:
            stmt = stmt.where(ChunkRow.status == "active")
        with self._sessions() as session:
            rows = session.execute(stmt).all()
        return [Hit(chunk=to_chunk(row), score=1.0 - float(dist)) for row, dist in rows]
