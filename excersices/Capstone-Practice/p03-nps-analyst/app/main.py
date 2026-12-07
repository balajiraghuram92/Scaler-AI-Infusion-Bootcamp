"""App factory. Run with: uvicorn app.main:create_app --factory"""

from fastapi import FastAPI
from langchain_core.language_models.chat_models import BaseChatModel

from app import config
from app.api import router
from app.core.llminfo import get_llm
from app.graph import build_graph
from app.store import create_schema, make_engine, make_session_factory


def create_app(
    model: BaseChatModel | None = None,
    writer_model: BaseChatModel | None = None,
    database_url: str | None = None,
) -> FastAPI:
    """Build and return the FastAPI app with compiled NPS graph and SQLite/Postgres schema."""
    if model is None:
        model = get_llm(max_tokens=500)
        writer_model = writer_model or get_llm(max_tokens=1500)
    engine = make_engine(database_url or config.database_url())
    create_schema(engine)

    app = FastAPI(title="NPS analyst", version="0.1.0")
    app.state.graph = build_graph(model, make_session_factory(engine), writer_model=writer_model)
    app.include_router(router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
