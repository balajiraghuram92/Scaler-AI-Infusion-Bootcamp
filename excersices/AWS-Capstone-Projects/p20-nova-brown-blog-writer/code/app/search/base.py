"""SearchClient protocol. Tools depend on this, never on a vendor SDK."""

from __future__ import annotations

from typing import Protocol

from app.core.schemas import SearchHit


class SearchClient(Protocol):
    async def search(self, query: str, max_results: int) -> list[SearchHit]: ...
