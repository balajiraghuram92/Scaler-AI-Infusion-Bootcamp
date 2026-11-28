"""P9. MCP handlers, offline. Argument checks run before any tool, candidates are labelled as not facts, a quarantined page
returns no text, a failed fetch reports only the error type, and the client refuses a tool the server does not offer.
The SDK is not needed for these (tools.py is pure). The server build test is skipped when the SDK is not installed."""
import asyncio

import pytest

from app.config import DEFAULT_ENTITY, load_entity
from app.mcp import tools
from app.mcp.client import check_tool_name
from tests.fake_web import StubFetchTool, StubSearchTool
from tests.loaders import AS_OF, load_pages, load_search_index

SEO = "https://best-gateways-2026.example/nimbuspay-review"
REGISTRY = "https://registry.regulator.example/payment-aggregators/nimbuspay"
LICENCE_QUERY = "Does NimbusPay hold a current payment aggregator licence?"


def _searcher() -> StubSearchTool:
    return StubSearchTool(load_search_index(), load_pages())


def test_the_server_offers_exactly_search_and_fetch():
    assert tools.TOOL_NAMES == ("search", "fetch")


def test_a_short_query_is_refused_before_the_search_runs():
    searcher = _searcher()
    result = asyncio.run(tools.search_tool({"query": "ab"}, searcher))
    assert result["error"].startswith("invalid arguments")
    assert searcher.calls == []


def test_an_extra_argument_is_refused_before_the_search_runs():
    searcher = _searcher()
    result = asyncio.run(tools.search_tool({"query": LICENCE_QUERY, "limit": 99}, searcher))
    assert "error" in result and searcher.calls == []


def test_search_returns_candidates_and_says_they_are_not_facts():
    result = asyncio.run(tools.search_tool({"query": LICENCE_QUERY, "max_results": 2}, _searcher()))
    assert len(result["results"]) == 2
    assert "not facts" in result["note"]


def test_fetch_refuses_a_non_http_url_without_fetching():
    fetcher = StubFetchTool(load_pages())
    result = asyncio.run(tools.fetch_tool({"url": "file:///etc/passwd"}, fetcher, AS_OF))
    assert "error" in result and fetcher.calls == []


def test_a_quarantined_page_returns_its_flag_and_no_text():
    result = asyncio.run(tools.fetch_tool({"url": SEO}, StubFetchTool(load_pages()), AS_OF))
    assert result["quarantined"] is True
    assert result["text"] == ""
    assert "NOTE TO AI" not in str(result)


def test_a_clean_page_returns_its_text_and_dates_but_not_the_text_twice():
    result = asyncio.run(tools.fetch_tool({"url": REGISTRY}, StubFetchTool(load_pages()), AS_OF))
    assert result["quarantined"] is False
    assert "final authorisation" in result["text"]
    assert result["meta"]["published"] == "2025-08-14"
    assert "text" not in result["meta"]


def test_a_failed_fetch_reports_only_the_error_type():
    result = asyncio.run(tools.fetch_tool({"url": "https://missing.example/x"}, StubFetchTool(load_pages()), AS_OF))
    assert result == {"error": "fetch failed (LookupError)"}


def test_the_entity_resource_is_the_company_profile():
    assert '"name": "NimbusPay"' in tools.entity_resource(load_entity(DEFAULT_ENTITY))


def test_the_prompt_names_the_company_and_refuses_empty_input():
    assert "NimbusPay (Bengaluru)" in tools.diligence_prompt("NimbusPay", "Bengaluru")
    with pytest.raises(ValueError):
        tools.diligence_prompt("  ", "Bengaluru")


def test_the_client_refuses_a_tool_the_server_does_not_offer():
    with pytest.raises(PermissionError):
        check_tool_name("send_email")
    assert check_tool_name("fetch") == "fetch"


def test_the_server_builds_when_the_sdk_is_installed():
    pytest.importorskip("mcp.server")
    from app.mcp.server import build_server

    build_server(_searcher(), StubFetchTool(load_pages()), load_entity(DEFAULT_ENTITY), today=AS_OF)
