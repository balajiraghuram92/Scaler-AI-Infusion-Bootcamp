"""Nova MCP server. Run with: python -m app.servers.nova_server

Each tool is a thin wrapper: it builds dependencies and calls the plain function in app/tools/.
FastMCP's @mcp.tool() returns the original function, so tests can call these wrappers directly.
"""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from app.config import Settings, load_settings
from app.core.schemas import SearchHit
from app.search.base import SearchClient
from app.search.factory import get_search_client
from app.tools import research as research_tools
from app.tools import trusted as trusted_tools

mcp = FastMCP("nova-research")


def _search() -> SearchClient:
    return get_search_client()


def _settings() -> Settings:
    return load_settings()


@mcp.tool()
async def research_round(
    query: str,
    round_no: int,
    max_results: int = 5,
    today: str | None = None,
) -> dict[str, Any]:
    """Search once and keep only trusted, recent hits. Page fetch is not used by this tool."""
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
    """Apply the domain allowlist and freshness window to search hits."""
    settings = _settings()
    parsed = [SearchHit.model_validate(hit) for hit in hits]
    result = trusted_tools.filter_trusted(
        parsed,
        settings.allowlist,
        settings.max_source_age_days,
        trusted_tools.parse_day(today),
    )
    return result.model_dump(mode="json")


if __name__ == "__main__":
    mcp.run(transport="stdio")
