import asyncio
from collections.abc import AsyncGenerator
import logging
import re
import time
from typing import Annotated, Any, Literal
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessageChunk, ToolMessage
from langgraph.types import Command
from pydantic import BaseModel, Field, field_validator

from bots.trip_buddy.graph import (
    _collect_retrieved_doc_ids,
    trigger_booking_agent_warmup,
    trip_graph,
)
from bots.trip_buddy.rag import ingest_pending_tips
from bots.trip_buddy.store import claim_thread, thread_owner
from core.observability import UsageCallback, request_id_var
from core.sse import sse
from core.users import User, get_current_user, require_admin

logger = logging.getLogger(__name__)
router = APIRouter()

SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "X-Accel-Buffering": "no",
}

_CITATION_TAG_RE = re.compile(r"\[([a-z0-9]+-[a-z0-9-]+)\]")


class ChatRequest(BaseModel):
    thread_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=2000)


class ApproveResume(BaseModel):
    action: Literal["approve"]


class RejectResume(BaseModel):
    action: Literal["reject"]
    feedback: str = Field(default="", max_length=300)


class SubmitResume(BaseModel):
    action: Literal["submit"]
    values: dict[str, str] = Field(default_factory=dict)

    @field_validator("values")
    @classmethod
    def _validate_values(cls, v: dict[str, str]) -> dict[str, str]:
        if len(v) > 10:
            raise ValueError("Too many preference fields (max 10)")
        for k, val in v.items():
            if len(str(k)) > 64 or len(str(val)) > 200:
                raise ValueError("Preference field key/value exceeds maximum length")
        return v


class SkipResume(BaseModel):
    action: Literal["skip"]


ResumePayload = Annotated[
    ApproveResume | RejectResume | SubmitResume | SkipResume,
    Field(discriminator="action"),
]


class ResumeRequest(BaseModel):
    thread_id: str = Field(min_length=1, max_length=128)
    interrupt_id: str = Field(min_length=1, max_length=128)
    resume: ResumePayload


class _CitationFilter:
    """Streaming bracket buffer that drops hallucinated [doc_id] tags before tokens reach the client."""

    def __init__(self, allowed: set[str]) -> None:
        self.allowed = allowed
        self._buf = ""

    def _resolve_buffer(self) -> str:
        match = _CITATION_TAG_RE.fullmatch(self._buf)
        if match and match.group(1) not in self.allowed:
            return ""
        return self._buf

    def feed(self, text: str) -> str:
        out: list[str] = []
        for ch in text:
            if not self._buf:
                if ch == "[":
                    self._buf = "["
                else:
                    out.append(ch)
                continue

            if ch == "[":
                out.append(self._buf)
                self._buf = "["
                continue

            self._buf += ch
            if ch == "]":
                out.append(self._resolve_buffer())
                self._buf = ""
            elif len(self._buf) >= 64:
                out.append(self._buf)
                self._buf = ""
        return "".join(out)

    def flush(self) -> str:
        tail = self._buf
        self._buf = ""
        return tail


