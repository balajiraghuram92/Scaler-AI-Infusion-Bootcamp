"""PostgreSQL + pgvector implementation of TutorStore.

Every read carries the owner filter: `owner_id IS NULL OR owner_id = :user_id`.
Keyword terms are [a-z0-9]+ only (see text.py), so the tsquery string is safe to build.
"""

from sqlalchemy import Engine, text

from app.retrieval.store import StoredChunk
from app.retrieval.text import query_terms

_SELECT = "SELECT chunk_id, source, section, body, owner_id FROM tutor_chunks"
_VISIBLE = "(owner_id IS NULL OR owner_id = :user_id)"


def _vector_literal(vector: list[float]) -> str:
    return "[" + ",".join(repr(float(x)) for x in vector) + "]"


def _row(mapping) -> StoredChunk:
    return StoredChunk(
        chunk_id=mapping["chunk_id"],
        source=mapping["source"],
        section=mapping["section"],
        text=mapping["body"],
        owner_id=mapping["owner_id"],
        embedding=[],
    )


class PgVectorStore:
    def __init__(self, engine: Engine, dim: int) -> None:
        if dim <= 0:
            raise ValueError("embedding dimension must be positive")
        self._engine = engine
        self._dim = int(dim)

    def ensure_schema(self) -> None:
        statements = [
            "CREATE EXTENSION IF NOT EXISTS vector",
            f"""CREATE TABLE IF NOT EXISTS tutor_chunks (
                chunk_id TEXT PRIMARY KEY,
                owner_id TEXT NULL,
                source TEXT NOT NULL,
                section TEXT NOT NULL,
                body TEXT NOT NULL,
                embedding vector({self._dim}) NOT NULL,
                tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', body)) STORED
            )""",
            "CREATE INDEX IF NOT EXISTS tutor_chunks_owner_idx ON tutor_chunks (owner_id)",
            "CREATE INDEX IF NOT EXISTS tutor_chunks_tsv_idx ON tutor_chunks USING gin (tsv)",
        ]
        with self._engine.begin() as conn:
            for statement in statements:
                conn.execute(text(statement))

    def add(self, rows: list[StoredChunk]) -> None:
        if not rows:
            return
        sql = text(
            """
            INSERT INTO tutor_chunks (chunk_id, owner_id, source, section, body, embedding)
            VALUES (:chunk_id, :owner_id, :source, :section, :body, CAST(:embedding AS vector))
            ON CONFLICT (chunk_id) DO UPDATE SET
                owner_id = EXCLUDED.owner_id,
                source = EXCLUDED.source,
                section = EXCLUDED.section,
                body = EXCLUDED.body,
                embedding = EXCLUDED.embedding
            """
        )
        params = [
            {
                "chunk_id": row.chunk_id,
                "owner_id": row.owner_id,
                "source": row.source,
                "section": row.section,
                "body": row.text,
                "embedding": _vector_literal(row.embedding),
            }
            for row in rows
        ]
        with self._engine.begin() as conn:
            conn.execute(sql, params)

    def keyword_candidates(self, query: str, user_id: str, limit: int) -> list[StoredChunk]:
        terms = sorted(query_terms(query))
        if not terms:
            return []
        tsquery = " | ".join(terms)
        sql = text(
            f"""{_SELECT}
            WHERE {_VISIBLE} AND tsv @@ to_tsquery('english', :tsq)
            ORDER BY ts_rank(tsv, to_tsquery('english', :tsq)) DESC
            LIMIT :limit"""
        )
        with self._engine.connect() as conn:
            rows = conn.execute(sql, {"user_id": user_id, "tsq": tsquery, "limit": limit})
            return [_row(r._mapping) for r in rows]

    def vector_candidates(self, vector: list[float], user_id: str, limit: int) -> list[StoredChunk]:
        sql = text(
            f"""{_SELECT}
            WHERE {_VISIBLE}
            ORDER BY embedding <=> CAST(:vec AS vector)
            LIMIT :limit"""
        )
        params = {"user_id": user_id, "vec": _vector_literal(vector), "limit": limit}
        with self._engine.connect() as conn:
            rows = conn.execute(sql, params)
            return [_row(r._mapping) for r in rows]

    def owned_sections(self, user_id: str) -> list[tuple[str, str]]:
        sql = text(
            """SELECT DISTINCT source, section FROM tutor_chunks
            WHERE owner_id = :user_id ORDER BY source, section"""
        )
        with self._engine.connect() as conn:
            return [(r[0], r[1]) for r in conn.execute(sql, {"user_id": user_id})]
