"""PostgreSQL + pgvector + TSVECTOR chunk store for doc_rag (no SQLite/Chroma/FAISS)."""

import re
from collections.abc import Sequence
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, Boolean, Computed, Engine, Integer, String, Text, delete, func, select
from sqlalchemy import text as sql_text
from sqlalchemy.dialects.postgresql import ARRAY, TSVECTOR
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from bots.doc_rag.retrieval import retrievable
from bots.doc_rag.schemas import Chunk, Hit
from bots.doc_rag.security import check_groups, check_tenant_id

EMBED_DIM = 768


class Base(DeclarativeBase):
    pass


class ChunkRow(Base):
    __tablename__ = "doc_rag_chunks"

    tenant_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    chunk_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    doc_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    heading_path: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    access: Mapped[list[str]] = mapped_column(ARRAY(String(32)), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    embedding_model: Mapped[str] = mapped_column(String(128), nullable=False)
    quarantined: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBED_DIM), nullable=False)
    tsv: Mapped[Any] = mapped_column(
        TSVECTOR,
        Computed("to_tsvector('english', text)", persisted=True),
    )


def to_chunk(row: ChunkRow) -> Chunk:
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
        status=row.status,  # type: ignore[arg-type]
        quarantined=row.quarantined,
    )


def create_schema(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(sql_text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)


def _or_query(query: str) -> str:
    words = re.findall(r"[a-z0-9]+", query.lower())
    return " | ".join(words) if words else "policy"


class PgVectorChunkStore:
    """Postgres + pgvector cosine + TSVECTOR full-text store with tenant/ACL filters."""

    def __init__(self, session_factory: sessionmaker[Session], dim: int = EMBED_DIM) -> None:
        if dim != EMBED_DIM:
            raise ValueError(f"store dimension {dim} does not match table dimension {EMBED_DIM}")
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

    def keyword_search(
        self,
        tenant_id: str,
        query: str,
        k: int,
        groups: frozenset[str],
        include_archived: bool = False,
    ) -> list[Hit]:
        check_tenant_id(tenant_id)
        check_groups(groups)
        ts_query = func.to_tsquery("english", _or_query(query))
        rank = func.ts_rank(ChunkRow.tsv, ts_query)
        stmt = (
            select(ChunkRow, rank)
            .where(
                ChunkRow.tenant_id == tenant_id,
                ChunkRow.access.overlap(sorted(groups)),
                ChunkRow.quarantined.is_(False),
                ChunkRow.tsv.op("@@")(ts_query),
            )
            .order_by(rank.desc())
            .limit(k)
        )
        if not include_archived:
            stmt = stmt.where(ChunkRow.status == "active")
        with self._sessions() as session:
            rows = session.execute(stmt).all()
        return [Hit(chunk=to_chunk(row), score=float(score)) for row, score in rows]