async def _require_thread_owner(
    thread_id: str,
    user: User,
    *,
    allow_claim: bool,
) -> None:
    if allow_claim:
        ok = await asyncio.to_thread(claim_thread, thread_id, user.user_id)
        if not ok:
            raise HTTPException(status_code=403, detail="Thread belongs to another user")
        return

    owner = await asyncio.to_thread(thread_owner, thread_id)
    if owner is None:
        raise HTTPException(status_code=404, detail="Unknown thread")
    if owner != user.user_id:
        raise HTTPException(status_code=403, detail="Thread belongs to another user")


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
    endpoint: str = "chat",
) -> AsyncGenerator[str, None]:
    usage = UsageCallback()
    config: dict[str, Any] = {
        "configurable": {
            "thread_id": thread_id,
            "user_id": str(user.user_id),
        },
        "recursion_limit": 20,
        "callbacks": [usage],
    }

    t0 = time.perf_counter()
    ttft_ms: int | None = None
    outcome = "done"
    saw_interrupt = False

    snapshot = await graph.aget_state(config)
    initial_msgs = list((snapshot.values or {}).get("messages") or [])
    cite = _CitationFilter(_collect_retrieved_doc_ids(initial_msgs))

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
                    delta = cite.feed(_chunk_text(msg_chunk.content))
                    if delta:
                        if ttft_ms is None:
                            ttft_ms = round((time.perf_counter() - t0) * 1000)
                        yield sse({"type": "token", "text": delta})
                continue

            if mode == "updates" and isinstance(data, dict):
                for node_name, node_output in data.items():
                    if node_name == "__interrupt__":
                        outcome = "interrupt"
                        saw_interrupt = True
                        if tail := cite.flush():
                            if ttft_ms is None:
                                ttft_ms = round((time.perf_counter() - t0) * 1000)
                            yield sse({"type": "token", "text": tail})
                        for intr in node_output:
                            if isinstance(intr.value, dict) and intr.value.get("kind") == "approval":
                                trigger_booking_agent_warmup()
                            yield sse({"type": "interrupt", "interrupt": intr.value})
                        continue

                    if node_name == "tools" and isinstance(node_output, dict):
                        tool_msgs = node_output.get("messages") or []
                        cite.allowed |= _collect_retrieved_doc_ids(tool_msgs)
                        for msg in tool_msgs:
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
                        isinstance(node_output, dict)
                        and node_output.get("reply")
                        and (node_name != "planner" or node_output.get("no_cheaper_option"))
                    ):
                        if tail := cite.flush():
                            yield sse({"type": "token", "text": tail})
                        text = (
                            f"\n\n{node_output['reply']}"
                            if node_output.get("no_cheaper_option")
                            else str(node_output["reply"])
                        )
                        if ttft_ms is None:
                            ttft_ms = round((time.perf_counter() - t0) * 1000)
                        yield sse({"type": "token", "text": text})

        if tail := cite.flush():
            if ttft_ms is None:
                ttft_ms = round((time.perf_counter() - t0) * 1000)
            yield sse({"type": "token", "text": tail})
        yield sse({"type": "done"})
    except asyncio.CancelledError:
        outcome = "cancelled"
        logger.info("SSE client disconnected on thread_id=%s", thread_id)
        raise
    except Exception:
        outcome = "error"
        req_id = request_id_var.get()
        logger.exception("Unhandled graph error [ref=%s, thread_id=%s]", req_id, thread_id)
        yield sse(
            {
                "type": "error",
                "message": f"Something went wrong while planning your trip (ref: {req_id}).",
            }
        )
    finally:
        total_ms = round((time.perf_counter() - t0) * 1000)
        dims = {
            "thread_id": thread_id,
            "endpoint": endpoint,
            "ttft_ms": ttft_ms,
            "total_ms": total_ms,
            "outcome": outcome,
            "interrupts": 1 if saw_interrupt else 0,
            **usage.summary(),
        }
        logger.info("trip_stream_done", extra={"custom_dimensions": dims})


@router.post("/chat")
async def chat(
    req: ChatRequest,
    request: Request,
    user: User = Depends(get_current_user),
) -> StreamingResponse:
    await _require_thread_owner(req.thread_id, user, allow_claim=True)
    graph = getattr(request.app.state, "trip_graph", trip_graph)
    return StreamingResponse(
        _stream_graph(graph, {"message": req.message}, req.thread_id, user, endpoint="chat"),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )


@router.post("/resume")
async def resume(
    req: ResumeRequest,
    request: Request,
    user: User = Depends(get_current_user),
) -> StreamingResponse:
    await _require_thread_owner(req.thread_id, user, allow_claim=False)
    graph = getattr(request.app.state, "trip_graph", trip_graph)

    config = {"configurable": {"thread_id": req.thread_id, "user_id": str(user.user_id)}}
    snapshot = await graph.aget_state(config)
    pending: dict[str, Any] = {
        intr.value["id"]: intr.value.get("kind")
        for task in (snapshot.tasks or ())
        for intr in (task.interrupts or ())
        if isinstance(intr.value, dict) and "id" in intr.value
    }
    if not pending:
        raise HTTPException(status_code=409, detail="No pending question on this thread")
    if req.interrupt_id not in pending:
        raise HTTPException(status_code=409, detail="Stale or mismatched interrupt_id")

    kind = pending[req.interrupt_id]
    action = req.resume.action
    if (kind == "approval" and action not in {"approve", "reject"}) or (
        kind == "input" and action not in {"submit", "skip"}
    ):
        raise HTTPException(status_code=422, detail="Action does not match the pending question")

    return StreamingResponse(
        _stream_graph(
            graph,
            Command(resume=req.resume.model_dump()),
            req.thread_id,
            user,
            endpoint="resume",
        ),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )


@router.post("/admin/ingest", dependencies=[Depends(require_admin)])
def admin_ingest() -> dict[str, Any]:
    """Trigger batch embedding of unindexed travel_tips (runs in worker threadpool)."""
    stats = ingest_pending_tips()
    return {"status": "ok", **stats}
