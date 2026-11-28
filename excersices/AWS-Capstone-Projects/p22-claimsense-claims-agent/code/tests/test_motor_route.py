"""Three queues and the override note. Thresholds are the site's (25 to 49 adjuster, 50 and above SIU, 50,000 limit)."""

from decimal import Decimal

from app.domain.motor_route import (
    ADJUSTER_REVIEW,
    AUTO_APPROVE,
    SIU_INVESTIGATION,
    choose_queue,
    override_needs_note,
)

LIMIT = Decimal("50000")


def route(**overrides) -> str:
    args = dict(fraud_score=0, recommendation="APPROVE", total_loss=False, payable=Decimal("12050"),
                auto_limit=LIMIT, coverage_confident=True)
    args.update(overrides)
    return choose_queue(**args)


def test_clean_small_claim_is_auto_approved() -> None:
    assert route() == AUTO_APPROVE  # the site's CLM-1001 shape


def test_fraud_score_bands() -> None:
    assert route(fraud_score=24) == AUTO_APPROVE
    assert route(fraud_score=30) == ADJUSTER_REVIEW  # CLM-1009 scores 30
    assert route(fraud_score=49) == ADJUSTER_REVIEW
    assert route(fraud_score=50) == SIU_INVESTIGATION
    assert route(fraud_score=70) == SIU_INVESTIGATION  # CLM-1019


def test_a_recommended_rejection_never_auto_approves() -> None:
    assert route(recommendation="REJECT", payable=Decimal("0")) == ADJUSTER_REVIEW


def test_total_loss_and_large_payable_go_to_adjuster() -> None:
    assert route(total_loss=True) == ADJUSTER_REVIEW
    assert route(payable=Decimal("90000")) == ADJUSTER_REVIEW  # CLM-1008 shape
    assert route(payable=LIMIT) == AUTO_APPROVE  # at the limit is still within it


def test_low_coverage_confidence_goes_to_adjuster() -> None:
    assert route(coverage_confident=False) == ADJUSTER_REVIEW


def test_override_of_the_ai_needs_a_written_note() -> None:
    assert override_needs_note("REJECT", "approve", "") is True
    assert override_needs_note("REJECT", "approve", "   ") is True
    assert override_needs_note("REJECT", "approve", "policy clause misread") is False
    assert override_needs_note("APPROVE", "approve", "") is False  # agreeing needs no note
