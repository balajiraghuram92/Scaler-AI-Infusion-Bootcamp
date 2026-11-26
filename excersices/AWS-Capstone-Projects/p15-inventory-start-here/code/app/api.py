"""FastAPI app. POST /chat runs the agent once per message. GET /health is for liveness.

Start locally from code/: uvicorn app.api:create_app --factory --port 8000
The agent and settings are built in the lifespan, not at import, so importing this module has no side effects.
"""

from __future__ import annotations

import hmac
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from langgraph.errors import GraphRecursionError
from pydantic import BaseModel, Field

from app.agent.graph import ask_agent, build_agent
from app.core.config import Settings, load_settings
from app.core.llminfo import get_llm
from app.db.models import Base
from app.db.repository import SqlInventoryRepository
from app.db.session import make_engine, make_session_factory

log = logging.getLogger(__name__)
MAX_MESSAGE_CHARS = 1000


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)


class ChatOut(BaseModel):
    reply: str
    tools_called: list[str]


def require_api_key(request: Request, x_api_key: str | None = Header(default=None)) -> None:
    expected: str = request.app.state.settings.api_key
    if not x_api_key or not hmac.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="invalid or missing API key")


def build_default_agent(settings: Settings) -> Any:
    engine = make_engine(settings.database_url)
    Base.metadata.create_all(engine)  # creates tables if missing; see the seed script and Alembic extra phase
    repo = SqlInventoryRepository(make_session_factory(engine))
    return build_agent(get_llm(max_tokens=500), repo)


def create_app(settings: Settings | None = None, agent: Any | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.settings = settings if settings is not None else load_settings()
        app.state.agent = agent if agent is not None else build_default_agent(app.state.settings)
        yield

    app = FastAPI(title="Inventory agent API", version="0.1.0", lifespan=lifespan)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/chat", response_model=ChatOut, dependencies=[Depends(require_api_key)])
    async def chat(body: ChatIn, request: Request) -> ChatOut:
        try:
            result = await ask_agent(request.app.state.agent, body.message)
        except GraphRecursionError:
            log.warning("agent reached the step limit")
            raise HTTPException(status_code=503, detail="the agent could not finish; try a simpler question")
        return ChatOut(**result)

    return app
