"""Search behind a small interface. Production uses langchain-tavily; tests use StubSearchClient.

No model is involved here. The search client only returns hits. Deciding what a hit proves is check.py's job.
"""

from __future__ import annotations

import os
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from typing import Any, Protocol

import httpx

from app.schemas import SearchHit

# Transient search failures: a timeout, a dropped connection, or an httpx transport error (Tavily runs on httpx).
SEARCH_TRANSIENT: tuple[type[BaseException], ...] = (TimeoutError, ConnectionError, httpx.TransportError)


class SearchClient(Protocol):
    """Anything with this method can run the vendor checks."""

    def search(self, query: str, max_results: int) -> list[SearchHit]: ...


class StubSearchClient:
    """Offline search. Returns the hits registered for an exact query string and records every call."""

    def __init__(self, hits_by_query: dict[str, list[SearchHit]]) -> None:
        self._hits = dict(hits_by_query)
        self.calls: list[str] = []

    def search(self, query: str, max_results: int) -> list[SearchHit]:
        self.calls.append(query)
        return list(self._hits.get(query, []))[:max_results]


def parse_date(value: object) -> date | None:
    """ISO dates, ISO datetimes and RFC 2822 dates. Anything else means undated (None)."""
    if not value:
        return None
    text = str(value).strip().replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(text).date()
    except ValueError:
        pass
    try:
        return parsedate_to_datetime(text).date()
    except (TypeError, ValueError):
        return None


def parse_results(payload: Any) -> list[SearchHit]:
    """Turn a Tavily-style reply into hits. Results without an http(s) URL are skipped: they cannot be cited."""
    if not isinstance(payload, dict):
        raise ValueError(f"unexpected search reply type: {type(payload).__name__}")
    hits: list[SearchHit] = []
    for item in payload.get("results") or []:
        url = str(item.get("url") or "").strip()
        if not url.startswith(("http://", "https://")):
            continue
        hits.append(
            SearchHit(
                url=url,
                title=str(item.get("title") or ""),
                published=parse_date(item.get("published_date")),
                text=str(item.get("content") or ""),
            )
        )
    return hits


class TavilySearchClient:
    """Production search through langchain-tavily. Fails fast when TAVILY_API_KEY is missing.

    Verify on first install: the reply shape (a dict with a "results" list whose items carry
    url, title, content and published_date) and the constructor arguments (max_results, topic)
    are assumed from the package docs. Nothing here has been run against the live service.
    """

    def __init__(self) -> None:
        if not (os.getenv("TAVILY_API_KEY") or "").strip():
            raise ValueError("TAVILY_API_KEY is missing: set it in .env (see .env.example).")
        from langchain_tavily import TavilySearch  # lazy import: offline tests never need the package

        self._tool_cls = TavilySearch

    def search(self, query: str, max_results: int) -> list[SearchHit]:
        # "news" topic: the reply carries published_date, which the freshness rule needs.
        tool = self._tool_cls(max_results=max_results, topic="news")  # Verify on first install
        return parse_results(tool.invoke({"query": query}))  # Verify on first install
