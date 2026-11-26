"""Tool allowlist. The agent may call only the names in ALLOWED_TOOLS. Allowed and refused attempts are both recorded,
so a test can prove what ran and what was blocked."""
from collections.abc import Awaitable, Callable
from typing import Any

ALLOWED_TOOLS = frozenset({"search", "fetch"})


class ToolGate:
    def __init__(self) -> None:
        self.calls: list[str] = []  # allowed calls, in order
        self.denied: list[str] = []  # refused names, in order

    async def run(self, name: str, fn: Callable[..., Awaitable[Any]], *args: Any, **kwargs: Any) -> Any:
        if name not in ALLOWED_TOOLS:
            self.denied.append(name)
            raise PermissionError(f"tool not allowed: {name}")
        self.calls.append(name)
        return await fn(*args, **kwargs)
