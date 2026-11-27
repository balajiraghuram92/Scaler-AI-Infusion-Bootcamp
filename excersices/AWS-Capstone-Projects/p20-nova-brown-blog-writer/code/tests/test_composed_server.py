"""The composed server exposes exactly the Nova and Brown names, plus one end-to-end prompt. Offline, no transport."""

from __future__ import annotations

import asyncio
import json

from app.servers import brown_server, composed_server, nova_server


def names(items) -> set[str]:
    return {str(item.name) for item in items}


def uris(items) -> set[str]:
    return {str(item.uri) for item in items}


def test_composed_tools_are_the_union_of_nova_and_brown():
    composed = names(asyncio.run(composed_server.mcp.list_tools()))
    expected = names(asyncio.run(nova_server.mcp.list_tools())) | names(asyncio.run(brown_server.mcp.list_tools()))
    assert composed == expected == {
        "extract_links", "research_round", "trusted_source_filter",
        "write_draft", "review_draft", "edit_draft",
    }


def test_composed_prompts_add_one_end_to_end_prompt():
    composed = names(asyncio.run(composed_server.mcp.list_prompts()))
    nova = names(asyncio.run(nova_server.mcp.list_prompts()))
    brown = names(asyncio.run(brown_server.mcp.list_prompts()))
    assert composed == nova | brown | {"full_article_workflow"}


def test_composed_resources_are_the_union_of_both_servers():
    composed = uris(asyncio.run(composed_server.mcp.list_resources()))
    expected = uris(asyncio.run(nova_server.mcp.list_resources())) | uris(asyncio.run(brown_server.mcp.list_resources()))
    assert composed == expected == {"resource://config/app", "resource://profiles/style"}


def test_a_nova_tool_runs_through_the_composed_server():
    result = asyncio.run(composed_server.mcp.call_tool(
        "extract_links", {"markdown": "- [Talk](https://www.youtube.com/watch?v=abc123DEF_-)"}))
    assert "abc123DEF_-" in json.dumps(result, default=str)


def test_end_to_end_prompt_orders_research_before_writing():
    text = composed_server.full_article_workflow("article_guideline.md")
    assert text.index("Part 1, research") < text.index("Part 2, writing")
    assert "research_round" in text and "write_draft" in text
