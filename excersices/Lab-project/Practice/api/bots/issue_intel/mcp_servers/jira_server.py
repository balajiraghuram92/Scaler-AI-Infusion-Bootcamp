"""Read-only Jira MCP server over the synthetic `fixtures/jira.json` (stdio transport).

Tool logic is in plain functions so tests can call them without starting a server.
Never print to stdout: it is the MCP stdio channel.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from bots.issue_intel.rag.schemas import load_corpus

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "jira.json"

mcp = FastMCP("Acme Jira (synthetic, read-only)", log_level="WARNING")
intel_mcp = FastMCP("Acme Issue Intel Corpus (synthetic, read-only)", log_level="WARNING")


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


@intel_mcp.tool()
def get_commit(sha: str, allowed_scopes: list[str] | None = None) -> dict[str, Any] | None:
    """Read-only commit lookup from the synthetic corpus, respecting caller scopes."""
    scopes = set(allowed_scopes or ["public", "internal"])
    for rec in load_corpus():
        if rec.source_kind == "git_commit" and rec.sha == sha and rec.scope in scopes:
            return rec.model_dump(mode="json")
    return None


@intel_mcp.tool()
def search_corpus(query: str, allowed_scopes: list[str] | None = None) -> list[dict[str, Any]]:
    """Scope-filtered read-only search across the synthetic corpus."""
    needle = query.strip().lower()
    if not needle:
        return []
    scopes = set(allowed_scopes or ["public"])
    hits: list[dict[str, Any]] = []
    for rec in load_corpus():
        if rec.scope not in scopes or rec.is_bot_comment:
            continue
        if needle in rec.title.lower() or needle in rec.text.lower() or needle in rec.record_id.lower():
            hits.append(rec.model_dump(mode="json"))
    return hits


if __name__ == "__main__":
    mcp.run()
