"""Semantic cache for answers (course Module 12). A hit needs the same scope and a question vector at
or above the threshold (0.92 by default).

The scope is part of the key: tenant, access groups and index version. So an answer built from
employee-only pages is never served to a customer, and editing a document (new index version) makes
old answers unreachable. Keeping the threshold high matters: "cancel my order" and "cancel my
membership" are close but mean different things, so measure false hits before you raise the hit rate.
"""

import hashlib
import math
from collections.abc import Iterable
from dataclasses import dataclass

DEFAULT_THRESHOLD = 0.92
DEFAULT_MAX_PER_SCOPE = 500


@dataclass(frozen=True)
class CacheScope:
    tenant_id: str
    groups: frozenset[str]
    index_version: str


def index_version(chunk_ids: Iterable[str]) -> str:
    """A version that changes when any chunk is added, removed or changed."""
    return hashlib.sha256("\n".join(sorted(chunk_ids)).encode("utf-8")).hexdigest()[:16]


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


class SemanticCache:
    def __init__(self, threshold: float = DEFAULT_THRESHOLD, max_per_scope: int = DEFAULT_MAX_PER_SCOPE) -> None:
        if not 0.0 < threshold <= 1.0:
            raise ValueError("threshold must be in (0, 1]")
        if max_per_scope < 1:
            raise ValueError("max_per_scope must be at least 1")
        self._threshold = threshold
        self._max = max_per_scope
        self._entries: dict[CacheScope, list[tuple[list[float], str]]] = {}

    def get(self, scope: CacheScope, vector: list[float]) -> str | None:
        best_score = -1.0
        best_answer: str | None = None
        for stored, answer in self._entries.get(scope, []):
            score = _cosine(vector, stored)
            if score > best_score:
                best_score, best_answer = score, answer
        return best_answer if best_score >= self._threshold else None

    def put(self, scope: CacheScope, vector: list[float], answer: str) -> None:
        entries = self._entries.setdefault(scope, [])
        entries.append((list(vector), answer))
        if len(entries) > self._max:
            del entries[0]  # oldest first; the bound is per scope
