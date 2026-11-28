"""Terminal client for the Nova and Brown MCP servers (27 Nov pass).

Commands: tools | prompts | prompt <name> | call <tool> <json args> | help | quit.
run_command and repl are pure over the ToolSession protocol, so tests pass a fake session. McpSession and
connect_stdio wrap the MCP SDK; they are read statically only (code/README.md, "Still open").
The site also asks for an LLM that calls the tools from this client. That loop is not built here: this client
is the manual driver.

Run (from code/, after setup): python -m app.client python -m app.servers.nova_server
"""

from __future__ import annotations

import asyncio
import json
import sys
from collections.abc import Awaitable, Callable
from typing import Any, Protocol

HELP = "commands: tools | prompts | prompt <name> | call <tool> <json args> | help | quit"


class ToolSession(Protocol):
    async def list_tools(self) -> list[str]: ...
    async def list_prompts(self) -> list[str]: ...
    async def get_prompt(self, name: str) -> str: ...
    async def call_tool(self, name: str, args: dict[str, Any]) -> Any: ...


def parse_line(line: str) -> tuple[str, str]:
    command, _, rest = line.strip().partition(" ")
    return command.lower(), rest.strip()


async def run_command(session: ToolSession, line: str) -> str:
    command, rest = parse_line(line)
    if command in ("", "help"):
        return HELP
    if command == "tools":
        return "\n".join(await session.list_tools()) or "(no tools)"
    if command == "prompts":
        return "\n".join(await session.list_prompts()) or "(no prompts)"
    if command == "prompt":
        if not rest:
            raise ValueError("usage: prompt <name>")
        return await session.get_prompt(rest)
    if command == "call":
        name, _, raw = rest.partition(" ")
        if not name:
            raise ValueError("usage: call <tool> <json args>")
        try:
            args = json.loads(raw) if raw.strip() else {}
        except json.JSONDecodeError as exc:
            raise ValueError(f"arguments are not JSON: {exc}") from exc
        if not isinstance(args, dict):
            raise ValueError("arguments must be a JSON object")
        return json.dumps(await session.call_tool(name, args), indent=2, default=str)
    raise ValueError(f"unknown command '{command}'. {HELP}")


async def repl(
    session: ToolSession,
    read: Callable[[str], Awaitable[str]],
    write: Callable[[str], None],
) -> None:
    """Read a line, run it, print the answer. A bad command prints an error and the loop goes on."""
    write(HELP)
    while True:
        line = await read("> ")
        if line.strip().lower() in ("quit", "exit"):
            return
        try:
            write(await run_command(session, line))
        except ValueError as exc:
            write(f"error: {exc}")


class McpSession:
    """Adapter over an open mcp.ClientSession. Read statically; the SDK is not run offline."""

    def __init__(self, session: Any) -> None:
        self._session = session

    async def list_tools(self) -> list[str]:
        return [tool.name for tool in (await self._session.list_tools()).tools]

    async def list_prompts(self) -> list[str]:
        return [prompt.name for prompt in (await self._session.list_prompts()).prompts]

    async def get_prompt(self, name: str) -> str:
        result = await self._session.get_prompt(name)
        return "\n".join(str(getattr(message.content, "text", message.content)) for message in result.messages)

    async def call_tool(self, name: str, args: dict[str, Any]) -> list[str]:
        result = await self._session.call_tool(name, args)
        return [str(getattr(item, "text", item)) for item in result.content]


async def connect_stdio(command: list[str]) -> None:
    from mcp import ClientSession, StdioServerParameters  # the MCP SDK, imported here so tests never need it
    from mcp.client.stdio import stdio_client

    if not command:
        raise ValueError("Give the server command, for example: python -m app.servers.nova_server")
    params = StdioServerParameters(command=command[0], args=command[1:])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            await repl(McpSession(session), lambda prompt: asyncio.to_thread(input, prompt), print)


if __name__ == "__main__":
    asyncio.run(connect_stdio(sys.argv[1:]))
