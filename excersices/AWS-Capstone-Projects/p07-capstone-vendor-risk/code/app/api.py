"""HTTP API for the vendor risk assessor (v1).

Identity comes only from the X-User-Id header. The body cannot carry a user id (extra fields are rejected).
Reviews are held in memory, so a restart loses them; DESIGN.md section 7 says what that means.
Run from code/:  uvicorn app.api:app
"""

import uuid
from collections.abc import Callable
from typing import Any, Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from langgraph.checkpoint.memory import MemorySaver
from pydantic import BaseModel, ConfigDict, Field

from app.config import (
    as_of_from_env,
    budget_from_env,
    policy_owner_from_env,
    require_live_model,
    reviewer_ids,
    run_mode,
    user_groups_from_env,
)
from app.core.llminfo import get_llm
from app.graph.offline import NullChatModel
from app.graph.orchestrate import build_review_graph, resume_review, run_review
from app.policy.loader import load_policy_store
from app.policy.store import InMemoryPolicyStore
from app.research.search import StubSearchClient, TavilySearchClient
from app.schemas import Requirement, RiskReview, Vendor
from app.site.access import groups_for


class ReviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    vendor: Vendor
    requirements: list[Requirement] = Field(min_length=1, max_length=50)
    answers: dict[str, dict[str, Literal["yes", "no"]]] = Field(default_factory=dict)


class ResumeIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: Literal["approved", "rejected"]
    payload_hash: str = Field(min_length=64, max_length=64)


def default_graph() -> Any:
    """Offline by default: no model and no web, so every finding is unknown and the review pauses.
    Live mode needs the model variables, and TavilySearchClient fails fast without its key.
    The policy library loads only when VENDOR_POLICY_OWNER is set (27 Nov); it belongs to that one user id."""
    budget = budget_from_env()
    if run_mode() == "offline":
        model: Any = NullChatModel()
        search: Any = StubSearchClient({})
    else:
        require_live_model()
        model = get_llm(max_tokens=500)
        search = TavilySearchClient()
    owner = policy_owner_from_env()
    return build_review_graph(
        model=model,
        policy_store=load_policy_store(owner) if owner else InMemoryPolicyStore(),
        search_client=search,
        budget=budget,
        as_of=as_of_from_env(),
        checkpointer=MemorySaver(),
    )


def _render(review_id: str, outcome: RiskReview | dict[str, Any]) -> dict[str, Any]:
    if isinstance(outcome, RiskReview):
        return {"review_id": review_id, "status": "complete", "review": outcome.model_dump(mode="json")}
    return {"review_id": review_id, "status": "paused", "approval": outcome}


def create_app(graph_factory: Callable[[], Any] = default_graph) -> FastAPI:
    graph = graph_factory()  # built once, at start-up: missing live config fails here, not on the first request
    records: dict[str, dict[str, Any]] = {}  # review_id -> {"user_id": requester, "body": rendered response}
    app = FastAPI(title="Vendor risk assessor (v1)")

    def caller(x_user_id: str | None = Header(default=None)) -> str:
        user_id = (x_user_id or "").strip()
        if not user_id:
            raise HTTPException(status_code=401, detail="X-User-Id header is required")
        return user_id

    def visible(review_id: str, user_id: str) -> dict[str, Any]:
        record = records.get(review_id)
        if record is None or (user_id != record["user_id"] and user_id not in reviewer_ids()):
            raise HTTPException(status_code=404, detail="review not found")  # same answer for missing and not yours
        return record

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "mode": run_mode()}

    @app.get("/me")
    def me(user_id: str = Depends(caller)) -> dict[str, Any]:
        """Who the server says the caller is. Groups and reviewer role come from server config, never from the request (S23)."""
        return {
            "user_id": user_id,
            "groups": groups_for(user_id, user_groups_from_env()),
            "reviewer": user_id in reviewer_ids(),
        }

    @app.post("/reviews")
    def create_review(body: ReviewIn, user_id: str = Depends(caller)) -> dict[str, Any]:
        review_id = str(uuid.uuid4())
        try:
            outcome = run_review(
                graph,
                user_id=user_id,
                thread_id=review_id,
                vendor=body.vendor,
                requirements=body.requirements,
                answers=body.answers,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        rendered = _render(review_id, outcome)
        records[review_id] = {"user_id": user_id, "body": rendered}
        return rendered

    @app.get("/reviews/{review_id}")
    def get_review(review_id: str, user_id: str = Depends(caller)) -> dict[str, Any]:
        return visible(review_id, user_id)["body"]

    @app.post("/reviews/{review_id}/resume")
    def resume(review_id: str, body: ResumeIn, user_id: str = Depends(caller)) -> dict[str, Any]:
        record = visible(review_id, user_id)
        if user_id not in reviewer_ids():
            raise HTTPException(status_code=403, detail="only a configured reviewer can decide a review")
        if user_id == record["user_id"]:
            raise HTTPException(status_code=403, detail="the requester cannot approve their own review")
        if record["body"]["status"] != "paused":
            raise HTTPException(status_code=409, detail="review is not waiting for approval")
        try:
            outcome = resume_review(
                graph,
                user_id=user_id,
                thread_id=review_id,
                reviewer_id=user_id,
                decision=body.decision,
                payload_hash=body.payload_hash,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        rendered = _render(review_id, outcome)
        record["body"] = rendered  # a refused decision re-pauses, so GET must show the newest pause
        if rendered["status"] == "paused" and rendered["approval"].get("refused"):
            raise HTTPException(status_code=409, detail=rendered["approval"]["refused"])
        return rendered

    return app


app = create_app()
