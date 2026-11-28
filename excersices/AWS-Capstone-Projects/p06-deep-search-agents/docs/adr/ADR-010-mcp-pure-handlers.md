# ADR-010: The MCP server and client wrap pure handlers; the SDK is imported only where it is used

- **Status:** Accepted, 27 Nov 2026 (open-items pass). The handlers are tested offline; the SDK wiring is not run.
- **Context:** The course's Module 4 asks for an MCP server that exposes search and fetch, with a resource and a prompt, and a client that discovers and calls them. The SDK (`mcp` 2.x) is a network protocol library. Its server and client need a stdio session to test.
- **Options:**
  - (a) Put the rules inside the SDK decorators, so the server is the only place they live.
  - (b) Write pure handlers that take and return plain dicts, and wrap them in thin SDK code.
  - (c) Skip MCP and say it is out of scope.
- **Decision:** (b). `app/mcp/tools.py` holds the handlers, the argument models, the quarantine rule and the text of the resource and prompt. `server.py` and `client.py` import the SDK inside their functions only.
- **Why:** The rules (argument checks, quarantine, the refusal of unlisted tools) are testable offline, without the SDK. A change to the protocol then touches only the wrapper. The server exposes search and fetch only, so an MCP client cannot reach the planner, the extractor or the verdict code.
- **Consequences:** The SDK wiring (decorators, `list_tools` and `call_tool` result shapes, the stdio transport) is checked on the first install, not by the offline suite. A quarantined page returns no text to an MCP client, the same rule the pipeline uses.
- **Tests:** `tests/test_mcp_tools.py` (eleven offline tests; the server build test is skipped without the SDK).
- **Revisit when:** the SDK changes its server class or result shapes, or a client needs more than search and fetch.
