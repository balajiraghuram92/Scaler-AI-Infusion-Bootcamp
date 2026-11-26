# ADR-005: MCP servers as thin wrappers over plain tool functions

**Status:** Accepted (26 Nov 2026). Written, not run.

## Context
The brief asks for Nova and Brown to run as MCP servers using the official Python SDK's `FastMCP`. The orchestrator also needs the same logic. Tests must call the logic without a transport.

## Decision
- All tool logic is a plain async or sync function in `app/tools/` with explicit arguments (`search`, `llm`, `style_guide`, `today`). No FastMCP import there.
- `app/servers/nova_server.py` and `app/servers/brown_server.py` create `FastMCP("...")`, and each tool is a small `@mcp.tool()` function. The wrapper builds the dependency (`_search()`, `_llm()`) and calls the plain function, returning `model_dump(mode="json")`.
- `FastMCP.tool()` returns the original function, so tests can call the wrapper directly after monkeypatching `_search` or `_llm`.
- The orchestrator calls the plain functions in-process (v1). An MCP client hop is Phase 6 (extra).

## Alternatives
- Logic inside the server files: simpler to start, but tests would need a transport or would import server code.
- Orchestrator calls servers over stdio from the start: realistic, but slower to test and harder to debug in v1.
- One server with four tools: fewer processes, but the brief names two agents, so two servers.

## Consequences
- A wrapper can drift from the function. `test_mcp_wrappers.py` compares outputs for each tool.
- Wrapper signatures are the MCP contract. Keep them stable and typed.

## Evidence
Offline: `test_mcp_wrappers.py`. Live: start each server over stdio and list tools in Phase 6 (not run).
