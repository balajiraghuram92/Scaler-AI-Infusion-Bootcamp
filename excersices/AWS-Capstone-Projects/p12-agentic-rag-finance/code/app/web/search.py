"""Web fallback for pattern 6. This is a plain REST call to a search API, not an LLM call, so httpx is allowed here.
Everything it returns is untrusted text and is labelled as such in the prompt."""

import os
from typing import Protocol

import httpx

from app.config import WEB_K
from app.schemas import Chunk

TAVILY_URL = "https://api.tavily.com/search"


class WebSearch(Protocol):
    def search(self, query: str, k: int = WEB_K) -> list[Chunk]: ...


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def parse_tavily_results(payload: object, k: int) -> list[Chunk]:
    """Read a Tavily search reply shaped as {"results": [{"title", "url", "content"}, ...]}.
    Missing or null fields become "". An item with no text is skipped, since there is nothing to cite.
    A reply that is not an object with a results list raises ValueError, so the caller abstains."""
    if not isinstance(payload, dict):
        raise ValueError("Tavily response is not a JSON object")
    results = payload.get("results")
    if not isinstance(results, list):
        raise ValueError("Tavily response has no results list")
    chunks: list[Chunk] = []
    for item in results:
        if len(chunks) == k:
            break
        if not isinstance(item, dict):
            continue
        text = _text(item.get("content"))
        if not text:
            continue
        chunks.append(
            Chunk(
                chunk_id=f"web:{len(chunks) + 1}",
                doc_id=f"web-{len(chunks) + 1}",  # stem-style id, same shape as a policy's doc_id
                title=_text(item.get("title")),
                domain="web",
                text=text,
                url=_text(item.get("url")),
            )
        )
    return chunks


class TavilyWebSearch:
    def __init__(self, api_key: str, client: httpx.Client | None = None) -> None:
        if not api_key:
            raise ValueError("TAVILY_API_KEY is missing; set it in .env (the name is in .env.example).")
        self._api_key = api_key
        self._client = client or httpx.Client(timeout=10.0)

    @classmethod
    def from_env(cls) -> "TavilyWebSearch":
        return cls((os.getenv("TAVILY_API_KEY") or "").strip())

    def search(self, query: str, k: int = WEB_K) -> list[Chunk]:
        response = self._client.post(
            TAVILY_URL,
            json={"query": query, "max_results": k},
            headers={"Authorization": f"Bearer {self._api_key}"},
        )
        response.raise_for_status()
        return parse_tavily_results(response.json(), k)
