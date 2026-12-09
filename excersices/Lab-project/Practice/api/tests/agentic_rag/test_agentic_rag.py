"""Offline tests for agentic_rag: doc_rag retriever reuse, rewrite cap=2, fallback, assistant routing."""

import json
import uuid
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.checkpoint.memory import MemorySaver
from langgraph.store.memory import InMemoryStore
from pydantic import Field, PrivateAttr

from bots.agentic_rag.graph import NOT_ENOUGH_EVIDENCE, build_agentic_rag_graph
from bots.agentic_rag.router import router as agentic_rag_router
from bots.assistant.graph import build_assistant_graph
from bots.assistant.schemas import IntentDecision
from bots.doc_rag.service import RagService
from core.users import User, get_current_user
from tests.assistant.fakes import ScriptedAssistantLLM


class SequencedAgenticLLM(BaseChatModel):
    """Cycles through scripted grader replies per call while handling rewriter and answerer roles."""

    grader_verdicts: list[str] = Field(default_factory=list)
    rewrite_query: str = "returns policy 30 days"
    answer_text: str = "Items may be returned within 30 days [S1]."
    _grade_idx: int = PrivateAttr(default=0)

    @property
    def _llm_type(self) -> str:
        return "sequenced-agentic-fake"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        prompt = "\n".join(str(m.content) for m in messages)
        if "ROLE:doc_grader" in prompt:
            verdict = (
                self.grader_verdicts[self._grade_idx]
                if self._grade_idx < len(self.grader_verdicts)
                else self.grader_verdicts[-1]
            )
            self._grade_idx += 1
            return ChatResult(generations=[ChatGeneration(message=AIMessage(content=verdict))])
        if "ROLE:query_rewriter" in prompt:
            return ChatResult(
                generations=[
                    ChatGeneration(
                        message=AIMessage(content=json.dumps({"query": self.rewrite_query, "reason": "broader terms"}))
                    )
                ]
            )
        if "ROLE:agentic_answer" in prompt:
            return ChatResult(generations=[ChatGeneration(message=AIMessage(content=self.answer_text))])
        raise AssertionError(f"Unmatched prompt: {prompt[:120]}")


