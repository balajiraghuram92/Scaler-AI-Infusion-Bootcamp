"""Citation validator: a finding without a real clause id never gets through."""

import pytest

from app.claims.citations import validate_citations
from app.core.citations import CitationError

CLAUSES = {"CL-3.4", "CL-7.2"}
ITEMS = {"L1", "L2"}


def test_uncited_finding_is_rejected():
    finding = {"item_id": "L1", "clause_id": None, "finding": "looks fine"}
    with pytest.raises(CitationError, match="no citation"):
        validate_citations([finding], CLAUSES, ITEMS)


@pytest.mark.parametrize("blank", ["", "   "])
def test_blank_clause_id_is_rejected(blank):
    with pytest.raises(CitationError):
        validate_citations([{"item_id": "L1", "clause_id": blank, "finding": "x"}], CLAUSES, ITEMS)


def test_clause_that_is_not_in_the_policy_is_rejected():
    with pytest.raises(CitationError, match="unknown id"):
        validate_citations([{"item_id": "L1", "clause_id": "CL-9.9", "finding": "x"}], CLAUSES, ITEMS)


def test_finding_on_an_item_that_is_not_on_the_invoice_is_rejected():
    with pytest.raises(CitationError):
        validate_citations([{"item_id": "L9", "clause_id": "CL-7.2", "finding": "x"}], CLAUSES, ITEMS)


def test_cited_finding_passes():
    validate_citations([{"item_id": "L2", "clause_id": "CL-7.2", "finding": "cosmetic"}], CLAUSES, ITEMS)


def test_committee_point_without_a_fact_id_is_rejected():
    from app.committee.debate import validate_points  # imported here: Phase 5 module
    from app.committee.schemas import Point

    with pytest.raises(CitationError):
        validate_points([Point(text="Strong growth.", fact_ids=[])], {"F-01"})
