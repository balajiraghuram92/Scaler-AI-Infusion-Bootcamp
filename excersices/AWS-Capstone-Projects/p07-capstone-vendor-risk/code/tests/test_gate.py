"""Approval gate: who may decide, and what they must decide on. Pure functions, no graph."""

from datetime import UTC, datetime

import pytest

from app.gate import decide, payload_hash_of
from app.schemas import Finding, RiskReview, Vendor
from tests.fakes import REQUESTER, REVIEWER


def make_review(**overrides) -> RiskReview:
    fields = {
        "review_id": "rev-1",
        "user_id": REQUESTER,
        "vendor": Vendor(
            vendor_id="v-cobalt",
            name="Cobalt Pay Ltd (fictional)",
            domain="cobalt-pay.example.test",
            service_description="Fictional card payments",
        ),
        "findings": [Finding(requirement_id="R2", verdict="not_met", rationale="suspension answered no")],
        "checks": [],
        "questionnaire": [],
        "risk_level": "high",
        "needs_human_approval": True,
        "generated_at": datetime(2026, 11, 26, 9, 0, tzinfo=UTC),
    }
    fields.update(overrides)
    return RiskReview(**fields)


def test_requester_cannot_approve_their_own_review():
    review = make_review()
    with pytest.raises(ValueError, match="own review"):
        decide(review, reviewer_id=REQUESTER, decision="approved", payload_hash=payload_hash_of(review))


def test_wrong_payload_hash_is_refused():
    review = make_review()
    with pytest.raises(ValueError, match="payload hash"):
        decide(review, reviewer_id=REVIEWER, decision="approved", payload_hash="0" * 64)


def test_valid_reviewer_approves():
    review = make_review()
    decided = decide(review, reviewer_id=REVIEWER, decision="approved", payload_hash=payload_hash_of(review))
    assert decided.approval_status == "approved"
    assert decided.reviewer_id == REVIEWER


def test_hash_ignores_the_timestamp_but_not_the_findings():
    base = make_review()
    later = make_review(generated_at=datetime(2026, 11, 27, 9, 0, tzinfo=UTC))
    changed = make_review(findings=[Finding(requirement_id="R2", verdict="met")], risk_level="low")
    assert payload_hash_of(base) == payload_hash_of(later)
    assert payload_hash_of(base) != payload_hash_of(changed)


def test_a_review_is_decided_only_once():
    review = make_review()
    decided = decide(review, reviewer_id=REVIEWER, decision="rejected", payload_hash=payload_hash_of(review))
    with pytest.raises(ValueError, match="already"):
        decide(decided, reviewer_id=REVIEWER, decision="approved", payload_hash=payload_hash_of(decided))


def test_low_risk_review_needs_no_decision():
    review = make_review(risk_level="low", needs_human_approval=False, findings=[])
    with pytest.raises(ValueError, match="does not need"):
        decide(review, reviewer_id=REVIEWER, decision="approved", payload_hash=payload_hash_of(review))
