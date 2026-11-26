"""SSE turn streaming: one graph run per request, one lock per scoped thread.

Events: `step` (one per node update), `answer` (reply and citations, read from the checkpoint
after the run), and `error` (a generic message; only the exception type is logged, never its text).

No `from __future__ import annotations` here: keep the module simple for FastAPI consumers.
"""

import asyncio
import json
import logging
from collections.abc import AsyncIterator
from typing import Any

log = logging.getLogger("tutor.stream")


def sse_event(event: str, payload: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


def lock_for(state: Any, key: str) -> asyncio.Lock:
    """One lock per scoped thread id, so a double click cannot run two turns on one thread."""
    if key not in state.locks:
        state.locks[key] = asyncio.Lock()
    return state.locks[key]


async def turn_events(
    state: Any,
    message: str,
    config: dict[str, Any],
    client_thread: str,
    lock: asyncio.Lock,
) -> AsyncIterator[str]:
    async with lock:
        try:
            async with asyncio.timeout(state.settings.llm_timeout_s):
                async for update in state.graph.astream(
                    {"question": message}, config, stream_mode="updates"
                ):
                    for node in update:
                        yield sse_event("step", {"node": node})
                snapshot = await state.graph.aget_state(config)
            values = snapshot.values
            yield sse_event(
                "answer",
                {
                    "thread_id": client_thread,
                    "reply": values.get("reply", ""),
                    "citations": values.get("citations", []),
                },
            )
        except TimeoutError:
            log.warning("tutor turn timed out")
            yield sse_event("error", {"detail": "The tutor took too long. Try again."})
        except Exception as exc:
            # Log the exception type only: messages can echo the prompt, which holds the question.
            log.error("tutor turn failed: %s", type(exc).__name__)
            yield sse_event("error", {"detail": "The tutor could not answer right now."})
