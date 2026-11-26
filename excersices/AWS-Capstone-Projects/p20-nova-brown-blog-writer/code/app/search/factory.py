"""Build the search client from SEARCH_PROVIDER. Fails fast when the key is missing."""

from __future__ import annotations

import os

from app.search.base import SearchClient


def get_search_client() -> SearchClient:
    provider = (os.getenv("SEARCH_PROVIDER") or "tavily").strip().lower()
    if provider != "tavily":
        raise ValueError(f"Unknown SEARCH_PROVIDER '{provider}'. Supported: tavily.")
    if not (os.getenv("TAVILY_API_KEY") or "").strip():
        raise ValueError("TAVILY_API_KEY is missing. Set it in .env.")
    from app.search.tavily import TavilySearchClient  # import here so tests without the SDK still load base

    return TavilySearchClient()
