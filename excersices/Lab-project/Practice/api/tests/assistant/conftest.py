"""Locally scoped fixtures for offline assistant supervisor tests."""

import uuid
from pathlib import Path

import pytest
from langgraph.checkpoint.memory import MemorySaver
from langgraph.store.memory import InMemoryStore

from bots.assistant.schemas import IntentDecision
from bots.doc_rag.ingest import DATA_DIR, index_documents, load_directory
from bots.doc_rag.reranker import LLMReranker
from bots.doc_rag.retrieval import InMemoryChunkStore
from bots.doc_rag.service import RagService, SemanticCache
from bots.nps_analyst.tools import survey
from tests.assistant.fakes import ScriptedAssistantLLM
from tests.doc_rag.fakes import DeterministicFakeEmbeddings
from tests.investment_committee.fakes import standard_committee_rules
from tests.nps_analyst.fakes import InMemoryRunStore, standard_rules

NPS_FIXTURE = Path(__file__).resolve().parents[1] / "nps_analyst" / "fixtures" / "nps_survey_fictional.csv"


@pytest.fixture
def assistant_llm() -> ScriptedAssistantLLM:
    return ScriptedAssistantLLM(
        route_rules=[
            ("goa", IntentDecision(bot_id="trip-buddy", confidence=0.95, reason="trip destination")),
            ("hotel", IntentDecision(bot_id="trip-buddy", confidence=0.91, reason="stays search")),
            ("weather", IntentDecision(bot_id="trip-buddy", confidence=0.88, reason="travel forecast")),
            ("nps", IntentDecision(bot_id="nps-analyst", confidence=0.94, reason="NPS metric query")),
            ("detractor", IntentDecision(bot_id="nps-analyst", confidence=0.90, reason="detractor drivers")),
            ("revenue at risk", IntentDecision(bot_id="nps-analyst", confidence=0.92, reason="NPS revenue")),
            ("return", IntentDecision(bot_id="doc-rag", confidence=0.93, reason="store return policy")),
            ("shipping", IntentDecision(bot_id="doc-rag", confidence=0.90, reason="shipping policy")),
            ("warranty", IntentDecision(bot_id="doc-rag", confidence=0.89, reason="warranty policy")),
            ("ldg", IntentDecision(bot_id="investment-committee", confidence=0.96, reason="committee review")),
            ("buy", IntentDecision(bot_id="investment-committee", confidence=0.87, reason="position sizing")),
            ("unclear", IntentDecision(bot_id="trip-buddy", confidence=0.45, reason="low confidence")),
        ],
        chat_rules=[
            *standard_rules(),
            *standard_committee_rules(chair_decision="BUY", chair_confidence=85, judge_verdict="BUY"),
            ("Rank the candidate sources", '{"order": ["S1"]}'),
            ("using only the provided sources", "Returns are accepted within 30 days [S1]."),
        ],
    )


@pytest.fixture
def assistant_deps(monkeypatch: pytest.MonkeyPatch, assistant_llm: ScriptedAssistantLLM):
    monkeypatch.setenv("NPS_SURVEY_PATH", str(NPS_FIXTURE))
    survey._read.cache_clear()

    user_id = str(uuid.uuid4())
    chunk_store = InMemoryChunkStore(dim=768)
    fake_embed = DeterministicFakeEmbeddings(dim=768)
    docs = load_directory(DATA_DIR, tenant_id=user_id)
    index_documents(chunk_store, fake_embed, docs, "fake-embed-768")
    rag_service = RagService(
        store=chunk_store,
        embeddings=fake_embed,
        embedding_model="fake-embed-768",
        reranker=LLMReranker(assistant_llm),
        llm=assistant_llm,
        cache=SemanticCache(),
    )
    return {
        "user_id": user_id,
        "llm": assistant_llm,
        "nps_store": InMemoryRunStore(),
        "rag_service": rag_service,
        "committee_store": __import__("bots.investment_committee.store", fromlist=["InMemoryCommitteeStore"]).InMemoryCommitteeStore(),
        "checkpointer": MemorySaver(),
        "store": InMemoryStore(),
    }
