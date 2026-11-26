"""Web search behind one interface. The graph calls it only on the fallback path, never the LLM.

Production uses TavilyWebSearch (tavily_search.py). Tests use a stub (tests/helpers.py).
"""

from typing import Protocol

from pydantic import BaseModel


class WebSearchError(Exception):
    """An adapter raises this when the search service fails. The graph treats it as no results."""


class WebResult(BaseModel):
    title: str
    url: str
    content: str


class WebSearch(Protocol):
    def search(self, query: str) -> list[WebResult]:
        """Return results for the query. Raise WebSearchError when the service fails."""
