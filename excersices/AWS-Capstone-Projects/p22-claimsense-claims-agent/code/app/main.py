"""FastAPI app factory. Run with: uvicorn app.main:create_app --factory

No module-level app object: importing this module must not read env or call the LLM (tests import it).
Durable state: claims live in SQLite (ClaimRepository) and graph checkpoints in a SQLite file (SqliteSaver), so a
server restart keeps waiting claims (DESIGN.md section 9, M4). Paths come from CLAIMSENSE_DB_PATH or the arguments.
"""

import os
import sqlite3
from pathlib import Path

from fastapi import FastAPI
from langchain_core.language_models import BaseChatModel
from langgraph.checkpoint.sqlite import SqliteSaver

from app.api.claims import router as claims_router
from app.auth import check_secret
from app.core.llminfo import get_llm
from app.domain.policy import load_policy
from app.domain.readers import DocumentReader
from app.graph.build import build_claim_graph
from app.graph.deps import Deps
from app.store import ClaimRepository


def create_app(
    llm: BaseChatModel | None = None,
    policy_path: Path | None = None,
    db_path: str | None = None,
    reader: DocumentReader | None = None,
    token_secret: str | None = None,
) -> FastAPI:
    """Missing config raises ValueError at startup (fail fast), not on the first claim.

    db_path ":memory:" (the default for tests) or a file. The claims and the graph checkpoints share that file.
    token_secret signs the bearer tokens; it defaults to CLAIMSENSE_TOKEN_SECRET and is refused when unset or short.
    """
    if token_secret is None:
        token_secret = os.environ.get("CLAIMSENSE_TOKEN_SECRET", "")
    secret = check_secret(token_secret)
    if llm is None:
        llm = get_llm()
    if policy_path is None:
        raw_path = os.environ.get("POLICY_PATH", "").strip()
        if not raw_path:
            raise ValueError("POLICY_PATH is not set")
        policy_path = Path(raw_path)
    if db_path is None:
        db_path = os.environ.get("CLAIMSENSE_DB_PATH", "").strip() or ":memory:"
    # reader=None is allowed: general claims still work, and a motor claim fails fast until a reader is passed in.
    deps = Deps(llm=llm, repo=ClaimRepository(db_path), policies=load_policy(policy_path), reader=reader)

    app = FastAPI(title="ClaimSense")
    app.state.deps = deps
    app.state.token_secret = secret
    checkpoint_conn = sqlite3.connect(db_path, check_same_thread=False)
    app.state.graph = build_claim_graph(deps, SqliteSaver(checkpoint_conn))
    app.include_router(claims_router, prefix="/api")

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
