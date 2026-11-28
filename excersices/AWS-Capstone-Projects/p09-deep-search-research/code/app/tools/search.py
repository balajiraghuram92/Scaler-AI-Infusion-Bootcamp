"""Search tool interface. Production uses langchain-tavily; tests use a stub with the same method."""
import os
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeout
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from typing import Any, Protocol, TypeVar

from app.config import tool_timeout_s_from_env
from app.schemas import SearchHit

T = TypeVar("T")


class SearchTool(Protocol):
    def search(self, query: str, max_results: int) -> list[SearchHit]: ...


def parse_date(value: Any) -> date | None:
    """Accepts ISO dates, ISO datetimes and RFC 2822 dates. Anything else means undated."""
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
        text = str(item.get("content") or "").strip()
        if not url.startswith(("http://", "https://")) or not text:
            continue  # a result without a usable URL or text cannot be cited
        hits.append(
            SearchHit(
                url=url,
                title=str(item.get("title") or ""),
                text=text,
                published=parse_date(item.get("published_date")),
            )
        )
    return hits


class ToolTimeoutError(TimeoutError):
    """A tool call did not answer within TOOL_TIMEOUT_S. The caller sees this type, not a silent empty result."""


def call_with_timeout(fn: Callable[[], T], timeout_s: float, label: str) -> T:
    """Run fn in a helper thread and wait at most timeout_s seconds.

    langchain-tavily sends its request with requests.post and no timeout, so the wait is enforced here.
    On timeout the helper thread is abandoned, not cancelled: its socket may stay open until the OS gives up.
    """
    executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="tool")
    future = executor.submit(fn)
    try:
        return future.result(timeout=timeout_s)
    except FuturesTimeout:
        raise ToolTimeoutError(
            f"{label} did not answer within {timeout_s:g}s (TOOL_TIMEOUT_S); the call was abandoned, not cancelled"
        ) from None
    finally:
        executor.shutdown(wait=False, cancel_futures=True)


class TavilySearchTool:
    """Production search through langchain-tavily. Fails fast when TAVILY_API_KEY is missing.
    Each search is capped at TOOL_TIMEOUT_S (default 20 seconds)."""

    def __init__(self) -> None:
        if not (os.getenv("TAVILY_API_KEY") or "").strip():
            raise ValueError("TAVILY_API_KEY is missing: set it in .env (see .env.example).")
        from langchain_tavily import TavilySearch  # lazy import: offline tests never need the package

        self._tool_cls = TavilySearch
        self.timeout_s = tool_timeout_s_from_env()  # a bad TOOL_TIMEOUT_S raises ValueError at start-up

    def search(self, query: str, max_results: int) -> list[SearchHit]:
        tool = self._tool_cls(max_results=max_results, topic="news")  # topic "news" returns published_date
        payload = call_with_timeout(lambda: tool.invoke({"query": query}), self.timeout_s, "Tavily search")
        return parse_results(payload)
