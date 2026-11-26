"""Storage seam: the TutorStore protocol, and an in-memory store for offline tests.

Owner rule, in every implementation: a row is visible when owner_id is NULL (shared lesson)
or equals the caller's user_id. The SQL store (pg_store.py) applies the same rule in WHERE.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Protocol

from app.retrieval.text import query_terms, tokenize


@dataclass(frozen=True)
class StoredChunk:
    chunk_id: str
    source: str
    section: str
    text: str
    owner_id: str | None
    embedding: list[float] = field(default_factory=list)


class TutorStore(Protocol):
    def add(self, rows: list[StoredChunk]) -> None: ...

    def keyword_candidates(self, query: str, user_id: str, limit: int) -> list[StoredChunk]: ...

    def vector_candidates(self, vector: list[float], user_id: str, limit: int) -> list[StoredChunk]: ...

    def owned_sections(self, user_id: str) -> list[tuple[str, str]]: ...


def visible(row: StoredChunk, user_id: str) -> bool:
    return row.owner_id is None or row.owner_id == user_id


def cosine(a: list[float], b: list[float]) -> float:
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return sum(x * y for x, y in zip(a, b, strict=True)) / (norm_a * norm_b)


class MemoryStore:
    """Dict-backed store with the same owner rule as the SQL store. For tests only."""

    def __init__(self) -> None:
        self._rows: dict[str, StoredChunk] = {}

    def add(self, rows: list[StoredChunk]) -> None:
        for row in rows:
            self._rows[row.chunk_id] = row

    def _visible(self, user_id: str) -> list[StoredChunk]:
        return [row for row in self._rows.values() if visible(row, user_id)]

    def keyword_candidates(self, query: str, user_id: str, limit: int) -> list[StoredChunk]:
        terms = query_terms(query)
        if not terms:
            return []
        scored = [(len(terms & tokenize(row.text)), row) for row in self._visible(user_id)]
        scored = [pair for pair in scored if pair[0] > 0]
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [row for _, row in scored[:limit]]

    def vector_candidates(self, vector: list[float], user_id: str, limit: int) -> list[StoredChunk]:
        ranked = sorted(
            self._visible(user_id),
            key=lambda row: cosine(vector, row.embedding),
            reverse=True,
        )
        return ranked[:limit]

    def owned_sections(self, user_id: str) -> list[tuple[str, str]]:
        pairs = {(r.source, r.section) for r in self._rows.values() if r.owner_id == user_id}
        return sorted(pairs)
