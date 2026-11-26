"""Citation validator, clause retrieval and document extraction. All offline."""

import pytest

from app.domain.citations import CitationError, UnknownClauseError, assert_cited
from app.domain.extract import ExtractionError, extract_facts
from app.domain.policy import load_policy
from tests.helpers import POLICY_PATH, claim_by_id

CORE = {"C-1.1", "C-2.1", "C-2.2", "C-3.1", "C-3.2", "C-6.1"}


def retrieved_ids(claim_id: str, top_k: int = 3) -> set[str]:
    policy = load_policy(POLICY_PATH)
    return {c.clause_id for c in policy.select_clauses(claim_by_id(claim_id)["incident_description"], top_k)}


def test_citation_validator_rejects_unknown_clause_id() -> None:
    with pytest.raises(UnknownClauseError):
        assert_cited(["C-1.1", "C-9.9"], {"C-1.1", "C-3.1"})


def test_citation_validator_rejects_real_clause_that_was_not_retrieved() -> None:
    # C-5.2 exists in the policy, but it is not retrieved for CLM-1001 (no alcohol in the description).
    retrieved = retrieved_ids("CLM-1001")
    assert "C-5.2" not in retrieved
    with pytest.raises(UnknownClauseError):
        assert_cited(["C-5.2"], retrieved)


def test_citation_validator_accepts_retrieved_ids() -> None:
    assert_cited(["C-1.1", "C-3.1"], {"C-1.1", "C-3.1", "C-6.1"})


def test_empty_citation_is_rejected() -> None:
    with pytest.raises(CitationError):
        assert_cited([], {"C-1.1"})


def test_core_clauses_are_always_retrieved() -> None:
    assert CORE <= retrieved_ids("CLM-1001")


def test_keyword_match_adds_wear_and_tear_exclusion_for_rejection() -> None:
    assert "C-4.2" in retrieved_ids("CLM-1002")


def test_keyword_match_adds_accessory_exclusion_for_partial() -> None:
    assert "C-5.1" in retrieved_ids("CLM-1004")


def test_top_k_limits_keyword_matches_not_core_clauses() -> None:
    # CLM-1003 matches C-4.1 and C-7.2 by keyword. With top_k=1 only one of them comes back.
    non_core = retrieved_ids("CLM-1003", top_k=1) - CORE
    assert len(non_core) == 1


def test_extract_reads_labelled_amounts_for_partial_claim() -> None:
    facts = extract_facts(claim_by_id("CLM-1004")["documents"])
    assert facts == {"parts_covered": "30000.00", "labour": "15000.00", "excluded_total": "8000.00"}


def test_extract_missing_fact_raises() -> None:
    documents = [{"doc_id": "X", "text": "Labour: 100.00"}]
    with pytest.raises(ExtractionError):
        extract_facts(documents)


def test_extract_conflicting_documents_raise() -> None:
    documents = [
        {"doc_id": "A", "text": "Parts (covered): 1.00\nLabour: 100.00\nAccessories (excluded): 0.00"},
        {"doc_id": "B", "text": "Labour: 200.00"},
    ]
    with pytest.raises(ExtractionError):
        extract_facts(documents)


@pytest.mark.parametrize("bad_value", ["abc", "NaN", "Infinity"])
def test_extract_rejects_non_numeric_amounts(bad_value: str) -> None:
    documents = [{"doc_id": "A", "text": f"Parts (covered): {bad_value}\nLabour: 1.00\nAccessories (excluded): 0.00"}]
    with pytest.raises(ExtractionError):
        extract_facts(documents)


def test_unknown_policy_raises_value_error() -> None:
    with pytest.raises(ValueError):
        load_policy(POLICY_PATH).terms_for("MP-9999")
