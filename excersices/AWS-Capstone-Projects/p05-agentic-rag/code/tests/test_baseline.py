"""Plain RAG baseline: no passages means no model call; passages mean one call on the plain role."""

from app.baseline import NOT_FOUND, plain_rag
from app.retrieval.memory_store import MemoryChunkStore
from tests.helpers import FIXTURE, OVERTIME_Q, CHESS_Q
from tests.scripted import RoleScriptedChatModel


def _store() -> MemoryChunkStore:
    from app.ingest.ingest import ingest_document
    from app.ingest.readers import MarkdownPageReader

    store = MemoryChunkStore()
    ingest_document(FIXTURE, MarkdownPageReader(), store)
    return store


def test_no_passages_returns_not_found_without_a_model_call():
    llm = RoleScriptedChatModel(responses=[], queues={})

    assert plain_rag(CHESS_Q, _store(), llm, top_k=3) == NOT_FOUND
    assert llm.roles_seen == []


def test_passages_go_to_one_model_call_and_its_text_comes_back():
    reply = "Overtime costs 5 credits per 15 minutes on a Mark II [p2-c1]."
    llm = RoleScriptedChatModel(responses=[], queues={"plain": [reply]})

    answer = plain_rag(OVERTIME_Q, _store(), llm, top_k=3)

    assert answer == reply
    assert llm.roles_seen == ["plain"]  # one call: no router, no graders, no web
