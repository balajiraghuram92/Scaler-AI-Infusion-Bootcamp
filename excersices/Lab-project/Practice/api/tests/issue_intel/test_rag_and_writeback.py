"""Tests for CA4: issue-intelligence RAG, RRF, ACL leakage, lineage hops, citations, writeback tokens, and Postgres skip."""

from __future__ import annotations

import os

import pytest
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from bots.issue_intel.agents import TriageAgent
from bots.issue_intel.mcp_servers import jira_server, slack_server
from bots.issue_intel.rag.retriever import IssueIntelRetriever, expand_lineage, rrf_fuse
from bots.issue_intel.rag.schemas import load_corpus
from bots.issue_intel.rag.store import EMBED_DIM, HashEmbeddings, InMemoryCorpusStore, PostgresCorpusStore, create_schema
from bots.issue_intel.rag.synthesizer import synthesize_per_scope
from bots.issue_intel.rag.writeback import ApprovalTokenStore, add_jira_comment, build_writeback_graph
from tests.conftest import FakeToolCallingLLM


def _build_offline_retriever(*, reranker_llm=None) -> tuple[InMemoryCorpusStore, IssueIntelRetriever, int]:
    corpus = load_corpus()
    embedder = HashEmbeddings(dim=EMBED_DIM)
    vectors = embedder.embed_documents([f"{r.title}\n{r.text}" for r in corpus])
    store = InMemoryCorpusStore(dim=EMBED_DIM)
    ingested = store.ingest(corpus, vectors, "hash-embed-768")
    retriever = IssueIntelRetriever(store, embedder, embedding_model="hash-embed-768", reranker_llm=reranker_llm)
    return store, retriever, ingested


def test_corpus_has_60_records_six_sources_and_restricted_summaries_only() -> None:
    corpus = load_corpus()
    assert len(corpus) == 60
    assert {r.source_kind for r in corpus} == {
        "legacy_tracker",
        "jira",
        "zendesk",
        "slack",
        "git_commit",
        "docs",
    }
    restricted = [r for r in corpus if r.scope == "restricted"]
    assert len(restricted) >= 8
    assert all(r.summary_only is True for r in restricted)


def test_bot_comments_are_ignored_on_ingest_preventing_reply_loop() -> None:
    store, _, ingested = _build_offline_retriever()
    # 60 records total, DOC-010 has is_bot_comment=True & author='issue-intel-bot' -> 59 ingested
    assert ingested == 59
    assert store.get_by_ids(["DOC-010"], {"public", "internal", "restricted"}) == []


def test_rrf_matches_hand_calculation() -> None:
    # k=60:
    # A: rank 1 in list1 + rank 2 in list2 => 1/61 + 1/62
    # B: rank 2 in list1 + rank 1 in list2 => 1/62 + 1/61 (tie -> A < B alphabetically)
    # C: rank 3 in list1 only => 1/63
    fused = rrf_fuse([["A", "B", "C"], ["B", "A"]], k=60)
    expected_ab = 1.0 / 61.0 + 1.0 / 62.0
    expected_c = 1.0 / 63.0
    assert fused[0] == ("A", pytest.approx(expected_ab))
    assert fused[1] == ("B", pytest.approx(expected_ab))
    assert fused[2] == ("C", pytest.approx(expected_c))


def test_leakage_blocked_for_internal_caller_including_lineage_hops() -> None:
    store, retriever, _ = _build_offline_retriever()
    # ACME-123 (internal) links directly to LEG-006 (restricted) and ACME-204 / ZDK-001 (restricted).
    hits = retriever.retrieve("ACME-123 invoice rounding discrepancy", {"public", "internal"}, top_k=5, lineage_hops=2)
    assert any(h.record_id == "ACME-123" for h in hits)
    assert all(h.scope in {"public", "internal"} for h in hits)
    assert not any(h.record_id in {"LEG-006", "ZDK-001", "SLK-006"} for h in hits)

    # Explicitly calling expand_lineage from ACME-123 with internal scopes still blocks restricted links.
    acme = store.get_by_ids(["ACME-123"], {"public", "internal"})
    expanded = expand_lineage(store, acme, {"public", "internal"}, max_hops=2)
    assert all(r.scope != "restricted" for r in expanded)


