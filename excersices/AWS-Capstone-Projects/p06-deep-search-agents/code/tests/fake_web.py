"""Offline web doubles. The search stub answers from fixtures/search_index.json; the fetch stub reads the fixture pages.
Every page is FICTIONAL. Imports only the schemas, so it works in every phase."""
from datetime import date

from app.schemas import FetchedPage, SearchHit


class StubSearchTool:
    """Answers each query from the index, in index order, up to max_results. Records every query it receives."""

    def __init__(
        self,
        index: dict[str, list[str]],
        pages: dict[str, FetchedPage],
        fail_on: frozenset[str] = frozenset(),
    ) -> None:
        self._index = index
        self._pages = pages
        self._fail_on = fail_on
        self.calls: list[str] = []

    async def search(self, query: str, max_results: int) -> list[SearchHit]:
        self.calls.append(query)
        if query in self._fail_on:
            raise RuntimeError("simulated provider outage")
        hits: list[SearchHit] = []
        for url in self._index.get(query, [])[:max_results]:
            published = self._pages[url].published if url in self._pages else None
            hits.append(SearchHit(url=url, published=published))
        return hits


class StubFetchTool:
    """Returns the fixture page. overrides replaces the text of a URL, for the injection tests. Records every URL."""

    def __init__(self, pages: dict[str, FetchedPage], overrides: dict[str, str] | None = None) -> None:
        self._pages = pages
        self._overrides = overrides or {}
        self.calls: list[str] = []

    async def fetch(self, url: str, today: date) -> FetchedPage:
        self.calls.append(url)
        page = self._pages.get(url)
        if page is None:
            raise LookupError(f"no fixture page for {url}")
        return page.model_copy(update={"text": self._overrides.get(url, page.text)})
