"""The semantic cache wired into RagService: a repeat is served without an LLM call, a deleted or edited
document drops its answers, a refusal is not cached, and an employee answer is never served to a public caller."""

from langchain_core.embeddings import DeterministicFakeEmbedding

from app.access import PUBLIC
from app.answer.cache import SemanticCache
from app.ingest.indexer import index_documents
from app.schemas import SourceDoc
from tests.fakes import TEST_MODEL, make_service

QUESTION = "How many days do I have to return an item?"
PUBLIC_ONLY = frozenset({PUBLIC})


def test_a_repeated_question_is_served_from_the_cache_without_an_llm_call(
    indexed_store, embeddings: DeterministicFakeEmbedding
) -> None:
    service, answer_llm, _ = make_service(
        indexed_store, embeddings, answer=lambda _p: "Items can be returned within 30 days [S1].", cache=SemanticCache()
    )
    first = service.ask("pinecrest", QUESTION)
    second = service.ask("pinecrest", QUESTION)
    assert first.cache_hit is False
    assert second.cache_hit is True
    assert second.answer == first.answer
    assert second.citations == first.citations
    assert len(answer_llm.seen) == 1  # the second answer made no generation call
    assert second.tokens_in == 0 and str(second.cost_usd) == "0"
    assert second.trace_id != first.trace_id


def test_deleting_the_cited_document_drops_its_cached_answer(
    indexed_store, embeddings: DeterministicFakeEmbedding
) -> None:
    service, answer_llm, _ = make_service(
        indexed_store, embeddings, answer=lambda _p: "Items can be returned within 30 days [S1].", cache=SemanticCache()
    )
    first = service.ask("pinecrest", QUESTION)
    indexed_store.delete_document("pinecrest", first.citations[0].doc_id)
    after = service.ask("pinecrest", QUESTION)
    assert after.cache_hit is False
    assert len(answer_llm.seen) == 2  # the old answer was not reused


def test_a_refusal_is_not_cached(indexed_store, embeddings: DeterministicFakeEmbedding) -> None:
    service, answer_llm, _ = make_service(
        indexed_store, embeddings, answer=lambda _p: "Probably 30 days, I think.", cache=SemanticCache()
    )
    service.ask("pinecrest", QUESTION)
    second = service.ask("pinecrest", QUESTION)
    assert second.cache_hit is False
    assert second.grounded is False
    assert len(answer_llm.seen) == 2


def test_an_employee_answer_is_never_served_to_a_public_caller(
    store, embeddings: DeterministicFakeEmbedding
) -> None:
    salary = SourceDoc(
        tenant_id="pinecrest", doc_id="salary-bands", title="Salary bands",
        url="https://pinecrest.example/help/salary-bands", markdown="# Salary bands\nBand L5 pays 40 lakh a year.\n",
        access=["hr"],
    )
    index_documents(store, embeddings, [salary], TEST_MODEL)
    question = "What is the salary band for L5?"
    service, answer_llm, _ = make_service(
        store, embeddings, answer=lambda _p: "Band L5 pays 40 lakh a year [S1].", cache=SemanticCache()
    )
    hr = service.ask("pinecrest", question, groups=frozenset({"public", "hr"}))
    public = service.ask("pinecrest", question, groups=PUBLIC_ONLY)
    assert hr.grounded is True
    assert public.cache_hit is False
    assert public.grounded is False  # the public caller sees no salary chunk at all
