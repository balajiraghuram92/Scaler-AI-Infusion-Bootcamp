"""Production web search through langchain-tavily. Imported lazily, so offline tests never need it.

The reply can come back as a list of result dicts or as a dict with a 'results' list. parse_tavily_rows
reads both. Tests pass a stub tool through the `tool` argument, so they need no key and no package.
"""

import os
from typing import Any

from app.tools.web_search import WebResult, WebSearchError


def parse_tavily_rows(raw: object) -> list[WebResult]:
    """Turn a Tavily reply into WebResults. Rows without a url are skipped. Any other shape raises."""
    rows = (raw.get("results") or []) if isinstance(raw, dict) else raw
    if not isinstance(rows, list):
        raise WebSearchError("unexpected web search result shape")
    return [
        WebResult(
            title=str(row.get("title") or ""),
            url=str(row["url"]),
            content=str(row.get("content") or ""),
        )
        for row in rows
        if isinstance(row, dict) and row.get("url")
    ]


def _build_tavily_tool(max_results: int) -> Any:
    if not (os.getenv("TAVILY_API_KEY") or "").strip():
        raise ValueError("Web search config incomplete: set TAVILY_API_KEY in .env")
    try:
        from langchain_tavily import TavilySearch
    except ImportError as exc:
        raise ImportError("Web search needs langchain-tavily (see requirements.txt)") from exc
    return TavilySearch(max_results=max_results)


class TavilyWebSearch:
    def __init__(self, max_results: int = 3, tool: Any | None = None) -> None:
        self._tool = tool if tool is not None else _build_tavily_tool(max_results)

    def search(self, query: str) -> list[WebResult]:
        try:
            raw = self._tool.invoke({"query": query})
        except Exception as exc:  # the vendor SDK raises several error types; all mean "no results"
            raise WebSearchError("web search call failed") from exc
        return parse_tavily_rows(raw)
