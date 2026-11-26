"""FastAPI app factory. Run with: uvicorn app.main:create_app --factory

No module-level app object: importing this module must not read env or call the LLM (tests import it).
"""

import os
from pathlib import Path

from fastapi import FastAPI
from langchain_core.language_models import BaseChatModel
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver

from app.api.claims import router as claims_router
from app.core.llminfo import get_llm
from app.domain.policy import load_policy
from app.graph.build import build_claim_graph
from app.graph.deps import Deps
from app.store import ClaimRepository


def create_app(
    llm: BaseChatModel | None = None,
    policy_path: Path | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
) -> FastAPI:
    """Missing config raises ValueError at startup (fail fast), not on the first claim."""
    if llm is None:
        llm = get_llm()
    if policy_path is None:
        raw_path = os.environ.get("POLICY_PATH", "").strip()
        if not raw_path:
            raise ValueError("POLICY_PATH is not set")
        policy_path = Path(raw_path)
    deps = Deps(llm=llm, repo=ClaimRepository(), policies=load_policy(policy_path))

    app = FastAPI(title="ClaimSense")
    app.state.deps = deps
    # InMemorySaver loses state on restart. Production needs a Postgres checkpointer (DESIGN.md section 9).
    app.state.graph = build_claim_graph(deps, checkpointer or InMemorySaver())
    app.include_router(claims_router, prefix="/api")

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
