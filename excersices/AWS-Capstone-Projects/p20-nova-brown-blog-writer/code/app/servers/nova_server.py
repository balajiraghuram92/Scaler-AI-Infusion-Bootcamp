"""Nova MCP server. Run with: python -m app.servers.nova_server

Each tool is a thin wrapper: it builds dependencies and calls the plain function in app/tools/.
FastMCP's @mcp.tool() returns the original function, so tests can call these wrappers directly.
"""

from __future__ import annotations

import json
from typing import Any

from mcp.server.fastmcp import FastMCP

from app.config import MAX_SCRAPES, NOVA_ROUNDS, RELEVANCE_MIN, Settings, load_settings
from app.core.schemas import SearchHit
from app.search.base import SearchClient
from app.search.factory import get_search_client
from app.tools import research as research_tools
from app.tools import trusted as trusted_tools
from app.tools.links import extract_links as extract_guideline_links

mcp = FastMCP("nova-research")


def _search() -> SearchClient:
    return get_search_client()


def _settings() -> Settings:
    return load_settings()


@mcp.tool()
def extract_links(markdown: str) -> dict[str, Any]:
    """Sort the links in a guideline into GitHub, YouTube, other web and local files. No LLM is used."""
    return extract_guideline_links(markdown).model_dump(mode="json")


@mcp.tool()
async def research_round(
    query: str,
    round_no: int,
    max_results: int = 5,
    today: str | None = None,
) -> dict[str, Any]:
    """Search once and keep only trusted, recent and relevant hits. Scraping is not done by this tool."""
    settings = _settings()
    result = await research_tools.research_round(
        query,
        round_no,
        _search(),
        allowlist=settings.allowlist,
        max_age_days=settings.max_source_age_days,
        today=trusted_tools.parse_day(today),
        max_results=max_results,
    )
    return result.model_dump(mode="json")


@mcp.tool()
def trusted_source_filter(hits: list[dict[str, Any]], today: str | None = None) -> dict[str, Any]:
    """Apply the domain allowlist, freshness window and injection check to search hits."""
    settings = _settings()
    parsed = [SearchHit.model_validate(hit) for hit in hits]
    result = trusted_tools.filter_trusted(
        parsed,
        settings.allowlist,
        settings.max_source_age_days,
        trusted_tools.parse_day(today),
    )
    return result.model_dump(mode="json")


@mcp.prompt()
def research_workflow(brief_path: str = "article_guideline.md") -> str:
    """The research steps in order. The client loads this, then calls the tools one at a time."""
    return (
        f"1. Read {brief_path} and call extract_links on its text.\n"
        f"2. Run research_round {NOVA_ROUNDS} times, round_no 1 to {NOVA_ROUNDS}, one new query each. "
        "Write each query so it fills a gap the brief names.\n"
        "3. Call trusted_source_filter on hits you did not keep.\n"
        f"4. Stop and ask the user how to continue if a step succeeds on zero items. Scrape at most {MAX_SCRAPES}."
    )


@mcp.resource("resource://config/app")
def app_config() -> str:
    """Fixed Nova limits. Contains no secrets."""
    return json.dumps(
        {"nova_rounds": NOVA_ROUNDS, "max_scrapes": MAX_SCRAPES, "relevance_min": RELEVANCE_MIN}
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
