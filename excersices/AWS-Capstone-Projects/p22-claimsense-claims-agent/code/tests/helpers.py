"""Shared test helpers. Fictional fixtures, a scripted fake model, no network.

Import order: only the standard library and langchain_core at module level. App modules are imported inside the
functions that need them, so a Phase 1 test collects when only Phase 1 files exist (PHASES.md).
"""

import json
from pathlib import Path
from typing import Any

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

FIXTURES = Path(__file__).parent / "fixtures"
POLICY_PATH = FIXTURES / "policy.json"
CLAIMS_PATH = FIXTURES / "claims.json"
REVIEWER_ID = "33333333-3333-4333-8333-333333333333"  # a reviewer who owns none of the fixture claims
TEST_TOKEN_SECRET = "test-only-secret-never-used-in-production-0123"  # 46 characters, passed to create_app
CLAIM_FIELDS = (
    "policy_id",
    "incident_date",
    "incident_description",
    "vehicle_class",
    "vehicle_age_years",
    "claimed_amount",
    "documents",
)


def bearer(user_id: str, role: str = "claimant", ttl_seconds: int = 3600) -> dict[str, str]:
    """Headers with a token signed by TEST_TOKEN_SECRET. The only way a test names a caller (app/auth.py)."""
    from uuid import UUID

    from app.auth import issue_token

    token = issue_token(TEST_TOKEN_SECRET, UUID(user_id), role, ttl_seconds)
    return {"Authorization": f"Bearer {token}"}


def load_claims() -> list[dict[str, Any]]:
    return json.loads(CLAIMS_PATH.read_text(encoding="utf-8"))["claims"]


def claim_by_id(claim_id: str) -> dict[str, Any]:
    for claim in load_claims():
        if claim["claim_id"] == claim_id:
            return claim
    raise KeyError(claim_id)


def claim_input(fixture: dict[str, Any]) -> dict[str, Any]:
    """Only the fields a client may send. user_id and expectations are stripped."""
    return {key: fixture[key] for key in CLAIM_FIELDS}


def scripted_reply(fixture: dict[str, Any]) -> str:
    return json.dumps(fixture["scripted_coverage"])


def fake_llm(*replies: str) -> GenericFakeChatModel:
    """One reply per model call, in order. Retries need extra replies."""
    return GenericFakeChatModel(messages=iter([AIMessage(content=reply) for reply in replies]))


def make_deps(llm: GenericFakeChatModel, db_path: str = ":memory:"):
    from app.domain.policy import load_policy
    from app.graph.deps import Deps
    from app.store import ClaimRepository

    return Deps(llm=llm, repo=ClaimRepository(db_path), policies=load_policy(POLICY_PATH))


def make_graph(deps, checkpointer=None, db_path: str = ":memory:"):
    import sqlite3

    from langgraph.checkpoint.sqlite import SqliteSaver

    from app.graph.build import build_claim_graph

    saver = checkpointer or SqliteSaver(sqlite3.connect(db_path, check_same_thread=False))
    return build_claim_graph(deps, saver)


def config_for(fixture: dict[str, Any]) -> dict[str, Any]:
    return {"configurable": {"thread_id": fixture["claim_id"], "user_id": fixture["user_id"]}}


def reviewer_config_for(fixture: dict[str, Any]) -> dict[str, Any]:
    """A reviewer's resume: the thread is the claim, and the actor is the reviewer, not the owner."""
    return {"configurable": {"thread_id": fixture["claim_id"], "user_id": REVIEWER_ID}}


def start_claim(graph, deps, fixture: dict[str, Any]) -> dict[str, Any]:
    """Create the repository row, then run the graph the way the API does."""
    deps.repo.create(claim_id=fixture["claim_id"], user_id=fixture["user_id"], claim=claim_input(fixture))
    return graph.invoke({"claim_id": fixture["claim_id"], "claim": claim_input(fixture)}, config_for(fixture))
