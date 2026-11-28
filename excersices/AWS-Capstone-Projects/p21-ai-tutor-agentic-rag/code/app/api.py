"""FastAPI app: X-User-Id dependency, SSE chat, notes and thread endpoints.

Config is read in the lifespan, so importing this module needs no env vars.
No `from __future__ import annotations` here: FastAPI reads the signatures at runtime.
"""

import asyncio
import re
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import create_engine

from app.core.config import load_settings
from app.core.llminfo import get_embeddings, get_llm
from app.graph.nodes import Deps
from app.agent.site import load_site_from_env
from app.graph.tutor import USER_ID_RE, build_tutor_graph, scoped_thread_id
from app.ingest.ingest import ingest_dir, ingest_text
from app.retrieval.pg_store import PgVectorStore
from app.site_api import router as site_router
from app.stream import lock_for, turn_events

MAX_MESSAGE_CHARS = 2000
MAX_NOTE_BYTES = 50_000
NOTE_NAME_RE = re.compile(r"^[A-Za-z0-9_.\-]{1,100}\.md$")


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)
    thread_id: str | None = Field(default=None, max_length=64)


class NoteIn(BaseModel):
    source: str = Field(min_length=4, max_length=104)
    text: str = Field(min_length=1)


def get_current_user(x_user_id: Annotated[str | None, Header()] = None) -> str:
    """The only place user_id enters the system. Format-checked. Never read from the body."""
    if not x_user_id or not USER_ID_RE.fullmatch(x_user_id):
        raise HTTPException(status_code=401, detail="missing or malformed X-User-Id header")
    return x_user_id


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = load_settings()  # ValueError names any missing variable
    embedder = get_embeddings(settings.embed_dim)
    store = PgVectorStore(create_engine(settings.database_url), settings.embed_dim)
    store.ensure_schema()
    ingest_dir(settings.corpus_dir, store=store, embedder=embedder)
    app.state.settings = settings
    app.state.embedder = embedder
    app.state.store = store
    app.state.graph = build_tutor_graph(Deps(llm=get_llm(), embedder=embedder, store=store))
    app.state.locks = {}  # one asyncio.Lock per scoped thread id
    app.state.site = load_site_from_env()  # docs tutor (site scope): needs DATABASE_URL and the KB
    yield


app = FastAPI(title="AI tutor with agentic RAG", lifespan=lifespan)
app.include_router(site_router)  # /api/tools and /api/chat (site scope)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/tutor/chat")
async def chat(
    body: ChatIn,
    request: Request,
    user_id: Annotated[str, Depends(get_current_user)],
) -> StreamingResponse:
    state = request.app.state
    client_thread = (body.thread_id or "").strip() or uuid.uuid4().hex
    key = scoped_thread_id(user_id, client_thread)
    config = {"configurable": {"thread_id": key, "user_id": user_id}}
    events = turn_events(state, body.message, config, client_thread, lock_for(state, key))
    return StreamingResponse(events, media_type="text/event-stream")


@app.post("/tutor/notes", status_code=201)
async def add_note(
    body: NoteIn,
    request: Request,
    user_id: Annotated[str, Depends(get_current_user)],
) -> dict[str, int]:
    if not NOTE_NAME_RE.fullmatch(body.source):
        raise HTTPException(status_code=422, detail="source must be a .md file name with no folders")
    if len(body.text.encode("utf-8")) > MAX_NOTE_BYTES:
        raise HTTPException(status_code=422, detail="note is over 50 KB")
    state = request.app.state
    count = await asyncio.to_thread(
        ingest_text,
        body.source,
        body.text,
        store=state.store,
        embedder=state.embedder,
        owner_id=user_id,
    )
    return {"chunks": count}


@app.get("/tutor/notes")
async def list_notes(
    request: Request,
    user_id: Annotated[str, Depends(get_current_user)],
) -> dict[str, list[dict[str, str]]]:
    rows = await asyncio.to_thread(request.app.state.store.owned_sections, user_id)
    return {"notes": [{"source": source, "section": section} for source, section in rows]}


@app.get("/tutor/threads/{thread_id}")
async def get_thread(
    thread_id: str,
    request: Request,
    user_id: Annotated[str, Depends(get_current_user)],
) -> dict[str, list[dict[str, str]]]:
    key = scoped_thread_id(user_id, thread_id)
    config = {"configurable": {"thread_id": key, "user_id": user_id}}
    snapshot = await request.app.state.graph.aget_state(config)
    return {"history": snapshot.values.get("history", [])}
