import asyncio

from bots.trip_buddy.graph import ALLOWED_TOOL_NAMES
from bots.trip_buddy.tools import TOOLS
from mcp_tools.server import mcp


def test_mcp_tool_names_and_schemas_match_langchain_tools() -> None:
    """Contract: MCP server tools and argument schemas stay 1:1 with graph.ALLOWED_TOOL_NAMES and tools.TOOLS."""
    mcp_tools = asyncio.run(mcp.list_tools())
    mcp_by_name = {t.name: t for t in mcp_tools}
    lc_by_name = {t.name: t for t in TOOLS}

    assert set(mcp_by_name.keys()) == ALLOWED_TOOL_NAMES
    assert set(lc_by_name.keys()) == ALLOWED_TOOL_NAMES

    for name in ALLOWED_TOOL_NAMES:
        mcp_props = set((mcp_by_name[name].inputSchema or {}).get("properties", {}).keys())
        lc_args = set(lc_by_name[name].args.keys())
        assert mcp_props == lc_args, f"Schema drift on tool {name}: mcp={mcp_props} vs lc={lc_args}"
