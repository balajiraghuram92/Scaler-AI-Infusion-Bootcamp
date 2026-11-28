"""web_search tool: dispatch routes to the injected search, bad queries and a missing key are handled, and the loop uses the result. Offline: a fake search, no Tavily call."""

from __future__ import annotations

from pathlib import Path

import pytest
from langchain_core.messages import HumanMessage

from app.agent import ChatSession
from app.config import DEFAULT_LIMITS
from app.errors import ActionError
from app.guards import Workspace
from app.prompts import SYSTEM_PROMPT
from app.schemas import WebSearchCall, parse_actions
from app.state import RunLog, ToolContext
from app.tools.dispatch import execute
from app.tools.search import format_results
from helpers import act, scripted


class FakeSearch:
    """Records each query and returns a fixed text. Stands in for the Tavily call."""

    def __init__(self, reply: str = "1. Pytest 9 | https://docs.example/pytest\n   Latest release.") -> None:
        self.reply = reply
        self.queries: list[str] = []

    def __call__(self, query: str) -> str:
        self.queries.append(query)
        return self.reply


def _ctx(workspace: Path, search=None) -> ToolContext:
    return ToolContext(ws=Workspace(workspace), log=RunLog(), limits=DEFAULT_LIMITS, search=search)


def _web_action(query: str):
    (action,) = parse_actions(act("web_search", query=query))
    assert isinstance(action, WebSearchCall)
    return action


def test_dispatch_routes_web_search_to_the_injected_search(workspace: Path) -> None:
    fake = FakeSearch()
    result = execute(_ctx(workspace, fake), _web_action("latest pytest release"))
    assert fake.queries == ["latest pytest release"]
    assert result == fake.reply


def test_the_query_is_stripped_before_the_search(workspace: Path) -> None:
    fake = FakeSearch()
    execute(_ctx(workspace, fake), _web_action("  latest pytest  "))
    assert fake.queries == ["latest pytest"]


def test_a_blank_query_is_a_tool_error_and_no_search_runs(workspace: Path) -> None:
    fake = FakeSearch()
    result = execute(_ctx(workspace, fake), _web_action("   "))
    assert result == "error: web_search needs a query"
    assert fake.queries == []


def test_a_long_search_result_is_cut_to_the_output_limit(workspace: Path) -> None:
    fake = FakeSearch(reply="x" * (DEFAULT_LIMITS.max_output_chars + 500))
    result = execute(_ctx(workspace, fake), _web_action("anything"))
    assert "[truncated at" in result
    assert len(result) < DEFAULT_LIMITS.max_output_chars + 100


def test_a_missing_tavily_key_raises_when_the_tool_is_used(workspace: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    with pytest.raises(ValueError, match="TAVILY_API_KEY"):
        execute(_ctx(workspace), _web_action("latest pytest"))


def test_a_blank_tavily_key_also_raises(workspace: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TAVILY_API_KEY", "   ")
    with pytest.raises(ValueError, match="TAVILY_API_KEY"):
        execute(_ctx(workspace), _web_action("latest pytest"))


def test_a_missing_key_does_not_break_other_tools(workspace: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    (action,) = parse_actions(act("list_files", path="."))
    assert "bill_splitter.py" in execute(_ctx(workspace), action)


def test_unknown_tool_names_are_still_refused() -> None:
    with pytest.raises(ActionError):
        parse_actions('{"tool": "web", "args": {"query": "x"}}')
    with pytest.raises(ActionError):
        parse_actions('{"tool": "web_search_v2", "args": {"query": "x"}}')


def test_web_search_needs_a_query_and_takes_no_extra_fields() -> None:
    with pytest.raises(ActionError):
        parse_actions('{"tool": "web_search", "args": {}}')
    with pytest.raises(ActionError):
        parse_actions('{"tool": "web_search", "args": {"query": "x", "domain": "example.com"}}')


def test_the_chat_loop_passes_the_search_result_back_to_the_model(workspace: Path) -> None:
    fake = FakeSearch()
    session = ChatSession(
        scripted(
            act("web_search", query="latest pytest release"),
            act("finish", summary="The latest is 9.", tests_passed=False),
        ),
        workspace,
        search=fake,
    )
    outcome = session.ask("What is the latest pytest?")
    observations = [m.content for m in session.messages if isinstance(m, HumanMessage) and "web_search:" in m.content]
    assert fake.queries == ["latest pytest release"]
    assert observations and "Pytest 9" in observations[0]
    assert outcome.stop_reason == "finished"


def test_format_results_numbers_each_result_and_squeezes_whitespace() -> None:
    text = format_results({"results": [
        {"title": "  Pytest   9 ", "url": "https://docs.example/pytest", "content": "a\nb"},
        {"title": "Changelog", "url": "https://log.example", "content": "c"},
    ]})
    assert text == "1. Pytest 9 | https://docs.example/pytest\n   a b\n2. Changelog | https://log.example\n   c"


def test_format_results_says_so_when_there_are_none() -> None:
    assert format_results({"results": []}) == "no results"
    assert format_results({}) == "no results"


def test_system_prompt_lists_web_search() -> None:
    assert "- web_search" in SYSTEM_PROMPT
