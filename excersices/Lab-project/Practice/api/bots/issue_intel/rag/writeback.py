"""Human-approved Jira write-back gated by one-time approval tokens (never issued by the LLM)."""

from __future__ import annotations

import secrets
from typing import Any, TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from bots.issue_intel.rag.retriever import IssueIntelRetriever
from bots.issue_intel.rag.schemas import Scope
from bots.issue_intel.rag.synthesizer import synthesize_per_scope

DEFAULT_SCOPES: frozenset[Scope] = frozenset({"public"})


class ApprovalTokenStore:
    """In-memory one-time token store; tokens are issued ONLY on human interrupt() resume."""

    def __init__(self) -> None:
        self._active: dict[str, dict[str, str]] = {}
        self._used: set[str] = set()

    def issue_token(self, *, thread_id: str, user_id: str, issue_key: str) -> str:
        token = f"apr-{secrets.token_urlsafe(16)}"
        self._active[token] = {"thread_id": thread_id, "user_id": user_id, "issue_key": issue_key}
        return token

    def consume_token(self, token: str | None, *, issue_key: str | None = None) -> bool:
        # PATCH-POINT CA4-c: approval-token check — require a valid unused one-time token.
        if not token or token in self._used or token not in self._active:
            return False
        meta = self._active[token]
        if issue_key is not None and meta["issue_key"] != issue_key:
            return False
        del self._active[token]
        self._used.add(token)
        return True


def add_jira_comment(
    issue_key: str,
    comment: str,
    *,
    approval_token: str | None,
    token_store: ApprovalTokenStore,
    posted_log: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """MCP write tool: posts a Jira comment ONLY when presented with an unused human-issued token."""
    if not token_store.consume_token(approval_token, issue_key=issue_key):
        raise PermissionError(f"add_jira_comment refused for {issue_key}: invalid or reused approval token")
    entry = {
        "issue_key": issue_key,
        "comment": comment,
        "author": "issue-intel-bot",
        "is_bot_comment": True,
    }
    if posted_log is not None:
        posted_log.append(entry)
    return entry


class WritebackState(TypedDict, total=False):
    question: str
    issue_key: str
    synthesis: dict[str, Any]
    approved: bool
    posted_comment: dict[str, Any] | None
    reply: str


def _scopes_from_config(config: RunnableConfig) -> frozenset[Scope]:
    configurable = config.get("configurable") or {}
    raw = configurable.get("allowed_scopes")
    if not raw:
        return DEFAULT_SCOPES
    valid = {"public", "internal", "restricted"}
    return frozenset(s for s in raw if s in valid) or DEFAULT_SCOPES  # type: ignore[return-value]


def build_writeback_graph(
    retriever: IssueIntelRetriever,
    token_store: ApprovalTokenStore,
    *,
    synthesis_llm: BaseChatModel | None = None,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
    posted_log: list[dict[str, Any]] | None = None,
) -> Any:
    """Compile `retrieve_and_synthesize -> review_and_writeback(interrupt)` with scope from RunnableConfig."""

    def retrieve_and_synthesize(state: WritebackState, config: RunnableConfig) -> dict[str, Any]:
        scopes = _scopes_from_config(config)
        question = state["question"]
        records = retriever.retrieve(question, scopes, top_k=5, lineage_hops=1)
        synthesis = synthesize_per_scope(question, records, scopes, llm=synthesis_llm)
        return {"synthesis": synthesis.model_dump(mode="json")}

    def review_and_writeback(state: WritebackState, config: RunnableConfig) -> dict[str, Any]:
        # Pure computation above interrupt(): no token issuance or Jira write before human approval!
        synthesis = state["synthesis"]
        issue_key = state["issue_key"]
        comment_preview = "\n\n".join(
            f"[{sec['scope']}] {sec['summary']}" for sec in synthesis.get("sections", [])
        )
        decision = interrupt({"issue_key": issue_key, "comment_preview": comment_preview, "synthesis": synthesis})
        if not isinstance(decision, dict) or not decision.get("approved"):
            return {"approved": False, "posted_comment": None, "reply": "Write-back rejected by reviewer."}

        configurable = config.get("configurable") or {}
        thread_id = str(configurable.get("thread_id", "default"))
        user_id = str(configurable.get("user_id", "reviewer"))
        token = token_store.issue_token(thread_id=thread_id, user_id=user_id, issue_key=issue_key)
        posted = add_jira_comment(
            issue_key,
            comment_preview,
            approval_token=token,
            token_store=token_store,
            posted_log=posted_log,
        )
        return {"approved": True, "posted_comment": posted, "reply": f"Posted approved summary to {issue_key}."}

    builder = StateGraph(WritebackState)
    builder.add_node("retrieve_and_synthesize", retrieve_and_synthesize)
    builder.add_node("review_and_writeback", review_and_writeback)
    builder.add_edge(START, "retrieve_and_synthesize")
    builder.add_edge("retrieve_and_synthesize", "review_and_writeback")
    builder.add_edge("review_and_writeback", END)
    return builder.compile(checkpointer=checkpointer)
