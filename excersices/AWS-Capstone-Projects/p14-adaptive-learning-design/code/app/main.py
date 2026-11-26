"""FastAPI app factory. Tests pass a ready container; a server start builds one from the environment."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import load_settings
from app.container import Container, build_container
from app.routes_learning import router as learning_router
from app.routes_lessons import router as lessons_router
from app.routes_review import router as review_router


def create_app(container: Container | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if container is None:
            app.state.container = build_container(load_settings())
        try:
            yield
        finally:
            if container is None:
                app.state.container.engine.dispose()

    app = FastAPI(title="Adaptive learning API", lifespan=lifespan)
    if container is not None:
        app.state.container = container  # set now, so ASGI test clients (no lifespan) work
    app.include_router(lessons_router)
    app.include_router(learning_router)
    app.include_router(review_router)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
