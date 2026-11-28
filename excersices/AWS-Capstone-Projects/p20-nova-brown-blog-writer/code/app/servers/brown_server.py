"""Brown MCP server. Run with: python -m app.servers.brown_server

Thin wrappers over app/tools/. The model and profiles are built per call from the environment.
"""

from __future__ import annotations

from typing import Any

from langchain_core.runnables import Runnable
from mcp.server.fastmcp import FastMCP

from app.config import load_profiles, profiles_block, profiles_path
from app.core.llminfo import get_llm
from app.core.schemas import TrustedSource
from app.tools import writing
from app.tools.editing import edit_whole

mcp = FastMCP("brown-writer")


def _llm() -> Runnable:
    return get_llm(max_tokens=1600)


def _profiles() -> str:
    return profiles_block(load_profiles(profiles_path()))


@mcp.tool()
async def write_draft(
    brief: str, sources: list[dict[str, Any]], media: list[str] | None = None
) -> dict[str, str]:
    """Write a cited article draft from a brief, trusted sources and optional Mermaid blocks."""
    text = await writing.write_draft(
        brief,
        _profiles(),
        [TrustedSource.model_validate(s) for s in sources],
        _llm(),
        media=media or [],
    )
    return {"draft": text}


@mcp.tool()
async def review_draft(draft: str, sources: list[dict[str, Any]]) -> dict[str, Any]:
    """Review a draft against the profiles and the citation rule. Returns at most five located reviews."""
    review = await writing.review_draft(
        draft,
        _profiles(),
        [TrustedSource.model_validate(s) for s in sources],
        _llm(),
    )
    return review.model_dump(mode="json")


@mcp.tool()
async def edit_draft(draft: str, feedback: str) -> dict[str, str]:
    """Edit a whole draft to address review comments or human feedback."""
    return {"draft": await edit_whole(draft, feedback, _llm())}


@mcp.prompt()
def write_article_prompt(brief: str = "") -> str:
    """How to call write_draft, then review_draft, then edit_draft until the reviewer has nothing to say."""
    return (
        f"Brief: {brief}\n"
        "1. Call write_draft with the brief and the trusted sources from research.md.\n"
        "2. Call review_draft. If reviews is empty, stop.\n"
        "3. Otherwise call edit_draft with the reviews as feedback, then repeat step 2 up to the edit cap."
    )


@mcp.resource("resource://profiles/style")
def style_profiles() -> str:
    """The six writing profiles, as Brown reads them."""
    return _profiles()


if __name__ == "__main__":
    mcp.run(transport="stdio")
