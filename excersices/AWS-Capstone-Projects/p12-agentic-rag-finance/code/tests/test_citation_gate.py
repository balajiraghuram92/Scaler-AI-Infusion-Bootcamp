"""Deterministic citation gate: every cited id must be a chunk id in the retrieved context, or the answer fails.
The answers are scripted, so these tests check the gate, not the quality of the answer."""

from app.config import RETRIEVAL_K
from app.evaluation.triad import TriadScores, aggregate, verdict
from app.ingest.chunking import chunk_corpus
from app.patterns import naive
from app.patterns.common import Run
from tests.fakes import DEFAULT_RESPONSES, ScriptedChatModel


def _chunk(docs, chunk_id):
    return next(c for c in chunk_corpus(docs) if c.chunk_id == chunk_id)


def _finish(retriever, model, answer_text, chunks):
    return Run("gate-test", "question", retriever, model).finish(answer_text, chunks)


def test_id_outside_the_retrieved_context_fails(docs, retriever, model):
    chunks = [_chunk(docs, "trade-surveillance-policy#1")]
    result = _finish(retriever, model, "Close in 2 days [made-up-policy#9].", chunks)
    assert result.unknown_citations == ["made-up-policy#9"]
    assert result.citations_valid is False


def test_real_policy_id_that_was_not_retrieved_still_fails(docs, retriever, model):
    # record-retention-policy#1 is in the corpus, but this answer was written from the surveillance chunk only.
    chunks = [_chunk(docs, "trade-surveillance-policy#1")]
    result = _finish(retriever, model, "Keep the record for 7 years [record-retention-policy#1].", chunks)
    assert result.unknown_citations == ["record-retention-policy#1"]
    assert result.citations_valid is False


def test_web_id_fails_when_no_web_result_was_retrieved(retriever, model):
    result = _finish(retriever, model, "The news says so [web:1].", [])
    assert result.unknown_citations == ["web:1"]


def test_ids_from_the_retrieved_context_pass(docs, retriever, model):
    chunks = [_chunk(docs, "trade-surveillance-policy#1"), _chunk(docs, "record-retention-policy#1")]
    text = "Close in 2 days [trade-surveillance-policy#1] and keep 7 years [record-retention-policy#1]."
    result = _finish(retriever, model, text, chunks)
    assert result.citations == ["trade-surveillance-policy#1", "record-retention-policy#1"]
    assert result.unknown_citations == []
    assert result.citations_valid


def test_abstention_without_citations_passes(retriever, model):
    result = _finish(retriever, model, "INSUFFICIENT_EVIDENCE: nothing found.", [])
    assert result.abstained is True
    assert result.citations_valid


def test_a_misspelt_id_is_still_read_and_fails(docs, retriever, model):
    chunks = [_chunk(docs, "trade-surveillance-policy#1")]
    result = _finish(retriever, model, "Close in 2 days [Trade-Surveillance-Policy#1].", chunks)
    assert result.unknown_citations == ["Trade-Surveillance-Policy#1"]


def test_pattern_answer_with_an_invented_id_fails(case, retriever):
    model = ScriptedChatModel(responses={**DEFAULT_RESPONSES, "answer": "Close in 2 days [made-up-policy#9]."})
    result = naive.answer(case.question, retriever, model)
    assert result.unknown_citations == ["made-up-policy#9"]
    assert result.citations_valid is False


def test_pattern_answer_citing_its_top_hit_passes(case, retriever):
    top = retriever.retrieve(case.question, k=RETRIEVAL_K)[0].chunk.chunk_id
    model = ScriptedChatModel(responses={**DEFAULT_RESPONSES, "answer": f"Close in 2 days [{top}]."})
    result = naive.answer(case.question, retriever, model)
    assert result.citations == [top]
    assert result.citations_valid


def test_failed_gate_fails_the_verdict_even_when_the_judges_pass(retriever, model):
    passing = aggregate(TriadScores(context_relevance=0.9, groundedness=0.9, answer_relevance=0.9))
    bad = _finish(retriever, model, "Close in 2 days [made-up-policy#9].", [])
    good = _finish(retriever, model, "INSUFFICIENT_EVIDENCE: nothing found.", [])
    # "2" is in no retrieved context (there are none), so the figure gate also fails. Both gates are named.
    assert verdict(bad, passing) == ("citations", "figures")
    assert verdict(good, passing) == ()


def test_a_number_in_no_retrieved_context_fails_the_figure_gate(docs, retriever, model):
    chunks = [_chunk(docs, "trade-surveillance-policy#1")]
    # The surveillance policy never says 7, so an answer that says "7 business days" has an unsupported figure.
    result = _finish(retriever, model, "Escalate within 7 business days [trade-surveillance-policy#1].", chunks)
    assert result.unsupported_figures == ["7"]
    assert result.citations_valid  # the citation is real; only the figure is unsupported
    passing = aggregate(TriadScores(context_relevance=0.9, groundedness=0.9, answer_relevance=0.9))
    assert verdict(result, passing) == ("figures",)
