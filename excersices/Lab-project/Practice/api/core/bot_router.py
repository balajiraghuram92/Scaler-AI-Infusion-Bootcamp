"""Shared FastAPI router factory (S3) for bots following the Help Bots SSE + interrupt contract."""

from collections.abc import Callable
from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from langgraph.types import Command
from pydantic import BaseModel, Field

from core.streaming import InterruptNormalizer, stream_graph
from core.users import User, get_current_user

SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}


class ChatRequest(BaseModel):
    thread_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=2000)


class ResumeRequest(BaseModel):
    thread_id: str = Field(min_length=1, max_length=128)
    interrupt_id: str
    resume: dict[str, Any]


ResumeTranslator = Callable[[ResumeRequest], Any]


def build_bot_router(
    get_graph: Callable[[Request], Any],
    *,
    normalize_interrupt: InterruptNormalizer | None = None,
    translate_resume: ResumeTranslator | None = None,
) -> APIRouter:
    """Build `/chat` and `/resume` SSE endpoints for any bot graph."""
    router = APIRouter()

    @router.post("/chat")
    async def chat(
        req: ChatRequest,
        request: Request,
        user: User = Depends(get_current_user),
    ) -> StreamingResponse:
        graph = get_graph(request)
        return StreamingResponse(
            stream_graph(
                graph,
                {"message": req.message},
                req.thread_id,
                user,
                normalize_interrupt=normalize_interrupt,
            ),
            media_type="text/event-stream",
            headers=SSE_HEADERS,
        )

    @router.post("/resume")
    async def resume(
        req: ResumeRequest,
        request: Request,
        user: User = Depends(get_current_user),
    ) -> StreamingResponse:
        graph = get_graph(request)
        resume_value = translate_resume(req) if translate_resume else req.resume
        return StreamingResponse(
            stream_graph(
                graph,
                Command(resume=resume_value),
                req.thread_id,
                user,
                normalize_interrupt=normalize_interrupt,
            ),
            media_type="text/event-stream",
            headers=SSE_HEADERS,
        )

    return router
