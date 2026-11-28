"""pgvector table definition for chunks, and the schema setup. The store class lives in pgvector_store.py.

The vector column dimension comes from RAG_EMBED_DIM at import time, so the table and the store agree.
create_schema adds columns that create_all cannot add to a table that already exists (the quarantine flag).
"""

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, Boolean, Engine, Integer, String, Text
from sqlalchemy import text as sql_text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.config import embed_dim
from app.schemas import Chunk

VECTOR_DIM = embed_dim()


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
    embedding: Mapped[list[float]] = mapped_column(Vector(VECTOR_DIM), nullable=False)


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
