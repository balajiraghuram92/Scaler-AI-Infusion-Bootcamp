"""Tool boundary: every tool returns a dict and never raises."""

import functools
from collections.abc import Callable
from typing import Any

ToolFn = Callable[..., dict[str, Any]]


def require_ok(result: dict[str, Any]) -> dict[str, Any]:
    """Nodes call this on tool results. A pre-checked survey should never error here, so raise loudly."""
    if "error" in result:
        raise RuntimeError(result["error"])
    return result


def never_raise(fn: ToolFn) -> ToolFn:
    """Turn any exception inside a tool into {"error": ...} so the graph keeps running."""

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> dict[str, Any]:
        try:
            return fn(*args, **kwargs)
        except Exception as exc:  # the tool boundary is the one place this is intended
            return {"error": f"{fn.__name__} failed: {exc}"}

    return wrapper
