"""Tavily adapter: a list of result dicts and a dict with 'results' parse to the same WebResults.

A stub tool stands in for langchain-tavily, so no key, no package and no network are needed.
"""

import pytest

from app.tools.tavily_search import TavilyWebSearch, parse_tavily_rows
from app.tools.web_search import WebResult, WebSearchError

ROWS = [
    {
        "title": "Chess history (fictional)",
        "url": "https://example.test/chess-1998",
        "content": "Ada Vance won the 1998 championship.",
        "score": 0.91,
    },
    {"title": "No link", "url": "", "content": "dropped: no url"},
]
EXPECTED = [
    WebResult(
        title="Chess history (fictional)",
        url="https://example.test/chess-1998",
        content="Ada Vance won the 1998 championship.",
    )
]


class StubTavilyTool:
    """Returns a canned reply, or raises a canned error. Records every payload it was given."""

    def __init__(self, reply: object = None, error: Exception | None = None) -> None:
        self._reply = reply
        self._error = error
        self.payloads: list[dict] = []

    def invoke(self, payload: dict) -> object:
        self.payloads.append(payload)
        if self._error is not None:
            raise self._error
        return self._reply


def test_list_of_result_dicts_is_parsed_and_rows_without_a_url_are_dropped():
    tool = StubTavilyTool(reply=ROWS)

    assert TavilyWebSearch(tool=tool).search("1998 chess") == EXPECTED
    assert tool.payloads == [{"query": "1998 chess"}]


def test_dict_with_a_results_key_is_parsed_the_same_way():
    tool = StubTavilyTool(reply={"query": "1998 chess", "results": ROWS})

    assert TavilyWebSearch(tool=tool).search("1998 chess") == EXPECTED


def test_dict_without_results_means_no_results():
    tool = StubTavilyTool(reply={"query": "1998 chess"})

    assert TavilyWebSearch(tool=tool).search("1998 chess") == []


def test_parser_accepts_both_shapes_directly():
    assert parse_tavily_rows(ROWS) == EXPECTED
    assert parse_tavily_rows({"results": ROWS}) == EXPECTED


def test_unexpected_reply_shape_raises_web_search_error():
    with pytest.raises(WebSearchError, match="unexpected"):
        TavilyWebSearch(tool=StubTavilyTool(reply="just a string")).search("1998 chess")


def test_failed_tool_call_raises_web_search_error():
    tool = StubTavilyTool(error=RuntimeError("timeout"))

    with pytest.raises(WebSearchError, match="call failed"):
        TavilyWebSearch(tool=tool).search("1998 chess")


def test_missing_key_fails_fast_when_no_tool_is_injected(monkeypatch):
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)

    with pytest.raises(ValueError, match="TAVILY_API_KEY"):
        TavilyWebSearch()
