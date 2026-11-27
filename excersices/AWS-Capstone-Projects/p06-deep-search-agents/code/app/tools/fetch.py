"""Fetch interface. Production uses httpx.AsyncClient (plain REST, not an LLM call). The SSRF guard runs before the first
request and again on every request in a redirect chain (ADR-008). Tests use a stub with the same method."""
import re
from datetime import date
from typing import Protocol

import httpx

from app.schemas import FetchedPage
from app.security.ssrf import check_url
from app.sources.domains import TrustConfig

MAX_CHARS = 300_000
SCRIPT_RE = re.compile(r"(?is)<(script|style)\b.*?</\1>")
TAG_RE = re.compile(r"<[^>]+>")


def html_to_text(raw: str) -> str:
    """Drop scripts and styles, turn tags into line breaks, keep non-empty lines."""
    text = TAG_RE.sub("\n", SCRIPT_RE.sub(" ", raw))
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


class FetchTool(Protocol):
    async def fetch(self, url: str, today: date) -> FetchedPage: ...


async def _guard_request(request: httpx.Request) -> None:
    await check_url(str(request.url))


class HttpxFetchTool:
    """Fetches one page. The published date is not known here; the worker takes it from the search hit."""

    def __init__(self, trust: TrustConfig, timeout_s: float = 10.0) -> None:
        self._trust = trust
        self._timeout_s = timeout_s

    async def fetch(self, url: str, today: date) -> FetchedPage:
        await check_url(url)
        async with httpx.AsyncClient(
            timeout=self._timeout_s,
            follow_redirects=True,
            max_redirects=3,
            event_hooks={"request": [_guard_request]},
        ) as client:
            response = await client.get(url, headers={"User-Agent": "due-diligence-agent/0.2"})
            response.raise_for_status()
        raw = response.text[:MAX_CHARS]
        is_html = "html" in response.headers.get("content-type", "")
        return FetchedPage(
            url=url,
            domain=self._trust.domain_of(url),
            fetched=today,
            published=None,
            text=html_to_text(raw) if is_html else raw,
        )
