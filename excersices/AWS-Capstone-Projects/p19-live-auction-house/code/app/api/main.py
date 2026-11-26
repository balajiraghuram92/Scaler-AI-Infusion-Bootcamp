"""App factory.

Tests call create_app(container) with fakes. For a local server, read the environment with:
    uvicorn app.api.main:build_app --factory
"""

import os

from fastapi import FastAPI

from app.api.routes import router
from app.container import Container, build_container
from app.core.config import load_settings


def create_app(container: Container) -> FastAPI:
    app = FastAPI(title="Live Auction House (p19), backend core")
    app.state.container = container
    app.include_router(router)
    return app


def build_app() -> FastAPI:
    settings = load_settings(os.environ)
    return create_app(build_container(settings))
