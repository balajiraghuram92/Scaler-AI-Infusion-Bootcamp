"""Optional page fetch. Plain REST to a non-LLM target, so httpx.AsyncClient is allowed (ADR-003).

Off by default (FETCH_ENABLED=false). Called only for hits that already passed the trusted filter.
"""

from __future__ import annotations

from typing import Protocol

import httpx


class PageFetcher(Protocol):
    async def fetch_text(self, url: str) -> str: ...


class HttpxPageFetcher:
    def __init__(self, timeout_s: float = 10.0, max_chars: int = 4000) -> None:
        self._client = httpx.AsyncClient(
            timeout=timeout_s,
            follow_redirects=False,
            headers={"User-Agent": "p20-blog-writer/0.1"},
        )
        self._max_chars = max_chars

    async def fetch_text(self, url: str) -> str:
        response = await self._client.get(url)
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        if "text/" not in content_type:
            raise ValueError(f"Not a text page ({content_type or 'no content-type'}): {url}")
        return response.text[: self._max_chars]

    async def aclose(self) -> None:
        await self._client.aclose()


async def close_fetcher(fetcher: object | None) -> None:
    """Close a fetcher that holds a connection pool (27 Nov pass). Fetchers without aclose are skipped.

    app/graph.py calls this in a finally block after every run, so the client closes even when a run fails.
    """
    close = getattr(fetcher, "aclose", None)
    if close is not None:
        await close()
