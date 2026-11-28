"""MCP client: starts the server over stdio, discovers its tools and calls them by name, as an agent would (course Module 4, Lab 5).
Any tool name outside TOOL_NAMES is refused before anything is sent. Untested offline: the SDK is imported only in call_tools,
and the result shape is checked on the first install (see code/README.md)."""
import sys
from typing import Any

from app.mcp.tools import TOOL_NAMES


def check_tool_name(name: str) -> str:
    """Refuse any name this server does not offer. Pure, so it is tested offline."""
    if name not in TOOL_NAMES:
        raise PermissionError(f"tool not offered by this server: {name}")
    return name


async def call_tools(calls: list[tuple[str, dict[str, Any]]]) -> list[Any]:
    """Run each (tool name, arguments) pair in order over one stdio session. Returns the raw results."""
    from mcp import Client, StdioServerParameters  # SDK v2 client

    for name, _ in calls:
        check_tool_name(name)
    params = StdioServerParameters(command=sys.executable, args=["-m", "app.mcp.server"])
    results: list[Any] = []
    async with Client(params) as session:
        listing = await session.list_tools()
        offered = {tool.name for tool in getattr(listing, "tools", listing)}
        for name, arguments in calls:
            if name not in offered:
                raise PermissionError(f"server did not offer tool: {name}")
            results.append(await session.call_tool(name, arguments))
    return results
