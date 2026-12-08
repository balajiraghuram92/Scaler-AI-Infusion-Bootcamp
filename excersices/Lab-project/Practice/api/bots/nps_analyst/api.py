"""HTTP routes. /nps/chat starts a run; /nps/resume answers an interrupt card (input or approval)."""

from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from langgraph.types import Command
from pydantic import BaseModel, Field

router = APIRouter(prefix="/nps", tags=["nps"])


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    thread_id: str = Field(min_length=1, max_length=64)


class ResumeIn(BaseModel):
    thread_id: str = Field(min_length=1, max_length=64)
    value: dict[str, Any]


def get_current_user(x_user_id: str | None = Header(default=None)) -> str:
    """Require X-User-Id header for per-user isolation."""
    user = (x_user_id or "").strip()
    if not user:
        raise HTTPException(status_code=401, detail="X-User-Id header is required")
    return user


def _config(user_id: str, thread_id: str) -> dict[str, Any]:
    """Scope thread_id by user_id so one user cannot resume another user's run."""
    return {"configurable": {"thread_id": f"{user_id}:{thread_id}", "user_id": user_id}}


def _present(result: dict[str, Any]) -> dict[str, Any]:
    pending = result.get("__interrupt__") or []
    if pending:
        return {"status": "interrupted", "card": pending[0].value}
    return {
        "status": "done",
        "reply": result.get("reply", ""),
        "alert": result.get("alert"),
        "fact_check": result.get("fact_check"),
    }


def _run(request: Request, payload: Any, config: dict[str, Any]) -> dict[str, Any]:
    try:
        result = request.app.state.graph.invoke(payload, config)
    except ValueError as exc:  # unusable model output or config; nothing saved
        raise HTTPException(status_code=502, detail=f"model output was not usable: {exc}") from exc
    return _present(result)


@router.post("/chat")
def chat(body: ChatIn, request: Request, user_id: str = Depends(get_current_user)) -> dict[str, Any]:
    """Start an NPS analysis run for the authenticated user."""
    return _run(request, {"message": body.message}, _config(user_id, body.thread_id))


@router.post("/resume")
def resume(body: ResumeIn, request: Request, user_id: str = Depends(get_current_user)) -> dict[str, Any]:
    """Resume an interrupted NPS analysis run with user card input or approval."""
    return _run(request, Command(resume=body.value), _config(user_id, body.thread_id))
