"""One MCP process that serves the Nova and Brown tools, prompts and resources. Run: python -m app.servers.composed_server

FastMCP v1 (mcp<2) has no mount, so this module registers the same plain functions again on one server.
Nothing is copied: the wrappers are the ones in nova_server and brown_server. The tests check that the names here
equal the two servers' names, so a new tool added to one server must be added here too.
One extra prompt, full_article_workflow, runs Nova's research steps and then Brown's write and review loop.
"""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from app.servers import brown_server, nova_server

NOVA_TOOLS = (nova_server.extract_links, nova_server.research_round, nova_server.trusted_source_filter)
BROWN_TOOLS = (brown_server.write_draft, brown_server.review_draft, brown_server.edit_draft)
NOVA_PROMPTS = (nova_server.research_workflow,)
BROWN_PROMPTS = (brown_server.write_article_prompt,)

mcp = FastMCP("nova-brown-composed")

for _fn in (*NOVA_TOOLS, *BROWN_TOOLS):
    mcp.tool()(_fn)
for _fn in (*NOVA_PROMPTS, *BROWN_PROMPTS):
    mcp.prompt()(_fn)
mcp.resource("resource://config/app")(nova_server.app_config)
mcp.resource("resource://profiles/style")(brown_server.style_profiles)


@mcp.prompt()
def full_article_workflow(brief_path: str = "article_guideline.md") -> str:
    """Nova's research steps, then Brown's write and review loop, on the same article folder."""
    return (
        "Part 1, research (Nova):\n"
        + nova_server.research_workflow(brief_path)
        + "\n\nPart 2, writing (Brown). Use the research.md that part 1 wrote:\n"
        + brown_server.write_article_prompt(brief=brief_path)
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
