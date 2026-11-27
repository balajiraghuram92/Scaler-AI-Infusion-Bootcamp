"""pgvector-backed chunk store. Every query starts with WHERE tenant_id = :tenant and filters on
access groups, status and embedding model.

The vector column dimension comes from RAG_EMBED_DIM at import time. The constructor refuses a
different dimension, so a model change fails fast instead of writing bad vectors.
"""

from collections.abc import Sequence

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, Boolean, Engine, Integer, String, Text, delete, select
from sqlalchemy import text as sql_text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.access import check_groups
from app.config import embed_dim
from app.retrieval.acl import retrievable
from app.schemas import Chunk, Hit
from app.tenant import check_tenant_id

_DIM = embed_dim()


class Base(DeclarativeBase):
    pass


class ChunkRow(Base):
    __tablename__ = "rag_chunks"

    # Composite key, as in InMemoryChunkStore: a write can only replace a row of its own tenant.
    tenant_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    chunk_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    doc_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    heading_path: Mapped[list] = mapped_column(JSON, nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    access: Mapped[list[str]] = mapped_column(ARRAY(String(32)), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    # Every vector records the model that made it. Search never mixes two models (ADR-001, DESIGN 7).
    embedding_model: Mapped[str] = mapped_column(String(128), nullable=False)
    # Chunk quarantine (DESIGN section 8): a quarantined row is kept for audit and never returned.
    quarantined: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(_DIM), nullable=False)


def _to_chunk(row: ChunkRow) -> Chunk:
    return Chunk(
        chunk_id=row.chunk_id,
        tenant_id=row.tenant_id,
        doc_id=row.doc_id,
        title=row.title,
        url=row.url,
        heading_path=list(row.heading_path),
        ordinal=row.ordinal,
        text=row.text,
        access=list(row.access),
        status=row.status,
        quarantined=row.quarantined,
    )


def create_schema(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(sql_text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)
    # create_all does not add columns to a table that already exists, so add the quarantine column here.
    with engine.begin() as conn:
        conn.execute(sql_text("ALTER TABLE rag_chunks ADD COLUMN IF NOT EXISTS quarantined BOOLEAN NOT NULL DEFAULT FALSE"))


class PgVectorChunkStore:
    def __init__(self, session_factory: sessionmaker[Session], dim: int) -> None:
        if dim != _DIM:
            raise ValueError(f"store dimension {dim} does not match table dimension {_DIM}")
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
            chunks = [_to_chunk(row) for row in session.scalars(stmt).all()]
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
        return [Hit(chunk=_to_chunk(row), score=1.0 - float(dist)) for row, dist in rows]
