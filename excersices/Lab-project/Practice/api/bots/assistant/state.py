"""Supervisor graph state (shared `message` and `reply` bridge seamlessly with specialist subgraphs)."""

from typing import TypedDict


class AssistantState(TypedDict, total=False):
    message: str
    reply: str
    active_bot: str
    confidence: float
    reason: str
    memories: list[str]
