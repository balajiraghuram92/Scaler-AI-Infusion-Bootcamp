"""Passages and the store interface. The graph sees this interface, never a database or a file."""

from collections.abc import Sequence
from typing import Protocol

from pydantic import BaseModel


class Passage(BaseModel):
    passage_id: str            # "p2-c1" = handbook page 2, paragraph 1; "w1" = first web result
    source: str                # handbook file name, or the URL for a web result
    text: str
    page: int | None = None    # None for web results


class ChunkStore(Protocol):
    def add(self, passages: Sequence[Passage]) -> int:
        """Store passages. Returns how many were added."""

    def search(self, query: str, k: int) -> list[Passage]:
        """Top k passages by term coverage. A passage with no shared term is never returned."""
