"""Site API for the docs tutor: GET /api/tools and POST /api/chat (Server-Sent Events).

The router reads request.app.state.site (a SiteState, see agent/site.py), which the app
lifespan sets. The source list comes from SOURCES, so the page builds its checkboxes from
GET /api/tools and never hard-codes a source.
No `from __future__ import annotations` here: FastAPI reads the signatures at runtime.
"""

import json
import logging
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.agent.events import stream_turn
from app.docs_config import MAX_MESSAGE_CHARS, SOURCES

router = APIRouter()
log = logging.getLogger("tutor.site")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)  # only the new message
    threadId: str | None = Field(default=None, max_length=64)        # empty = new conversation
    sources: list[str] | None = None                                  # None = all sources


def sse(event: dict) -> str:
    """One Server-Sent Event: a data line and a blank line."""
    return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


def check_sources(requested: list[str] | None, known: dict) -> list[str]:
    """None means all sources. An empty list, or an unknown key, is a 422."""
    if requested is None:
        return list(known)
    if not requested:
        raise HTTPException(status_code=422, detail="select at least one source")
    unknown = [key for key in requested if key not in known]
    if unknown:
        raise HTTPException(status_code=422, detail=f"unknown sources: {unknown}")
    return list(dict.fromkeys(requested))  # drop duplicates, keep the learner's order


@router.get("/api/tools")
async def tools(request: Request) -> dict[str, Any]:
    state = request.app.state.site
    return {
        "model": state.model_name,
        "tools": [{"name": tool.name, "description": tool.description} for tool in state.tools],
        "sources": [
            {"key": key, "label": cfg["label"], "pages": state.pages.get(key, 0)}
            for key, cfg in SOURCES.items()
        ],
    }


@router.post("/api/chat")
async def chat(body: ChatRequest, request: Request) -> StreamingResponse:
    if not body.message.strip():
        raise HTTPException(status_code=422, detail="message is empty")
    state = request.app.state.site
    selected = check_sources(body.sources, SOURCES)
    thread_id = (body.threadId or "").strip() or uuid.uuid4().hex

    async def events():
        # The first event tells the client which conversation this is; it sends the id back.
        yield sse({"type": "thread", "threadId": thread_id})
        try:
            async for event in stream_turn(state.agent, body.message, thread_id, selected):
                yield sse(event)
        except Exception as error:
            # Log the exception type only: messages can echo the prompt, which holds the question.
            log.error("docs turn failed: %s", type(error).__name__)
            yield sse({"type": "error", "message": "The tutor could not answer right now."})

    return StreamingResponse(events(), media_type="text/event-stream")
