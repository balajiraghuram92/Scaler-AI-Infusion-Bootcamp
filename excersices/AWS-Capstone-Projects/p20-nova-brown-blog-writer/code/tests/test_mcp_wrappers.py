"""Nova MCP wrappers return exactly what the plain tool functions return. Phase 2 tests, no transport.

Brown's wrappers are tested in test_mcp_brown.py (Phase 6), because app/servers/brown_server.py is a Phase 6 file.
"""

from __future__ import annotations

import asyncio
import inspect

from app.servers import nova_server
from app.tools import research as research_tools
from app.tools import trusted as trusted_tools
from tests.fakes import ALLOWLIST, TODAY, FakeSearch, load_hits, make_settings


def test_nova_registers_its_three_tools():
    names = {tool.name for tool in asyncio.run(nova_server.mcp.list_tools())}
    assert names == {"research_round", "trusted_source_filter", "extract_links"}


def test_nova_registers_the_workflow_prompt_and_the_config_resource():
    prompts = {prompt.name for prompt in asyncio.run(nova_server.mcp.list_prompts())}
    resources = {str(resource.uri) for resource in asyncio.run(nova_server.mcp.list_resources())}
    assert prompts == {"research_workflow"}
    assert resources == {"resource://config/app"}


def test_decorated_tools_stay_plain_functions():
    # FastMCP's @mcp.tool() returns the original function (ADR-005). If this fails, the wrappers
    # are no longer plain callables: have the tests call app/tools/ directly instead.
    assert inspect.iscoroutinefunction(nova_server.research_round)
    assert inspect.isfunction(nova_server.trusted_source_filter)
    assert inspect.isfunction(nova_server.extract_links)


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


def test_extract_links_wrapper_returns_the_four_groups():
    result = nova_server.extract_links("- [Talk](https://www.youtube.com/watch?v=abc123)")
    assert result == {"github": [], "youtube": ["https://www.youtube.com/watch?v=abc123"], "web": [], "local": []}
