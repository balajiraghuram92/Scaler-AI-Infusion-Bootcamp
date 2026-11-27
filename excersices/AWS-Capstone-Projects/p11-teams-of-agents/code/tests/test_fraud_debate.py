"""Fraud as a debate: a redacted case file, a fixed order, a referral label that code routes, and no fraud verdict."""

from app.claims.fraud_debate import ROUTING, build_case_text, investigate, redact
from helpers import RecordingFakeChat, reply

SUSPICIOUS = {
    "claim_id": "CLM-AUTO-1",
    "policyholder_name": "Sarah Chen",
    "policy_number": "FWS-AUTO-58213",
    "claim_type": "auto",
    "loss_date": "2026-04-07",
    "description": "Rear-end collision. Sarah Chen reported it 38 days late.",
    "red_flags": ["Loss within 30 days of policy start", "3 prior claims in 12 months"],
    "payout": "3800.00",
}


def argument(position, confidence):
    return reply({"position": position, "confidence": confidence, "evidence": ["red flags in the file"],
                  "reasoning": "scripted", "weaknesses": ["no direct evidence"]})


def referral(label):
    return reply({"referral": label, "confidence": 0.6, "rationale": "scripted rationale"})


def test_redaction_removes_the_name_and_the_policy_number():
    text = build_case_text(SUSPICIOUS)
    assert "Sarah Chen" not in text and "FWS-AUTO-58213" not in text
    assert "[REDACTED]" in text


def test_redaction_ignores_case():
    assert redact("sarah chen and SARAH CHEN", ["Sarah Chen"]) == "[REDACTED] and [REDACTED]"


def test_the_debate_runs_in_order_and_returns_a_referral_code_routes():
    llm = RecordingFakeChat(responses=[argument("fraud", 0.7), argument("legitimate", 0.55), referral("likely_fraud")])
    state = investigate(llm, SUSPICIOUS, actor="adjuster-07")
    assert state["determination"]["referral"] == "likely_fraud"
    assert state["determination"]["next_step"] == ROUTING["likely_fraud"]
    assert len(llm.seen) == 3


def test_no_prompt_contains_the_policyholder_name_or_policy_number():
    llm = RecordingFakeChat(responses=[argument("fraud", 0.7), argument("legitimate", 0.55), referral("inconclusive")])
    investigate(llm, SUSPICIOUS, actor="adjuster-07")
    assert all("Sarah Chen" not in prompt and "FWS-AUTO-58213" not in prompt for prompt in llm.seen)


def test_an_advocate_arguing_the_other_side_is_retried_then_escalated():
    wrong = argument("legitimate", 0.5)
    llm = RecordingFakeChat(responses=[wrong, wrong, wrong])
    state = investigate(llm, SUSPICIOUS, actor="adjuster-07")
    assert state["status"] == "escalated"
    assert state["escalation"]["node"] == "fraud"
    assert "determination" not in state
    assert len(llm.seen) == 3


def test_a_referral_outside_the_list_is_refused_and_escalated():
    bad = referral("fraud")  # not one of the four labels
    llm = RecordingFakeChat(responses=[argument("fraud", 0.7), argument("legitimate", 0.5), bad, bad, bad])
    state = investigate(llm, SUSPICIOUS, actor="adjuster-07")
    assert state["escalation"]["node"] == "decide"
    assert "determination" not in state
    assert len(llm.seen) == 5  # 2 advocate calls, then 3 attempts at the referral
