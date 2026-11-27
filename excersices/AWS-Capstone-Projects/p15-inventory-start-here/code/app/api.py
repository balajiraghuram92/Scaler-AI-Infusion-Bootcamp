"""FastAPI app. POST /chat runs the agent once and logs the turn. GET /inventory/{sku} reads one SKU.
POST /inventory adds or updates one product's reference data (never its stock). GET /health needs no key.
Every route except /health needs the X-API-Key header.

Start locally from code/: uvicorn app.api:create_app --factory --port 8000
The agent, repository and settings are built in the lifespan, not at import, so importing this module has no side effects.
"""

from __future__ import annotations

import hmac
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from langgraph.errors import GraphRecursionError
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from app.agent import tools as inventory
from app.agent.graph import ask_agent, build_agent
from app.core.config import Settings, load_settings
from app.core.llminfo import get_llm
from app.db.repository import ProductIn, SqlInventoryRepository
from app.db.session import make_engine, make_session_factory

log = logging.getLogger(__name__)
MAX_MESSAGE_CHARS = 1000
TOOL_ERROR_STATUS = {"not_found": 404, "invalid_input": 400, "tool_failed": 503}


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)


class ChatOut(BaseModel):
    reply: str
    tools_called: list[str]


def require_api_key(request: Request, x_api_key: str | None = Header(default=None)) -> None:
    expected: str = request.app.state.settings.api_key
    if not x_api_key or not hmac.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="invalid or missing API key")


def build_default_repo(settings: Settings) -> SqlInventoryRepository:
    # No create_all here. The app role cannot create tables; the admin seed script does (app/db/seed.py).
    engine = make_engine(settings.database_url)
    return SqlInventoryRepository(make_session_factory(engine))


def create_app(settings: Settings | None = None, agent: Any | None = None, repo: Any | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.settings = settings if settings is not None else load_settings()
        app.state.repo = repo if repo is not None else build_default_repo(app.state.settings)
        app.state.agent = agent if agent is not None else build_agent(get_llm(max_tokens=500), app.state.repo)
        yield

    app = FastAPI(title="Inventory agent API", version="0.1.0", lifespan=lifespan)

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception) -> JSONResponse:
        # A provider or database error never reaches the client. Its text stays in the server log.
        log.exception("unhandled error on %s", request.url.path)
        return JSONResponse(status_code=500, content={"detail": "internal error; the details are in the server log"})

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
        await run_in_threadpool(request.app.state.repo.log_chat, body.message, result["reply"], result["tools_called"])
        return ChatOut(**result)

    @app.get("/inventory/{sku}", dependencies=[Depends(require_api_key)])
    def get_inventory(sku: str, request: Request) -> dict[str, Any]:
        result = inventory.check_stock(request.app.state.repo, sku)
        if not result["ok"]:
            error = result["error"]
            raise HTTPException(status_code=TOOL_ERROR_STATUS[error["code"]], detail=error["message"])
        return result

    @app.post("/inventory", dependencies=[Depends(require_api_key)])
    async def upsert_inventory(body: ProductIn, request: Request) -> dict[str, Any]:
        # Reference data only. The stock ledger (stock_movements) is not touched by this route.
        await run_in_threadpool(request.app.state.repo.upsert_product, body)
        return {"ok": True, "sku": body.sku}

    return app
