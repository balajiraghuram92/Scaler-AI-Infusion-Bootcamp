"""Shared SSE streamer (S2) translating LangGraph updates into Help Bots UI events."""

import asyncio
import re
import uuid
from collections.abc import AsyncGenerator, Callable
from typing import Any

from core.sse import sse
from core.users import User

InterruptNormalizer = Callable[[Any, str | None], dict[str, Any]]


async def _stream_text(text: str) -> AsyncGenerator[str, None]:
    for chunk in re.split(r"(\s+)", text):
        if chunk:
            await asyncio.sleep(0.005)
            yield sse({"type": "token", "text": chunk})


def _default_interrupt(value: Any, intr_id: str | None) -> dict[str, Any]:
    payload = dict(value) if isinstance(value, dict) else {"value": value}
    payload.setdefault("id", str(intr_id or uuid.uuid4().hex))
    return payload


async def stream_graph(
    graph: Any,
    graph_input: Any,
    thread_id: str,
    user: User,
    *,
    normalize_interrupt: InterruptNormalizer | None = None,
) -> AsyncGenerator[str, None]:
    """Run any compiled LangGraph graph and yield SSE events (`tool`, `interrupt`, `token`, `done`, `error`)."""
    config = {
        "configurable": {
            "thread_id": f"{user.user_id}:{thread_id}",
            "user_id": str(user.user_id),
        }
    }
    norm = normalize_interrupt or _default_interrupt
    try:
        async for chunk in graph.astream(graph_input, config, stream_mode="updates"):
            for node_name, node_output in chunk.items():
                if node_name == "__interrupt__":
                    for intr in node_output:
                        payload = norm(intr.value, getattr(intr, "id", None))
                        yield sse({"type": "interrupt", "interrupt": payload})
                    continue
                yield sse({"type": "tool", "name": f"node:{node_name}", "status": "start"})
                yield sse({"type": "tool", "name": f"node:{node_name}", "status": "end"})
                if isinstance(node_output, dict) and node_output.get("reply"):
                    async for ev in _stream_text(str(node_output["reply"])):
                        yield ev
        yield sse({"type": "done"})
    except Exception as exc:  # always unlock the UI on failure
        yield sse({"type": "error", "message": str(exc)})
