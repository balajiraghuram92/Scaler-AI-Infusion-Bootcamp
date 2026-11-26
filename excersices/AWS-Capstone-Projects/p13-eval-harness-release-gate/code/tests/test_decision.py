"""Decision invariants: the LLM alone can never reject, a reject needs a fail finding, and a human cannot override them."""
import pytest
from pydantic import ValidationError

from app.kyc.decision import decide, resolve_human
from app.kyc.schemas import KycDecision, RuleFinding

PASS = [RuleFinding(rule_id="age", status="pass", evidence="age 36 meets the minimum of 18")]
FAIL = [RuleFinding(rule_id="sanctions", status="fail", evidence="exact name match to sanctions entry SL-1001")]
REVIEW = [RuleFinding(rule_id="address_match", status="review", evidence="address differs")]


def test_llm_alone_cannot_reject():
    result = decide(PASS, suggestion="reject", rationale="Looks risky.", rationale_valid=True)
    assert result.decision == "refer"
    assert not any(f.status == "fail" for f in result.rule_findings)


def test_rule_fail_gives_reject_with_the_rule_evidence():
    result = decide(FAIL, suggestion="approve", rationale="Fine.", rationale_valid=True)
    assert result.decision == "reject"
    assert result.reasons == ["exact name match to sanctions entry SL-1001"]


def test_reject_needs_rule_evidence():
    with pytest.raises(ValidationError, match="reject needs"):
        KycDecision(decision="reject", reasons=["the model said so"], rule_findings=PASS, rationale_valid=True)


def test_approve_cannot_coexist_with_a_fail_finding():
    with pytest.raises(ValidationError, match="approve cannot"):
        KycDecision(decision="approve", reasons=["all good"], rule_findings=FAIL, rationale_valid=True)


def test_clean_case_with_valid_rationale_approves():
    assert decide(PASS, suggestion="approve", rationale="ok", rationale_valid=True).decision == "approve"


def test_invalid_rationale_routes_to_refer_never_approve():
    assert decide(PASS, suggestion=None, rationale="", rationale_valid=False).decision == "refer"


def test_human_cannot_approve_over_a_fail():
    current = decide(FAIL, suggestion=None, rationale="", rationale_valid=False)
    assert current.decision == "reject"
    with pytest.raises(ValidationError):
        resolve_human(current, choice="approve", note="looks fine to me")


def test_human_can_approve_over_a_review_with_a_note():
    current = decide(REVIEW, suggestion="approve", rationale="ok", rationale_valid=True)
    assert current.decision == "refer"
    resolved = resolve_human(current, choice="approve", note="documents checked")
    assert resolved.decision == "approve"
    assert resolved.reasons == ["human review: documents checked"]
