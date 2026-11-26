"""Error types shared by the guards, the tools and the loop."""

from __future__ import annotations


class GuardError(Exception):
    """A safety rule refused the request. Shown to the model as 'refused: ...' and logged."""


class ToolError(Exception):
    """A tool could not do its job for an ordinary reason, such as a missing file."""


class ActionError(ValueError):
    """The model's reply was not one valid action."""