def _parse_sse(text: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for block in text.split("\n\n"):
        for line in block.splitlines():
            if line.startswith("data:"):
                events.append(json.loads(line[5:].strip()))
    return events


def test_direct_grade_pass_answers_with_citations(rag_service_for_agentic: RagService) -> None:
    llm = SequencedAgenticLLM(grader_verdicts=['{"verdict": "yes", "reason": "direct match"}'])
    graph = build_agentic_rag_graph(rag_service=rag_service_for_agentic, llm=llm)
    out = graph.invoke(
        {"message": "What is the return policy?"},
        {"configurable": {"thread_id": "ag-1", "user_id": "user-1"}},
    )
    assert out["grounded"] is True
    assert "[S1]" in out["reply"]
    assert out["trace"] == ["retrieve", "grade", "answer"]


def test_rewrite_then_succeed_within_retry_cap(rag_service_for_agentic: RagService) -> None:
    # First retrieve returns 4 candidates (top_k=4), all rejected -> rewrite #1 -> next pass accepts 1st chunk
    llm = SequencedAgenticLLM(
        grader_verdicts=[
            '{"verdict": "no"}',
            '{"verdict": "no"}',
            '{"verdict": "no"}',
            '{"verdict": "no"}',
            '{"verdict": "yes", "reason": "found after rewrite"}',
        ]
    )
    graph = build_agentic_rag_graph(rag_service=rag_service_for_agentic, llm=llm, top_k=4)
    out = graph.invoke(
        {"message": "Can I bring back gear?"},
        {"configurable": {"thread_id": "ag-2", "user_id": "user-1"}},
    )
    assert out["retries"] == 1
    assert out["grounded"] is True
    assert out["trace"] == ["retrieve", "grade", "rewrite", "retrieve", "grade", "answer"]


def test_max_two_retries_hits_not_enough_evidence_fallback(rag_service_for_agentic: RagService) -> None:
    llm = SequencedAgenticLLM(grader_verdicts=['{"verdict": "no", "reason": "irrelevant"}'])
    graph = build_agentic_rag_graph(rag_service=rag_service_for_agentic, llm=llm, top_k=2, max_retries=2)
    out = graph.invoke(
        {"message": "Unrelated quantum physics query"},
        {"configurable": {"thread_id": "ag-3", "user_id": "user-1"}},
    )
    assert out["retries"] == 2
    assert out["grounded"] is False
    assert out["reply"] == NOT_ENOUGH_EVIDENCE
    assert out["trace"].count("retrieve") == 3
    assert out["trace"][-1] == "fallback"


def test_uncited_answer_refuses_and_missing_user_id_fails(rag_service_for_agentic: RagService) -> None:
    llm = SequencedAgenticLLM(
        grader_verdicts=['{"verdict": "yes"}'],
        answer_text="Uncited answer without markers.",
    )
    graph = build_agentic_rag_graph(rag_service=rag_service_for_agentic, llm=llm)
    with pytest.raises(ValueError, match="user_id is required"):
        graph.invoke({"message": "returns"}, {"configurable": {"thread_id": "ag-nouser"}})

    out = graph.invoke(
        {"message": "returns"},
        {"configurable": {"thread_id": "ag-4", "user_id": "user-1"}},
    )
    assert out["grounded"] is False
    assert out["reply"] == NOT_ENOUGH_EVIDENCE


def test_agentic_rag_mount_and_assistant_routing(rag_service_for_agentic: RagService) -> None:
    llm = SequencedAgenticLLM(grader_verdicts=['{"verdict": "yes"}'])
    graph = build_agentic_rag_graph(rag_service=rag_service_for_agentic, llm=llm)
    user = User(user_id=uuid.uuid4(), display_name="RAG Tester", has_prefs=True, prefs={})

    # Direct bot SSE mount (uses user-1 docs for tenant check via custom user_id = user-1? Use uuid tenant)
    from bots.doc_rag.ingest import DATA_DIR, index_documents, load_directory

    docs = load_directory(DATA_DIR, tenant_id=str(user.user_id))
    index_documents(rag_service_for_agentic._ranker._store, rag_service_for_agentic._embeddings, docs, "fake-embed-768")

    app = FastAPI()
    app.state.agentic_rag_graph = graph
    app.include_router(agentic_rag_router, prefix="/api/bots/agentic-rag")
    app.dependency_overrides[get_current_user] = lambda: user
    client = TestClient(app)

    resp = client.post("/api/bots/agentic-rag/chat", json={"thread_id": "ag-sse", "message": "Returns window?"})
    assert resp.status_code == 200
    events = _parse_sse(resp.text)
    assert events[-1]["type"] == "done"
    assert "[S1]" in "".join(e["text"] for e in events if e["type"] == "token")

    # Assistant supervisor routing to agentic-rag
    from bots.investment_committee.store import InMemoryCommitteeStore
    from tests.nps_analyst.fakes import InMemoryRunStore

    asst_llm = ScriptedAssistantLLM(
        route_rules=[("multi-hop", IntentDecision(bot_id="agentic-rag", confidence=0.92, reason="adaptive search"))],
        chat_rules=[
            ("ROLE:doc_grader", '{"verdict": "yes"}'),
            ("ROLE:agentic_answer", "Adaptive answer [S1]."),
        ],
    )
    asst_graph = build_assistant_graph(
        llm=asst_llm,
        nps_store=InMemoryRunStore(),
        rag_service=rag_service_for_agentic,
        committee_store=InMemoryCommitteeStore(),
        checkpointer=MemorySaver(),
        store=InMemoryStore(),
    )
    import asyncio

    routed = asyncio.run(
        asst_graph.ainvoke(
            {"message": "Do a multi-hop check on returns and shipping"},
            {"configurable": {"thread_id": "asst-ag", "user_id": str(user.user_id)}},
        )
    )
    assert routed["active_bot"] == "agentic-rag"
    assert "Adaptive answer [S1]." in routed["reply"]
