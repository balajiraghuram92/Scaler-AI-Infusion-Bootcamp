"""Small helpers shared by the tools."""

from __future__ import annotations


def cap(text: str, limit: int) -> str:
    """Cut long text and say so, so the model knows it saw only part of it."""
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n[truncated at {limit} characters]"
