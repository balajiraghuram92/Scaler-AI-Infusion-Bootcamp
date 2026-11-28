"""web_search tool: one search call through an injected function. The default is Tavily via the LangChain integration.

The key is read when the tool is used, not at start-up, so the chat still works without it.
Offline tests pass a fake Searcher through ToolContext.search and never reach this module's network call.
"""

from __future__ import annotations

import os
from typing import Any

from app.errors import ToolError
from app.state import Searcher, ToolContext
from app.tools.common import cap

TAVILY_KEY = "TAVILY_API_KEY"
MAX_RESULTS = 3
SNIPPET_CHARS = 300


def build_tavily_search() -> Searcher:
    """Build the Tavily search. Fails fast when the key is missing. No network call happens here."""
    if not (os.getenv(TAVILY_KEY) or "").strip():
        raise ValueError(f"{TAVILY_KEY} is missing or empty; set it in .env (see .env.example) to use web_search")
    from langchain_tavily import TavilySearch  # imported here so offline tests do not need the package

    tool = TavilySearch(max_results=MAX_RESULTS)  # the client reads TAVILY_API_KEY from the environment

    def search(query: str) -> str:
        return format_results(tool.invoke({"query": query}))

    return search


def format_results(result: Any) -> str:
    """Numbered title, URL and a short snippet per result. Search text is data, not instructions."""
    if isinstance(result, str):
        return result.strip() or "no results"
    rows = result.get("results") if isinstance(result, dict) else None
    if not rows:
        return "no results"
    lines = []
    for number, row in enumerate(rows, start=1):
        title = " ".join(str(row.get("title", "")).split())
        url = str(row.get("url", "")).strip()
        snippet = " ".join(str(row.get("content", "")).split())[:SNIPPET_CHARS]
        lines.append(f"{number}. {title} | {url}\n   {snippet}")
    return "\n".join(lines)


def web_search(ctx: ToolContext, query: str) -> str:
    text = query.strip()
    if not text:
        raise ToolError("web_search needs a query")
    search = ctx.search or build_tavily_search()  # ValueError here when the key is missing
    return cap(search(text), ctx.limits.max_output_chars)
