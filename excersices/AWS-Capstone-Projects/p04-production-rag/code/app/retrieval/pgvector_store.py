"""pgvector-backed chunk store. Every query starts with WHERE tenant_id = :tenant.

The vector column dimension comes from RAG_EMBED_DIM at import time. The constructor refuses a
different dimension, so a model change fails fast instead of writing bad vectors.
"""

from collections.abc import Sequence

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, Engine, Integer, String, Text, select
from sqlalchemy import text as sql_text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.config import embed_dim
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
    doc_id: Mapped[str] = mapped_column(String(128), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    heading_path: Mapped[list] = mapped_column(JSON, nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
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
    )


def create_schema(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(sql_text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)


class PgVectorChunkStore:
    def __init__(self, session_factory: sessionmaker[Session], dim: int) -> None:
        if dim != _DIM:
            raise ValueError(f"store dimension {dim} does not match table dimension {_DIM}")
        self._sessions = session_factory
        self._dim = dim

    def upsert(self, tenant_id: str, chunks: Sequence[Chunk], vectors: Sequence[list[float]]) -> int:
        check_tenant_id(tenant_id)
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors differ in length")
        with self._sessions() as session:
            for chunk, vector in zip(chunks, vectors):
                if chunk.tenant_id != tenant_id:
                    raise ValueError("chunk tenant does not match the tenant being written")
                if len(vector) != self._dim:
                    raise ValueError(f"vector has {len(vector)} dims, store expects {self._dim}")
                session.merge(
                    ChunkRow(
                        chunk_id=chunk.chunk_id,
                        tenant_id=tenant_id,
                        doc_id=chunk.doc_id,
                        title=chunk.title,
                        url=chunk.url,
                        heading_path=chunk.heading_path,
                        ordinal=chunk.ordinal,
                        text=chunk.text,
                        embedding=list(vector),
                    )
                )
            session.commit()
        return len(chunks)

    def list_chunks(self, tenant_id: str) -> list[Chunk]:
        check_tenant_id(tenant_id)
        stmt = (
            select(ChunkRow)
            .where(ChunkRow.tenant_id == tenant_id)
            .order_by(ChunkRow.doc_id, ChunkRow.ordinal)
        )
        with self._sessions() as session:
            return [_to_chunk(row) for row in session.scalars(stmt).all()]

    def vector_search(self, tenant_id: str, vector: list[float], k: int) -> list[Hit]:
        check_tenant_id(tenant_id)
        distance = ChunkRow.embedding.cosine_distance(vector)
        stmt = (
            select(ChunkRow, distance)
            .where(ChunkRow.tenant_id == tenant_id)
            .order_by(distance)
            .limit(k)
        )
        with self._sessions() as session:
            rows = session.execute(stmt).all()
        return [Hit(chunk=_to_chunk(row), score=1.0 - float(dist)) for row, dist in rows]
