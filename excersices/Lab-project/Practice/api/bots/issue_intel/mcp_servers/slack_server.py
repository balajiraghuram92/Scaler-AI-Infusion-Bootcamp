"""Read-only Slack MCP server over the synthetic `fixtures/slack.json` (stdio transport).

Tool logic is in plain functions so tests can call them without starting a server.
Never print to stdout: it is the MCP stdio channel.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from bots.issue_intel.rag.schemas import load_corpus

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "slack.json"

mcp = FastMCP("Acme Slack (synthetic, read-only)", log_level="WARNING")
intel_mcp = FastMCP("Acme Slack Scoped (synthetic, read-only)", log_level="WARNING")


def _load_threads() -> list[dict[str, Any]]:
    return list(json.loads(FIXTURE.read_text(encoding="utf-8"))["threads"])


@mcp.tool()
def search_messages(query: str) -> list[dict[str, Any]]:
    """Search synthetic Slack messages (case-insensitive substring). Returns one record per matching message."""
    needle = query.strip().lower()
    if not needle:
        return []
    hits = []
    for thread in _load_threads():
        for message in thread["messages"]:
            if needle in message["text"].lower():
                hits.append(
                    {
                        "thread_id": thread["thread_id"],
                        "channel": thread["channel"],
                        "user": message["user"],
                        "ts": message["ts"],
                        "text": message["text"],
                    }
                )
    return hits


@mcp.tool()
def get_thread(thread_id: str) -> dict[str, Any] | None:
    """Return one synthetic Slack thread (topic and all messages) by thread_id, or None."""
    for thread in _load_threads():
        if thread["thread_id"] == thread_id:
            return dict(thread)
    return None


@intel_mcp.tool()
def search_messages_scoped(query: str, allowed_scopes: list[str] | None = None) -> list[dict[str, Any]]:
    """Scope-filtered read-only Slack corpus search."""
    needle = query.strip().lower()
    if not needle:
        return []
    scopes = set(allowed_scopes or ["public"])
    return [
        rec.model_dump(mode="json")
        for rec in load_corpus()
        if rec.source_kind == "slack"
        and rec.scope in scopes
        and not rec.is_bot_comment
        and (needle in rec.title.lower() or needle in rec.text.lower())
    ]


if __name__ == "__main__":
    mcp.run()
