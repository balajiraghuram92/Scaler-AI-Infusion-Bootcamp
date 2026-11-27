"""App factory. Run with: uvicorn app.main:create_app --factory"""

import os

from fastapi import FastAPI
from langchain_core.language_models.chat_models import BaseChatModel

from app import config
from app.api import router
from app.core.checkpoint import build_checkpointer, checkpointer_kind
from app.core.llminfo import get_llm
from app.memory import build_store
from app.graph import build_graph
from app.store import create_schema, make_engine, make_session_factory


def create_app(model: BaseChatModel | None = None, writer_model: BaseChatModel | None = None,
               database_url: str | None = None) -> FastAPI:
    if model is None:  # production path: real models, fail fast on missing config
        model = get_llm(max_tokens=500)
        writer_model = writer_model or get_llm(max_tokens=1500)
    engine = make_engine(database_url or config.database_url())
    create_schema(engine)

    app = FastAPI(title="NPS analyst", version="0.1.0")
    # Checkpointer and memory store come from env (CHECKPOINTER). Postgres also backs the store.
    kind = checkpointer_kind()
    pg_url = os.getenv("CHECKPOINT_URL", "").strip() if kind == "postgres" else ""
    checkpointer = build_checkpointer(kind)
    app.state.graph = build_graph(model, make_session_factory(engine), writer_model=writer_model,
                                  checkpointer=checkpointer, store=build_store(pg_url))
    app.include_router(router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
