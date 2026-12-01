# ADR-006: MCP Tool Server with Client Allow-List & Streamable HTTP Bearer Auth

**Status:** Accepted

## Context
Both the Trip Buddy planner API and downstream agents share PostgreSQL destination/stay/RAG lookups. Exposing `mcp_tools/server.py` over `streamable-http` inside Azure Container Apps lets internal services consume tools over MCP, but without auth any container in the ACA environment could invoke DB-reading tools.

## Decision
Support `stdio` locally and `streamable-http` in Azure (`api/mcp_tools/server.py`), requiring a fail-fast `MCP_API_KEY` (`BearerAuthMiddleware`, constant-time `secrets.compare_digest`, plus unauthenticated `/healthz` for probes). On the client side (`api/bots/trip_buddy/graph.py`), enforce `_filter_allowed_tools` against `ALLOWED_TOOL_NAMES` before binding tools to the LLM, keeping `user_id` strictly outside MCP tool schemas. Failed post-booking episodic memory writes log cleanly with an honest user message; an async transactional outbox for retrying failed memories is deferred until needed.

## Consequences
- Compromised or rogue MCP tools cannot be bound to the LLM, and unauthenticated internal HTTP callers receive `401`.
- Logs in `mcp_tools/server.py` must write strictly to `sys.stderr` so local `stdio` JSON-RPC is never corrupted.

## Alternatives Considered
- **Unauthenticated internal-ingress-only HTTP:** Rejected as insufficient defense-in-depth inside a shared Container Apps Environment.
