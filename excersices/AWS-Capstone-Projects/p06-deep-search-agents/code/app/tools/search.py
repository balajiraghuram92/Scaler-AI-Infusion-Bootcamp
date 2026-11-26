"""Search interface. Production uses langchain-tavily; tests use a stub with the same async method."""
import os
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from typing import Any, Protocol

from app.schemas import SearchHit


class SearchTool(Protocol):
    async def search(self, query: str, max_results: int) -> list[SearchHit]: ...


def parse_date(value: Any) -> date | None:
    """ISO dates, ISO datetimes and RFC 2822 dates. Anything else means undated."""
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


def parse_results(payload: dict[str, Any]) -> list[SearchHit]:
    hits: list[SearchHit] = []
    for item in payload.get("results") or []:
        url = str(item.get("url") or "").strip()
        if not url.startswith(("http://", "https://")):
            continue  # a result without a usable URL cannot be fetched or cited
        hits.append(
            SearchHit(
                url=url,
                title=str(item.get("title") or ""),
                published=parse_date(item.get("published_date")),
            )
        )
    return hits


class TavilySearchTool:
    """Production search through langchain-tavily. Fails fast when TAVILY_API_KEY is missing."""

    def __init__(self) -> None:
        if not (os.getenv("TAVILY_API_KEY") or "").strip():
            raise ValueError("TAVILY_API_KEY is missing: set it in .env (see .env.example).")
        from langchain_tavily import TavilySearch  # lazy import: offline tests never need the package

        self._tool_cls = TavilySearch

    async def search(self, query: str, max_results: int) -> list[SearchHit]:
        tool = self._tool_cls(max_results=max_results, topic="news")  # "news" returns published_date
        return parse_results(await tool.ainvoke({"query": query}))
