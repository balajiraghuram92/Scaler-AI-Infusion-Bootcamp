"""PostgreSQL + pgvector adapter for the DocIndex protocol (ADR-001).

Written, not run: it needs a live PostgreSQL with pgvector. The source filter is in the SQL
WHERE clause, so it runs before ORDER BY and LIMIT. Keyword search is not here: BM25 runs in
memory (search/bm25.py), so this table holds only vectors and display fields.
"""

from sqlalchemy import Engine, text

from app.search.doc_index import IndexRow

_COLUMNS = "chunk_id, source, title, url, heading, body, search_text"


def _vector_literal(vector: list[float]) -> str:
    return "[" + ",".join(repr(float(x)) for x in vector) + "]"


def _row(mapping) -> IndexRow:
    return IndexRow(
        chunk_id=mapping["chunk_id"],
        source=mapping["source"],
        title=mapping["title"],
        url=mapping["url"],
        heading=mapping["heading"],
        text=mapping["body"],
        search_text=mapping["search_text"],
        embedding=[],
    )


class PgDocIndex:
    def __init__(self, engine: Engine, dim: int) -> None:
        if dim <= 0:
            raise ValueError("embedding dimension must be positive")
        self._engine = engine
        self._dim = int(dim)

    def ensure_schema(self) -> None:
        statements = [
            "CREATE EXTENSION IF NOT EXISTS vector",
            f"""CREATE TABLE IF NOT EXISTS doc_chunks (
                chunk_id TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                title TEXT NOT NULL,
                url TEXT NOT NULL,
                heading TEXT NOT NULL,
                body TEXT NOT NULL,
                search_text TEXT NOT NULL,
                embedding vector({self._dim}) NOT NULL
            )""",
            "CREATE INDEX IF NOT EXISTS doc_chunks_source_idx ON doc_chunks (source)",
        ]
        with self._engine.begin() as conn:
            for statement in statements:
                conn.execute(text(statement))

    def upsert(self, rows: list[IndexRow]) -> None:
        if not rows:
            return
        sql = text(
            """
            INSERT INTO doc_chunks (chunk_id, source, title, url, heading, body, search_text, embedding)
            VALUES (:chunk_id, :source, :title, :url, :heading, :body, :search_text,
                    CAST(:embedding AS vector))
            ON CONFLICT (chunk_id) DO UPDATE SET
                source = EXCLUDED.source, title = EXCLUDED.title, url = EXCLUDED.url,
                heading = EXCLUDED.heading, body = EXCLUDED.body,
                search_text = EXCLUDED.search_text, embedding = EXCLUDED.embedding
            """
        )
        params = [
            {
                "chunk_id": row.chunk_id,
                "source": row.source,
                "title": row.title,
                "url": row.url,
                "heading": row.heading,
                "body": row.text,
                "search_text": row.search_text,
                "embedding": _vector_literal(row.embedding),
            }
            for row in rows
        ]
        with self._engine.begin() as conn:
            conn.execute(sql, params)

    def delete_missing(self, keep: set[str]) -> None:
        """Remove chunks of pages that no longer exist, so a rerun leaves no stale rows."""
        with self._engine.begin() as conn:
            if not keep:
                conn.execute(text("DELETE FROM doc_chunks"))
                return
            conn.execute(
                text("DELETE FROM doc_chunks WHERE NOT (chunk_id = ANY(:keep))"),
                {"keep": sorted(keep)},
            )

    def dense(self, vector: list[float], sources: set[str], limit: int) -> list[IndexRow]:
        if not sources:
            return []
        sql = text(
            f"""SELECT {_COLUMNS} FROM doc_chunks
            WHERE source = ANY(:sources)
            ORDER BY embedding <=> CAST(:vec AS vector)
            LIMIT :limit"""
        )
        params = {"sources": sorted(sources), "vec": _vector_literal(vector), "limit": limit}
        with self._engine.connect() as conn:
            return [_row(r._mapping) for r in conn.execute(sql, params)]

    def all_rows(self) -> list[IndexRow]:
        sql = text(f"SELECT {_COLUMNS} FROM doc_chunks ORDER BY chunk_id")
        with self._engine.connect() as conn:
            return [_row(r._mapping) for r in conn.execute(sql)]
