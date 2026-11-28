"""Claim-level faithfulness: supported claims divided by all claims, and 0.0 when the judge output cannot be read."""

from app.evaluation.claims import claim_faithfulness, score_claims
from app.llm.outputs import ClaimCheck, ClaimList
from tests.fakes import DEFAULT_RESPONSES, ScriptedChatModel


def test_no_readable_claims_scores_zero():
    assert score_claims(None) == 0.0
    assert score_claims(ClaimList(claims=[])) == 0.0


def test_supported_claims_divided_by_all_claims():
    parsed = ClaimList(
        claims=[ClaimCheck(text="a", supported=True), ClaimCheck(text="b", supported=False)]
    )
    assert score_claims(parsed) == 0.5
    all_ok = ClaimList(claims=[ClaimCheck(text="a", supported=True)])
    assert score_claims(all_ok) == 1.0


def test_the_scripted_judge_reply_is_scored_through_the_same_parser(case):
    model = ScriptedChatModel(responses=dict(DEFAULT_RESPONSES))
    assert claim_faithfulness(["Close the alert within 2 business days."], "Close within 2 business days.", model) == 1.0


def test_unreadable_claim_output_fails_closed(case):
    model = ScriptedChatModel(responses={**DEFAULT_RESPONSES, "claims": "all of it is fine"})
    assert claim_faithfulness(["some context"], "some answer", model) == 0.0
