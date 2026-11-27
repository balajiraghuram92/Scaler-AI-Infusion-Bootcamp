"""FastAPI app factory. Tests pass a ready container; a server start builds one from the environment.

A server start also runs the job worker as a background task. Tests call container.jobs.drain() instead.
"""

import asyncio
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import load_settings
from app.container import Container, build_container
from app.jobs import worker_loop
from app.routes_jobs import router as jobs_router
from app.routes_learning import router as learning_router
from app.routes_lessons import router as lessons_router
from app.routes_metrics import router as metrics_router
from app.routes_quiz import router as quiz_router
from app.routes_review import router as review_router
from app.routes_sessions import router as sessions_router


def create_app(container: Container | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        owned = container is None
        if owned:
            app.state.container = build_container(load_settings())
        worker = asyncio.create_task(worker_loop(app.state.container.jobs)) if owned else None
        try:
            yield
        finally:
            if worker is not None:
                worker.cancel()
            if owned:
                app.state.container.engine.dispose()

    app = FastAPI(title="Adaptive learning API", lifespan=lifespan)
    if container is not None:
        app.state.container = container  # set now, so ASGI test clients (no lifespan) work
    for router in (
        lessons_router, learning_router, sessions_router, review_router,
        jobs_router, quiz_router, metrics_router,
    ):
        app.include_router(router)

    @app.middleware("http")
    async def record_telemetry(request, call_next):
        started = time.perf_counter()
        response = await call_next(request)
        telemetry = app.state.container.telemetry
        telemetry.latency.observe((time.perf_counter() - started) * 1000)
        telemetry.counters.incr("requests")
        if response.status_code >= 500:
            telemetry.counters.incr("http_5xx")
        return response

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
