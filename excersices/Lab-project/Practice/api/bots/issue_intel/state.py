"""LangGraph state for the backport graph. Values are JSON-friendly dicts so any checkpointer can store them."""

from __future__ import annotations

from typing import Any, TypedDict


class BackportState(TypedDict, total=False):
    """Keys written by the graph nodes; the caller supplies the first five."""

    repo_path: str
    fix_sha: str
    ticket: str
    affected_versions: list[str]
    eol: list[str]
    targets: list[str]
    results: list[dict[str, Any]]
    pr_records: list[dict[str, Any]]
    approval: dict[str, Any] | None
