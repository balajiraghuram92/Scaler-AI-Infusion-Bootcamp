"""App factory. Run with: uvicorn app.main:create_app --factory"""

from fastapi import FastAPI


def create_app() -> FastAPI:
    """Build and return the Phase 0 FastAPI app (no DB/LLM wiring yet)."""
    app = FastAPI(title="NPS analyst", version="0.1.0")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
