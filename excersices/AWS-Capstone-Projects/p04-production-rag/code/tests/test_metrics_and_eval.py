"""Ranking metrics on a tiny known case, the extra metrics, and the offline evaluation runner."""

import math
from pathlib import Path

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

from app.evaluation.metrics import context_precision, ndcg_at_k, precision_at_k, recall_at_k, refusal_accuracy, reciprocal_rank
from app.evaluation.runner import dedupe, evaluate, load_cases
from tests.fakes import make_service

FIXTURE = Path(__file__).parent / "fixtures" / "eval_questions.json"
RANKED = ["a", "x", "b"]
RELEVANT = {"a", "b"}


def test_recall_at_k_on_tiny_case() -> None:
    assert recall_at_k(RANKED, RELEVANT, k=3) == 1.0
    assert recall_at_k(RANKED, RELEVANT, k=1) == 0.5


def test_reciprocal_rank_on_tiny_case() -> None:
    # 'a' is rank 1 in RANKED, so RR = 1 / 1 = 1.0.
    assert reciprocal_rank(RANKED, RELEVANT) == 1.0
    # 'a' is rank 2 in ['x', 'a'], so RR = 1 / 2 = 0.5.
    assert reciprocal_rank(["x", "a"], {"a"}) == 0.5


def test_ndcg_on_tiny_case() -> None:
    # DCG: 'a' at rank 1 (gain 1) and 'b' at rank 3 (gain 1/log2(4)) = 1.5.
    # Ideal DCG: both relevant at ranks 1 and 2 = 1 + 1/log2(3).
    expected = 1.5 / (1 + 1 / math.log2(3))
    assert ndcg_at_k(RANKED, RELEVANT, k=3) == pytest.approx(expected)
    assert ndcg_at_k(RANKED, RELEVANT, k=3) == pytest.approx(0.91972, abs=1e-5)


def test_precision_and_context_precision_on_tiny_case() -> None:
    # Top 3 holds 2 relevant items, so precision@3 = 2 / 3.
    assert precision_at_k(RANKED, RELEVANT, k=3) == pytest.approx(2 / 3)
    # Relevant at ranks 1 and 3: precision@1 = 1, precision@3 = 2/3, mean = (1 + 2/3) / 2 = 5/6.
    assert context_precision(RANKED, RELEVANT) == pytest.approx(5 / 6)


def test_refusal_accuracy_counts_refusals_only_when_right() -> None:
    # (answerable, refused): right, right, wrong (answered an unanswerable), wrong (refused an answerable).
    outcomes = [(True, False), (False, True), (False, False), (True, True)]
    assert refusal_accuracy(outcomes) == 0.5
    with pytest.raises(ValueError):
        refusal_accuracy([])


def test_metrics_are_zero_when_nothing_relevant_in_top_k() -> None:
    assert ndcg_at_k(["x", "a"], {"a"}, k=1) == 0.0
    assert recall_at_k(["x", "a"], {"a"}, k=1) == 0.0


def test_repeated_chunks_of_one_doc_count_once() -> None:
    # 'a' appears twice. Counted once at rank 1, it is the only hit, and the ideal DCG is also 1
    # (one relevant doc), so nDCG = 1 / 1 = 1.0. Before the fix the gains were 1 + 1/log2(3) = 1.63,
    # so nDCG came out above 1.
    assert ndcg_at_k(["a", "a"], {"a"}, k=2) == pytest.approx(1.0)
    # Distinct ['a', 'b'] fill both top-2 slots, so recall@2 = 2 / 2 = 1.0.
    assert recall_at_k(["a", "a", "b"], {"a", "b"}, k=2) == 1.0
    # Once duplicates collapse, 'a' is at rank 2, so RR = 1 / 2 = 0.5.
    assert reciprocal_rank(["x", "x", "a"], {"a"}) == 0.5


def test_empty_relevant_set_gives_zero_recall() -> None:
    assert recall_at_k(RANKED, set(), k=3) == 0.0


def test_fixture_has_thirty_three_labelled_questions() -> None:
    cases = load_cases(FIXTURE)
    assert len(cases) == 33
    assert len({case.case_id for case in cases}) == 33
    assert all(case.tenant_id == "pinecrest" for case in cases)


def test_fixture_has_at_least_a_fifth_unanswerable() -> None:
    cases = load_cases(FIXTURE)
    unanswerable = [case for case in cases if not case.answerable]
    assert len(unanswerable) >= 7
    assert all(case.relevant_doc_ids == [] for case in unanswerable)


def test_oracle_retriever_scores_perfectly() -> None:
    cases = load_cases(FIXTURE)
    oracle = {case.question: case.relevant_doc_ids for case in cases}
    report = evaluate(cases, lambda _tenant, question, _k: oracle[question], k=3)
    assert report.cases == 33
    assert report.answerable == 26
    assert report.unanswerable == 7
    assert report.recall_at_k == 1.0
    # Every answerable case has one relevant doc, and the oracle ranks only that doc, so precision@3 = 1/3.
    assert all(len(case.relevant_doc_ids) == 1 for case in cases if case.answerable)
    assert report.precision_at_k == pytest.approx(1 / 3, abs=1e-4)
    assert report.mrr == 1.0
    assert report.ndcg_at_k == 1.0
    assert report.context_precision == 1.0
    assert report.misses == []


def test_empty_retriever_misses_every_answerable_case() -> None:
    report = evaluate(load_cases(FIXTURE), lambda _tenant, _question, _k: [], k=3)
    assert report.recall_at_k == 0.0
    assert len(report.misses) == 26


def test_dedupe_keeps_first_seen_order() -> None:
    assert dedupe(["b", "a", "b", "c", "a"]) == ["b", "a", "c"]


def test_evaluate_rejects_empty_case_list() -> None:
    with pytest.raises(ValueError):
        evaluate([], lambda _tenant, _question, _k: [], k=3)


def test_answerable_case_must_name_a_relevant_doc() -> None:
    from app.evaluation.runner import EvalCase

    with pytest.raises(ValueError):
        EvalCase(case_id="bad", tenant_id="pinecrest", question="Is there a fee?", answerable=True)
    with pytest.raises(ValueError):
        EvalCase(case_id="bad2", tenant_id="pinecrest", question="Do you sell gift cards?",
                 answerable=False, relevant_doc_ids=["returns-policy"])


def test_real_retrieval_produces_a_bounded_report(indexed_store, embeddings: DeterministicFakeEmbedding) -> None:
    service, _, _ = make_service(indexed_store, embeddings, answer=lambda _prompt: "unused")
    report = evaluate(
        load_cases(FIXTURE),
        lambda tenant, question, k: [chunk.doc_id for chunk in service.retrieve(tenant, question, k)],
        k=3,
    )
    assert report.cases == 33
    assert 0.0 <= report.recall_at_k <= 1.0
    assert 0.0 <= report.mrr <= 1.0
    assert 0.0 <= report.ndcg_at_k <= 1.0
