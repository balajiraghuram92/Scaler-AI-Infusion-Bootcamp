"""The site's fictional Acme corpus (10-K excerpt, Q3 call, risk policy): its numbers are in the fixtures, and the
keyword and routing behaviour the site describes holds on it. Offline; the model is scripted."""

from langchain_core.embeddings import DeterministicFakeEmbedding

from app.ingest.chunking import chunk_corpus
from app.patterns import run_pattern
from app.retrieval.build import build_retriever
from app.retrieval.store import InMemoryChunkStore
from tests.fakes import DEFAULT_RESPONSES, ScriptedChatModel


def _all_text(docs) -> str:
    return "\n".join(doc.text for doc in docs)


def test_the_three_site_documents_are_loaded_with_their_domains(acme_docs):
    assert {doc.doc_id: doc.domain for doc in acme_docs} == {
        "acme_10k_excerpt": "annual_report_10k",
        "acme_earnings_call_q3": "q3_earnings_call",
        "firm_risk_policy": "firm_risk_policy",
    }


def test_the_site_figures_are_in_the_fixtures(acme_docs):
    text = _all_text(acme_docs)
    for figure in ["612.4", "43.1%", "96.3", "1.92", "498.0", "307.4", "119.8", "1.23", "1.62",
                   "1.18", "1.58", "1.25", "41%", "3.0x", "1.00", "40%"]:
        assert figure in text, figure


def test_quick_ratio_keyword_search_finds_policy_clause_2_1(acme_docs):
    chunks = chunk_corpus(acme_docs)
    store = InMemoryChunkStore()
    store.add(chunks, [[1.0]] * len(chunks))
    top, _score = store.keyword_search("quick ratio minimum", k=1, domains={"firm_risk_policy"})[0]
    assert "2.1 Quick ratio" in top.text


def test_routing_to_the_call_searches_only_that_domain(acme_docs, acme_case):
    retriever = build_retriever(acme_docs, DeterministicFakeEmbedding(size=32))
    route = '{"domains": ["q3_earnings_call"], "reason": "latest quarterly figure"}'
    model = ScriptedChatModel(responses={**DEFAULT_RESPONSES, "route": route})
    result = run_pattern("2-routing", acme_case.question, retriever, model)
    assert any(step.startswith("search[q3_earnings_call]") for step in result.steps)
    assert not any("firm_risk_policy" in step for step in result.steps if step.startswith("search["))
