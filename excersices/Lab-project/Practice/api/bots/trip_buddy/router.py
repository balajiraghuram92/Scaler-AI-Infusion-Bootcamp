import asyncio
import logging
import uuid
from collections.abc import AsyncGenerator
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessageChunk, ToolMessage
from langgraph.types import Command
from pydantic import BaseModel, Field

from bots.trip_buddy.graph import trip_graph
from bots.trip_buddy.rag import ingest_pending_tips
from core.sse import sse
from core.users import User, get_current_user, require_admin

logger = logging.getLogger(__name__)
router = APIRouter()

SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "X-Accel-Buffering": "no",
}

_THREAD_OWNERS: dict[str, str] = {}


class ChatRequest(BaseModel):
    thread_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=2000)


class ResumeRequest(BaseModel):
    thread_id: str = Field(min_length=1, max_length=128)
    interrupt_id: str = Field(min_length=1, max_length=128)
    resume: dict[str, Any]


def _check_thread_owner(thread_id: str, user_id: str) -> None:
    owner = _THREAD_OWNERS.get(thread_id)
    if owner is not None and owner != user_id:
        raise HTTPException(status_code=403, detail="Thread belongs to another user")
    _THREAD_OWNERS[thread_id] = user_id


def _chunk_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text", "")))
        return "".join(parts)
    return ""


async def _stream_graph(
    graph: Any,
    graph_input: Any,
    thread_id: str,
    user: User,
) -> AsyncGenerator[str, None]:
    config = {
        "configurable": {
            "thread_id": thread_id,
            "user_id": str(user.user_id),
        },
        "recursion_limit": 20,
    }
    try:
        async for mode, data in graph.astream(
            graph_input,
            config,
            stream_mode=["messages", "updates"],
        ):
            if mode == "messages":
                msg_chunk, meta = data
                if (
                    isinstance(msg_chunk, AIMessageChunk)
                    and meta.get("langgraph_node") == "planner"
                ):
                    delta = _chunk_text(msg_chunk.content)
                    if delta:
                        yield sse({"type": "token", "text": delta})
                continue

            if mode == "updates" and isinstance(data, dict):
                for node_name, node_output in data.items():
                    if node_name == "__interrupt__":
                        for intr in node_output:
                            yield sse({"type": "interrupt", "interrupt": intr.value})
                        continue

                    if node_name == "tools" and isinstance(node_output, dict):
                        for msg in node_output.get("messages") or []:
                            if isinstance(msg, ToolMessage) and msg.name:
                                tool_label = f"tool:{msg.name}"
                                yield sse({"type": "tool", "name": tool_label, "status": "start"})
                                yield sse({"type": "tool", "name": tool_label, "status": "end"})
                        continue

                    yield sse(
                        {
                            "type": "tool",
                            "name": f"node:{node_name}",
                            "status": "start",
                            "detail": f"user={user.display_name}",
                        }
                    )
                    yield sse(
                        {
                            "type": "tool",
                            "name": f"node:{node_name}",
                            "status": "end",
                        }
                    )

                    if (
                        node_name != "planner"
                        and isinstance(node_output, dict)
                        and node_output.get("reply")
                    ):
                        yield sse({"type": "token", "text": node_output["reply"]})

        yield sse({"type": "done"})
    except asyncio.CancelledError:
        logger.info("SSE client disconnected on thread_id=%s", thread_id)
        raise
    except Exception:
        req_id = uuid.uuid4().hex[:8]
        logger.exception("Unhandled graph error [ref=%s, thread_id=%s]", req_id, thread_id)
        yield sse(
            {
                "type": "error",
                "message": f"Something went wrong while planning your trip (ref: {req_id}).",
            }
        )


@router.post("/chat")
async def chat(
    req: ChatRequest,
    request: Request,
    user: User = Depends(get_current_user),
) -> StreamingResponse:
    _check_thread_owner(req.thread_id, str(user.user_id))
    graph = getattr(request.app.state, "trip_graph", trip_graph)
    return StreamingResponse(
        _stream_graph(graph, {"message": req.message}, req.thread_id, user),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )


@router.post("/resume")
async def resume(
    req: ResumeRequest,
    request: Request,
    user: User = Depends(get_current_user),
) -> StreamingResponse:
    _check_thread_owner(req.thread_id, str(user.user_id))
    graph = getattr(request.app.state, "trip_graph", trip_graph)

    config = {"configurable": {"thread_id": req.thread_id, "user_id": str(user.user_id)}}
    snapshot = await graph.aget_state(config)
    pending_ids = {
        intr.value.get("id")
        for task in (snapshot.tasks or ())
        for intr in (task.interrupts or ())
        if isinstance(intr.value, dict)
    }
    if pending_ids and req.interrupt_id not in pending_ids:
        raise HTTPException(status_code=409, detail="Stale or mismatched interrupt_id")

    return StreamingResponse(
        _stream_graph(graph, Command(resume=req.resume), req.thread_id, user),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )


@router.post("/admin/ingest", dependencies=[Depends(require_admin)])
def admin_ingest() -> dict[str, Any]:
    """
    Trigger batch embedding of unindexed travel_tips (runs in worker threadpool).
    """
    stats = ingest_pending_tips()
    return {"status": "ok", **stats}