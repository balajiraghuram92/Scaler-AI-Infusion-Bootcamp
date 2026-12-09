"""Read-only Jira MCP server over the synthetic `fixtures/jira.json` (stdio transport).

Tool logic is in plain functions so tests can call them without starting a server.
Never print to stdout: it is the MCP stdio channel.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "jira.json"

mcp = FastMCP("Acme Jira (synthetic, read-only)", log_level="WARNING")


def _load_issues() -> list[dict[str, Any]]:
    return list(json.loads(FIXTURE.read_text(encoding="utf-8"))["issues"])


def _summary(issue: dict[str, Any]) -> dict[str, Any]:
    keys = ("key", "summary", "status", "components", "affected_versions")
    return {k: issue[k] for k in keys}


@mcp.tool()
def search_issues(query: str) -> list[dict[str, Any]]:
    """Search synthetic Jira issues by key, summary, status or component (case-insensitive substring)."""
    needle = query.strip().lower()
    if not needle:
        return []
    hits = []
    for issue in _load_issues():
        haystack = [issue["key"], issue["summary"], issue["status"], *issue["components"]]
        if any(needle in str(field).lower() for field in haystack):
            hits.append(_summary(issue))
    return hits


@mcp.tool()
def get_issue(key: str) -> dict[str, Any] | None:
    """Return one synthetic Jira issue by key (including description and fix versions), or None."""
    for issue in _load_issues():
        if issue["key"] == key:
            return dict(issue)
    return None


if __name__ == "__main__":
    mcp.run()
