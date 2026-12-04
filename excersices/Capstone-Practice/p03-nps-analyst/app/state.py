"""Graph state for NPS analyst (Phase 0 starts minimal; expanded in later phases)."""

from typing import TypedDict


class NPSState(TypedDict, total=False):
    message: str
    reply: str
