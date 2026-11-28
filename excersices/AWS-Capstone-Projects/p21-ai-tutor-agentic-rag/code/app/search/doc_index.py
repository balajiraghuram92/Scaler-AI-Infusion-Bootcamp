"""Vector side of the docs search: the row shape, the DocIndex protocol, and an in-memory index.

The Postgres version (pg_docs.py) and this one follow the same rule: a source filter is
applied before the ranking, never to the top N afterwards.
"""

from dataclasses import dataclass, field
from typing import Protocol

from app.retrieval.store import cosine


@dataclass(frozen=True)
class IndexRow:
    chunk_id: str
    source: str
    title: str
    url: str
    heading: str
    text: str
    search_text: str
    embedding: list[float] = field(default_factory=list)


class DocIndex(Protocol):
    def upsert(self, rows: list[IndexRow]) -> None: ...

    def delete_missing(self, keep: set[str]) -> None: ...

    def dense(self, vector: list[float], sources: set[str], limit: int) -> list[IndexRow]: ...

    def all_rows(self) -> list[IndexRow]: ...


class MemoryDocIndex:
    """Dict-backed index for tests and for the offline pipeline check."""

    def __init__(self) -> None:
        self._rows: dict[str, IndexRow] = {}

    def upsert(self, rows: list[IndexRow]) -> None:
        for row in rows:
            self._rows[row.chunk_id] = row

    def delete_missing(self, keep: set[str]) -> None:
        for chunk_id in list(self._rows):
            if chunk_id not in keep:
                del self._rows[chunk_id]

    def dense(self, vector: list[float], sources: set[str], limit: int) -> list[IndexRow]:
        pool = [row for row in self._rows.values() if row.source in sources]  # filter first
        pool.sort(key=lambda row: cosine(vector, row.embedding), reverse=True)
        return pool[:limit]

    def all_rows(self) -> list[IndexRow]:
        return list(self._rows.values())
