"""Brown MCP wrappers return what the plain functions return, and the server registers its tools. Offline. Phase 6."""

from __future__ import annotations

import asyncio
import inspect

from app.servers import brown_server
from app.tools import writing
from tests.fakes import DRAFT_CITED, REVIEW_FAIL, load_brief, scripted_llm, style_guide_text, trusted_sources


def test_brown_registers_its_tools_prompt_and_resource():
    tools = {tool.name for tool in asyncio.run(brown_server.mcp.list_tools())}
    prompts = {prompt.name for prompt in asyncio.run(brown_server.mcp.list_prompts())}
    resources = {str(item.uri) for item in asyncio.run(brown_server.mcp.list_resources())}
    assert tools == {"write_draft", "review_draft", "edit_draft"}
    assert prompts == {"write_article_prompt"}
    assert resources == {"resource://profiles/style"}


def test_decorated_brown_tools_stay_coroutines():
    assert inspect.iscoroutinefunction(brown_server.write_draft)
    assert inspect.iscoroutinefunction(brown_server.review_draft)


def test_write_draft_wrapper_matches_function(monkeypatch):
    monkeypatch.setattr(brown_server, "_llm", lambda: scripted_llm([DRAFT_CITED]))
    monkeypatch.setattr(brown_server, "_profiles", style_guide_text)
    sources = trusted_sources()

    via_wrapper = asyncio.run(
        brown_server.write_draft(brief=load_brief(), sources=[s.model_dump(mode="json") for s in sources])
    )
    direct = asyncio.run(
        writing.write_draft(load_brief(), style_guide_text(), sources, scripted_llm([DRAFT_CITED]))
    )

    assert via_wrapper == {"draft": direct}


def test_review_draft_wrapper_returns_located_reviews(monkeypatch):
    monkeypatch.setattr(brown_server, "_llm", lambda: scripted_llm([REVIEW_FAIL]))
    monkeypatch.setattr(brown_server, "_profiles", style_guide_text)
    sources = trusted_sources()

    via_wrapper = asyncio.run(
        brown_server.review_draft(draft=DRAFT_CITED, sources=[s.model_dump(mode="json") for s in sources])
    )
    direct = asyncio.run(
        writing.review_draft(DRAFT_CITED, style_guide_text(), sources, scripted_llm([REVIEW_FAIL]))
    )

    assert via_wrapper == direct.model_dump(mode="json")
    assert len(via_wrapper["reviews"]) == 1
    assert via_wrapper["reviews"][0]["location"] == "Paragraph 2"
