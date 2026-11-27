# ADR-010: One composed server by re-registration, and a step-capped LLM tool loop

**Status:** Accepted (28 Nov 2026). Written and tested offline, not run over a transport.

## Context
The site asks for one composed MCP server that mounts the Nova and Brown tools, and for an LLM that calls tools in a loop. The repo pins `mcp>=1.2,<2`, so the code uses the FastMCP v1 API (`mcp.server.fastmcp`). V1 has no `mount`. The FastMCP proxy and mount features belong to the separate `fastmcp` package, which we do not use. The loop must stop, and it must work with a fake model in tests.

## Decision
- `app/servers/composed_server.py` creates one `FastMCP("nova-brown-composed")`. It registers the same plain wrapper functions from `nova_server` and `brown_server` with `mcp.tool()(fn)`, `mcp.prompt()(fn)` and `mcp.resource(uri)(fn)`. The decorators return the function, so the wrappers are shared, not copied. The explicit tuples in that file are the list of what is mounted.
- The composed server adds one prompt, `full_article_workflow`, that puts Nova's research prompt before Brown's writing prompt.
- `app/agents/tool_loop.py` wraps plain functions as LangChain tools (`as_tools`) and runs `run_tool_loop`: `llm.bind_tools(...)`, then the model is called at most `MAX_TOOL_STEPS` (6) times. A tool error or an unknown tool name goes back to the model as a `ToolMessage`. If the model still asks for tools on the last step, the loop raises `StepCapReached` and does not run them.

## Alternatives
- `fastmcp` proxy and mount: the natural mount, but a second MCP package and an API change from the pinned v1. Rejected for this repo's pin.
- Merge the two modules into one file: fewer names to keep in step, but it breaks the site's rule that each agent keeps its own release cycle.
- A loop with no cap, or a cap that returns the last partial text: rejected. Cost is unbounded in the first case, and a partial answer looks like success in the second.

## Consequences
- The composed names can drift from the two servers. `tests/test_composed_server.py` compares the composed tool, prompt and resource names with the union of the two servers, so a new tool must be added to the tuples and the test passes only when it is.
- The cap is a code constant, not an environment variable, so a deployment cannot raise it by accident.
- Worst case for the loop is six model calls and at most five tool rounds. Cost is measured in P8 (live, not run).

## Evidence
Offline: `tests/test_composed_server.py` (names, one end-to-end prompt, one Nova tool through `call_tool`), `tests/test_tool_loop.py` (answer in one step, tool round trip, async tools, cap at six, last-step refusal, unknown tool, tool exception). Live: start `python -m app.servers.composed_server` and list tools with a client (not run).