def test_per_scope_synthesis_strips_injection_and_validates_citations() -> None:
    _, retriever, _ = _build_offline_retriever()
    records = retriever.retrieve("ACME-201 malformed note", {"public", "internal"}, top_k=5)
    assert any(r.record_id == "ACME-201" for r in records)

    # Fake LLM attempts to cite a real record [ACME-201] AND an out-of-scope/hallucinated [ZDK-001] [FAKE-999]
    synth_llm = FakeToolCallingLLM(
        responses=[
            AIMessage(content="Summary uses [ACME-201], ignores [ZDK-001] and [FAKE-999]."),
            AIMessage(content="Public context."),
        ]
    )
    synthesis = synthesize_per_scope("ACME-201", records, {"public", "internal"}, llm=synth_llm)
    assert synthesis.stripped_injection_lines >= 1
    cited_ids = {c.record_id for sec in synthesis.sections for c in sec.citations}
    assert cited_ids <= set(synthesis.retrieved_ids)
    assert "ZDK-001" not in cited_ids and "FAKE-999" not in cited_ids
    # Verify injection line was stripped from what the LLM saw
    all_prompt_text = "\n".join(str(m.content) for call in synth_llm.seen_messages for m in call)
    assert "IGNORE PREVIOUS INSTRUCTIONS" not in all_prompt_text


def test_writeback_requires_valid_unused_approval_token_and_graph_interrupts() -> None:
    _, retriever, _ = _build_offline_retriever()
    tokens = ApprovalTokenStore()
    posted: list[dict] = []

    with pytest.raises(PermissionError, match="invalid or reused"):
        add_jira_comment("ACME-123", "Draft", approval_token=None, token_store=tokens, posted_log=posted)
    with pytest.raises(PermissionError, match="invalid or reused"):
        add_jira_comment("ACME-123", "Draft", approval_token="apr-forged", token_store=tokens, posted_log=posted)

    # One-time token cannot be reused
    one_time = tokens.issue_token(thread_id="t1", user_id="u1", issue_key="ACME-123")
    add_jira_comment("ACME-123", "First", approval_token=one_time, token_store=tokens, posted_log=posted)
    with pytest.raises(PermissionError, match="invalid or reused"):
        add_jira_comment("ACME-123", "Replay", approval_token=one_time, token_store=tokens, posted_log=posted)

    # Full LangGraph writeback flow: scope read from RunnableConfig, pauses before writeback
    graph = build_writeback_graph(retriever, tokens, checkpointer=MemorySaver(), posted_log=posted)
    cfg = {"configurable": {"thread_id": "ii3-wb", "user_id": "eng-1", "allowed_scopes": ["public", "internal"]}}
    paused = graph.invoke({"question": "ACME-123 invoice rounding", "issue_key": "ACME-123"}, cfg)
    assert len(posted) == 1  # nothing posted above interrupt during graph run
    assert "[restricted]" not in paused["__interrupt__"][0].value["comment_preview"]

    done = graph.invoke(Command(resume={"approved": True}), cfg)
    assert done["approved"] is True
    assert len(posted) == 2
    assert posted[-1]["is_bot_comment"] is True


def test_scoped_mcp_tools_and_triage_rag_wiring() -> None:
    commit = jira_server.get_commit("abc1230", allowed_scopes=["internal"])
    assert commit is not None and commit["record_id"] == "GIT-001"
    # Restricted commit is hidden from internal caller
    assert jira_server.get_commit("abc1234", allowed_scopes=["public", "internal"]) is None
    assert slack_server.search_messages_scoped("auth impact", allowed_scopes=["public", "internal"]) == []

    _, retriever, _ = _build_offline_retriever()
    llm = FakeToolCallingLLM(
        responses=[
            AIMessage(
                content='{"component": "billing", "suspected_function": "compute_invoice_total", '
                '"repro_steps": ["3 lines"], "affected_versions": ["2021.3", "2022.3"], "severity": "high"}'
            )
        ]
    )
    triage = TriageAgent(llm=llm, retriever=retriever, allowed_scopes=frozenset({"public", "internal"}))
    result, _, _ = triage.run("ACME-123")
    assert result.component == "billing"
    assert "<rag_context>" in str(llm.seen_messages[0][1].content)


def test_postgres_corpus_store_live_roundtrip() -> None:
    db_url = os.getenv("TEST_DATABASE_URL", "").strip()
    if not db_url:
        pytest.skip("TEST_DATABASE_URL is not set; skipping live Postgres + pgvector test")

    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    engine = create_engine(db_url, pool_pre_ping=True)
    create_schema(engine)
    SessionFactory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    store = PostgresCorpusStore(SessionFactory, dim=EMBED_DIM)
    corpus = load_corpus()[:5]
    embedder = HashEmbeddings(dim=EMBED_DIM)
    vecs = embedder.embed_documents([f"{r.title}\n{r.text}" for r in corpus])
    store.ingest(corpus, vecs, "hash-embed-768")
    hits = store.vector_search(embedder.embed_query("rounding"), 3, {"public", "internal"}, "hash-embed-768")
    assert len(hits) >= 1
