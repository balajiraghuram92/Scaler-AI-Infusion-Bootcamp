"""Offline web doubles. The search stub answers from fixtures/search_index.json; the fetch stub reads the fixture pages.
Each page file has front matter (url, domain, fetched, published) and a body. Every page is FICTIONAL."""
import json
from datetime import date
from pathlib import Path

from app.schemas import FetchedPage, SearchHit

FIXTURES = Path(__file__).parent / "fixtures"
PAGES_DIR = FIXTURES / "pages"


def parse_front_matter(text: str) -> tuple[dict[str, str], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("fixture page has no front matter")
    end = lines.index("---", 1)
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip()
    body = "\n".join(lines[end + 1 :]).strip() + "\n"
    return meta, body


def load_pages(directory: Path = PAGES_DIR) -> dict[str, FetchedPage]:
    pages: dict[str, FetchedPage] = {}
    for path in sorted(directory.glob("*.md")):
        meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
        page = FetchedPage(
            url=meta["url"],
            domain=meta["domain"],
            fetched=date.fromisoformat(meta["fetched"]),
            published=date.fromisoformat(meta["published"]),
            text=body,
        )
        pages[page.url] = page
    return pages


def load_search_index() -> dict[str, list[str]]:
    raw = json.loads((FIXTURES / "search_index.json").read_text(encoding="utf-8"))
    return {key: urls for key, urls in raw.items() if not key.startswith("_")}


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
            hits.append(SearchHit(url=url, published=self._pages[url].published))
        return hits


class StubFetchTool:
    """Returns the fixture page. overrides replaces the text of a URL, for the injection test. Records every URL."""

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
