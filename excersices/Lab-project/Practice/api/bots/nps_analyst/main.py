"""App factory. Run with: uvicorn app.main:create_app --factory"""

import os

from fastapi import FastAPI
from langchain_core.language_models.chat_models import BaseChatModel

from bots.nps_analyst import config
from bots.nps_analyst.api import router
from bots.nps_analyst.core.checkpoint import build_checkpointer, checkpointer_kind
from bots.nps_analyst.core.llminfo import get_llm
from bots.nps_analyst.graph import build_graph
from bots.nps_analyst.memory import build_store
from bots.nps_analyst.store import PostgresRunStore, RunStore, create_schema, make_engine, make_session_factory


def create_app(
    model: BaseChatModel | None = None,
    writer_model: BaseChatModel | None = None,
    database_url: str | None = None,
    run_store: RunStore | None = None,
) -> FastAPI:
    """Build and return the FastAPI app backed by PostgreSQL (`PostgresRunStore` / `PostgresSaver`) or injected fakes."""
    if model is None:
        model = get_llm(max_tokens=500)
        writer_model = writer_model or get_llm(max_tokens=1500)
    if run_store is None:
        engine = make_engine(database_url or config.database_url())
        create_schema(engine)
        run_store = PostgresRunStore(make_session_factory(engine))

    kind = checkpointer_kind()
    pg_url = os.getenv("CHECKPOINT_URL", "").strip() if kind == "postgres" else ""
    checkpointer = build_checkpointer(kind, postgres_url=pg_url)

    app = FastAPI(title="NPS analyst", version="0.1.0")
    app.state.graph = build_graph(
        model,
        run_store,
        writer_model=writer_model,
        checkpointer=checkpointer,
        store=build_store(pg_url),
    )
    app.include_router(router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
