"""Tavily adapter using langchain-tavily. Reads TAVILY_API_KEY from the environment (checked in factory.py)."""

from __future__ import annotations

import json
from datetime import date
from typing import Any

from langchain_tavily import TavilySearch

from app.core.schemas import SearchHit


def extract_results(payload: Any) -> list[dict[str, Any]]:
    """Accept the shapes langchain-tavily may return. Anything else fails loudly (see ADR-002)."""
    if isinstance(payload, str):
        payload = json.loads(payload)  # JSONDecodeError is a ValueError
    if isinstance(payload, dict) and isinstance(payload.get("results"), list):
        return payload["results"]
    if isinstance(payload, list):
        return payload
    raise ValueError(f"Unexpected Tavily result shape: {type(payload).__name__}")


def to_hit(item: dict[str, Any]) -> SearchHit:
    """One Tavily item as a SearchHit. A missing or empty published_date becomes None (DESIGN open question 6)."""
    raw_date = item.get("published_date") or None
    return SearchHit(
        url=str(item.get("url") or ""),
        title=str(item.get("title") or ""),
        snippet=str(item.get("content") or ""),
        published=date.fromisoformat(str(raw_date)[:10]) if raw_date else None,
    )


class TavilySearchClient:
    def __init__(self) -> None:
        self._tool = TavilySearch()

    async def search(self, query: str, max_results: int) -> list[SearchHit]:
        payload = await self._tool.ainvoke({"query": query, "max_results": max_results})
        return [to_hit(item) for item in extract_results(payload)]
