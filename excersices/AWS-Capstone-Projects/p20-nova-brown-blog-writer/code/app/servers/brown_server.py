"""Brown MCP server. Run with: python -m app.servers.brown_server

Thin wrappers over app/tools/writing.py. The model and style guide are built per call from the environment.
"""

from __future__ import annotations

from typing import Any

from langchain_core.language_models import BaseChatModel
from mcp.server.fastmcp import FastMCP

from app.config import load_style_guide, style_guide_path
from app.core.llminfo import get_llm
from app.core.schemas import TrustedSource
from app.tools import writing

mcp = FastMCP("brown-writer")


def _llm() -> BaseChatModel:
    return get_llm(max_tokens=1600)


def _style_guide() -> str:
    return load_style_guide(style_guide_path())


@mcp.tool()
async def write_draft(brief: str, sources: list[dict[str, Any]], feedback: str = "") -> dict[str, str]:
    """Write a cited article draft from a brief and trusted sources."""
    text = await writing.write_draft(
        brief,
        _style_guide(),
        [TrustedSource.model_validate(s) for s in sources],
        _llm(),
        feedback=feedback,
    )
    return {"draft": text}


@mcp.tool()
async def review_draft(draft: str, sources: list[dict[str, Any]]) -> dict[str, Any]:
    """Review a draft against the style guide and the citation rule."""
    review = await writing.review_draft(
        draft,
        _style_guide(),
        [TrustedSource.model_validate(s) for s in sources],
        _llm(),
    )
    return review.model_dump(mode="json")


if __name__ == "__main__":
    mcp.run(transport="stdio")
