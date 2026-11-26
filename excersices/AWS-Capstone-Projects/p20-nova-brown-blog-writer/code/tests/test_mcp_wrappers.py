"""MCP wrappers return exactly what the plain tool functions return. Tests call the functions, no transport."""

from __future__ import annotations

import asyncio
import inspect

from app.servers import brown_server, nova_server
from app.tools import research as research_tools
from app.tools import trusted as trusted_tools
from app.tools import writing
from tests.fakes import (
    ALLOWLIST,
    DRAFT_CITED,
    REVIEW_FAIL,
    TODAY,
    FakeSearch,
    load_brief,
    load_hits,
    make_settings,
    scripted_llm,
    style_guide_text,
    trusted_sources,
)


def test_nova_registers_the_two_research_tools():
    names = {tool.name for tool in asyncio.run(nova_server.mcp.list_tools())}
    assert names == {"research_round", "trusted_source_filter"}


def test_brown_registers_the_two_writing_tools():
    names = {tool.name for tool in asyncio.run(brown_server.mcp.list_tools())}
    assert names == {"write_draft", "review_draft"}


def test_decorated_tools_stay_plain_functions():
    # FastMCP's @mcp.tool() returns the original function (ADR-005). If this fails, the wrappers
    # are no longer plain callables: have the tests call app/tools/ directly instead.
    assert inspect.iscoroutinefunction(nova_server.research_round)
    assert inspect.iscoroutinefunction(brown_server.write_draft)
    assert inspect.iscoroutinefunction(brown_server.review_draft)
    assert inspect.isfunction(nova_server.trusted_source_filter)


def test_research_round_wrapper_matches_function(monkeypatch):
    settings = make_settings()
    monkeypatch.setattr(nova_server, "_settings", lambda: settings)
    monkeypatch.setattr(nova_server, "_search", lambda: FakeSearch(load_hits()))

    via_wrapper = asyncio.run(
        nova_server.research_round(query="basin rainfall", round_no=1, max_results=10, today="2026-11-26")
    )
    direct = asyncio.run(
        research_tools.research_round(
            "basin rainfall",
            1,
            FakeSearch(load_hits()),
            allowlist=ALLOWLIST,
            max_age_days=365,
            today=TODAY,
            max_results=10,
        )
    )

    assert via_wrapper == direct.model_dump(mode="json")
    assert via_wrapper["dropped"] == 5


def test_trusted_source_filter_wrapper_matches_function(monkeypatch):
    monkeypatch.setattr(nova_server, "_settings", lambda: make_settings())
    hits_as_json = [hit.model_dump(mode="json") for hit in load_hits()]

    via_wrapper = nova_server.trusted_source_filter(hits=hits_as_json, today="2026-11-26")
    direct = trusted_tools.filter_trusted(load_hits(), ALLOWLIST, 365, TODAY)

    assert via_wrapper == direct.model_dump(mode="json")


def test_write_draft_wrapper_matches_function(monkeypatch):
    monkeypatch.setattr(brown_server, "_llm", lambda: scripted_llm([DRAFT_CITED]))
    monkeypatch.setattr(brown_server, "_style_guide", style_guide_text)
    sources = trusted_sources()

    via_wrapper = asyncio.run(
        brown_server.write_draft(
            brief=load_brief(), sources=[s.model_dump(mode="json") for s in sources]
        )
    )
    direct = asyncio.run(
        writing.write_draft(load_brief(), style_guide_text(), sources, scripted_llm([DRAFT_CITED]))
    )

    assert via_wrapper == {"draft": direct}


def test_review_draft_wrapper_matches_function(monkeypatch):
    monkeypatch.setattr(brown_server, "_llm", lambda: scripted_llm([REVIEW_FAIL]))
    monkeypatch.setattr(brown_server, "_style_guide", style_guide_text)
    sources = trusted_sources()

    via_wrapper = asyncio.run(
        brown_server.review_draft(
            draft=DRAFT_CITED, sources=[s.model_dump(mode="json") for s in sources]
        )
    )
    direct = asyncio.run(
        writing.review_draft(DRAFT_CITED, style_guide_text(), sources, scripted_llm([REVIEW_FAIL]))
    )

    assert via_wrapper == direct.model_dump(mode="json")
    assert via_wrapper["passed"] is False
