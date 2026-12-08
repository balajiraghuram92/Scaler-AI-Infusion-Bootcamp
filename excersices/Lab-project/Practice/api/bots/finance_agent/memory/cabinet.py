"""Episodic cabinet (site 2.4): journal notes embedded with a LangChain Embeddings object and searched by meaning.

Every call takes user_id, and nothing reads across users. Recall ranks each note by similarity times retention
(decay.py), then strengthens the notes it returns. In memory only: pgvector (PostgreSQL) is the production swap,
and its reference code is not written because it needs live embeddings.
"""

import math
from dataclasses import dataclass

from langchain_core.embeddings import Embeddings

from bots.finance_agent.memory.decay import retention
from bots.finance_agent.memory.store import MAX_NOTES_PER_USER, require_user


@dataclass
class _Entry:
    note_id: str
    text: str
    vector: list[float]
    day: int
    recalls: int = 0


@dataclass(frozen=True)
class Recall:
    note_id: str
    text: str
    similarity: float
    retention: float
    score: float  # similarity times retention; a negative similarity ranks last


def cosine(a: list[float], b: list[float]) -> float:
    """Cosine similarity of two vectors. A zero vector scores 0.0 instead of dividing by zero."""
    if len(a) != len(b):
        raise ValueError("vectors must have the same length")
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / (norm_a * norm_b)


class EpisodicCabinet:
    def __init__(self, embeddings: Embeddings, max_notes: int = MAX_NOTES_PER_USER) -> None:
        if max_notes < 1:
            raise ValueError("max_notes must be at least 1")
        self._embeddings = embeddings
        self._max = max_notes
        self._entries: dict[str, list[_Entry]] = {}

    def put(self, user_id: str, note_id: str, text: str, day: int) -> None:
        """File one note under the user's id. The oldest notes are forgotten first, past the cap."""
        user = require_user(user_id)
        if not text.strip():
            raise ValueError("note text is empty")
        entries = self._entries.setdefault(user, [])
        if any(entry.note_id == note_id for entry in entries):
            raise ValueError(f"note id {note_id} already exists for this user")
        vector = self._embeddings.embed_documents([text])[0]
        entries.append(_Entry(note_id=note_id, text=text, vector=list(vector), day=day))
        entries.sort(key=lambda entry: entry.day)
        del entries[: -self._max]

    def query(self, user_id: str, text: str, today: int, k: int = 3) -> list[Recall]:
        """The k best notes for this question. Each returned note gets one more recall."""
        user = require_user(user_id)
        if k < 1:
            raise ValueError("k must be at least 1")
        entries = self._entries.get(user, [])
        if not entries:
            return []
        question = self._embeddings.embed_query(text)
        ranked = []
        for entry in entries:
            similarity = cosine(question, entry.vector)
            kept = retention(max(0, today - entry.day), entry.recalls)
            ranked.append((similarity * kept, entry, similarity, kept))
        ranked.sort(key=lambda row: row[0], reverse=True)
        results = []
        for score, entry, similarity, kept in ranked[:k]:
            entry.recalls += 1  # a recalled note is stronger next time
            results.append(Recall(entry.note_id, entry.text, round(similarity, 4), round(kept, 4), round(score, 4)))
        return results
