"""Policy chunks, the PolicyStore Protocol, and an in-memory BM25 store.

Every search filters on user_id before ranking, so one user's clauses never change another user's scores or results.
In production a pgvector-backed store follows the same PolicyStore Protocol: it filters by user_id in SQL, then ranks.
"""

import math
import re
from collections import Counter
from collections.abc import Iterable
from typing import Protocol

from pydantic import BaseModel

_TOKEN = re.compile(r"[a-z0-9]+")
# Short on purpose. "not" and "no" stay in, because negation changes what a clause means.
_STOP = frozenset(
    {"a", "an", "the", "of", "to", "in", "on", "at", "by", "for", "with", "and", "or", "is", "are", "be", "it",
     "if", "my", "i", "do", "can", "how", "what", "does", "you", "your", "we", "our", "this", "that", "there"}
)
_SUFFIXES = ("ing", "ed", "es", "s")  # crude stemmer, applied to queries and clauses alike


class PolicyChunk(BaseModel):
    chunk_id: str  # "<doc_id>#<section index>", plus ".<piece>" when a long section is windowed
    user_id: str  # the owner; every search filters on it
    doc_id: str  # file stem, for example "data-protection"
    section: str  # heading path, for example "... > 3.2 Encryption in transit"; searched, never quoted
    text: str  # body text only, copied verbatim from the policy; quotes come from here


class PolicyStore(Protocol):
    def search(self, user_id: str, query: str, k: int) -> list[PolicyChunk]: ...


def _stem(token: str) -> str:
    for suffix in _SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= 4:
            return token[: -len(suffix)]
    return token


def tokenize(text: str) -> list[str]:
    return [_stem(t) for t in _TOKEN.findall(text.lower()) if t not in _STOP]


def rank_bm25(pool: list[PolicyChunk], query: str, k: int, k1: float = 1.5, b: float = 0.75) -> list[PolicyChunk]:
    """Okapi BM25 over pool only. Chunks with no matching term are dropped. Ties break on chunk_id."""
    terms = sorted(set(tokenize(query)))  # sorted: float sums run in the same order every time
    if not pool or not terms or k <= 0:
        return []
    docs = [Counter(tokenize(f"{c.section} {c.text}")) for c in pool]
    lengths = [sum(tf.values()) for tf in docs]
    avg_len = (sum(lengths) / len(lengths)) or 1.0
    doc_freq: Counter[str] = Counter()
    for tf in docs:
        doc_freq.update(tf.keys())
    n = len(pool)
    scored: list[tuple[float, PolicyChunk]] = []
    for chunk, tf, length in zip(pool, docs, lengths):
        norm = k1 * (1 - b + b * length / avg_len)
        score = 0.0
        for term in terms:
            freq = tf.get(term, 0)
            if freq:
                idf = math.log((n - doc_freq[term] + 0.5) / (doc_freq[term] + 0.5) + 1.0)
                score += idf * freq * (k1 + 1) / (freq + norm)
        if score > 0:
            scored.append((score, chunk))
    scored.sort(key=lambda pair: (-pair[0], pair[1].chunk_id))
    return [chunk for _, chunk in scored[:k]]


class InMemoryPolicyStore:
    """Dict-backed store for tests and the offline starter. Chunks are kept per user; a search never ranks another user's."""

    def __init__(self) -> None:
        self._by_user: dict[str, dict[str, PolicyChunk]] = {}

    def add(self, chunks: Iterable[PolicyChunk]) -> None:
        for chunk in chunks:
            if not chunk.user_id:
                raise ValueError("every policy chunk needs a user_id")
            self._by_user.setdefault(chunk.user_id, {})[chunk.chunk_id] = chunk  # same id again replaces the old chunk

    def search(self, user_id: str, query: str, k: int) -> list[PolicyChunk]:
        if not user_id:
            raise ValueError("user_id is required for a policy search")
        pool = list(self._by_user.get(user_id, {}).values())  # filter first: scores use this user's corpus only
        return rank_bm25(pool, query, k)
