"""Failure policy for research steps. A step that produces nothing stops the run instead of writing on empty research."""

from __future__ import annotations


class ResearchStepFailed(ValueError):
    """A research step succeeded for none of its items. The caller reports it and asks the user how to continue."""


def require_some(step: str, ok: int, total: int) -> None:
    """Raise when a step had work to do (total > 0) and none of it succeeded. Partial failure is allowed."""
    if total > 0 and ok == 0:
        raise ResearchStepFailed(f"{step}: 0 of {total} succeeded. Stop and ask the user how to continue.")
