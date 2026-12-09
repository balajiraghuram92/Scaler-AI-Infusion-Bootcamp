"""Graph state for agentic_rag adaptive retrieval loop."""

import operator
from typing import Annotated, Any, TypedDict


class AgenticRagState(TypedDict, total=False):
    message: str
    reply: str
    query: str
    candidates: list[dict[str, Any]]
    evidence: list[dict[str, Any]]
    retries: int
    citations: list[dict[str, Any]]
    grounded: bool
    trace: Annotated[list[str], operator.add]
