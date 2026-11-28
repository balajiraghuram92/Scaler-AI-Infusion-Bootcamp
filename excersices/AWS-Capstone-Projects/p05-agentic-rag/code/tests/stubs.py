"""Stub web search for offline tests (phase 5 onward). Records every query so a test can assert the fallback."""

import json

from app.tools.web_search import WebResult, WebSearchError
from tests.helpers import FIXTURES


class StubWebSearch:
    def __init__(self, results: list[WebResult] | None = None, fail: bool = False) -> None:
        self._results = list(results or [])
        self._fail = fail
        self.queries: list[str] = []

    def search(self, query: str) -> list[WebResult]:
        self.queries.append(query)
        if self._fail:
            raise WebSearchError("stub failure")
        return list(self._results)


def canned_web() -> list[WebResult]:
    rows = json.loads((FIXTURES / "web_results.json").read_text(encoding="utf-8"))
    return [WebResult(**row) for row in rows]
