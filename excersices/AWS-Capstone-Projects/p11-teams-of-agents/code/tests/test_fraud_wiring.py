"""Fraud debate in the claims graph: flagged claims go to the debate first; the referral never changes the proposal.

C-1003 is flagged by the EARLY_CLAIM rule, so the main model is not asked about fraud. The debate model answers 3 times.
"""

import json

from app.claims.graph import build_claims_graph, start_claim
from app.claims.store import HumanQueue, Ledger
from helpers import RecordingFakeChat, script_c1003

OWNER = "adjuster-07"
FRAUD_ARG = json.dumps({"position": "fraud", "confidence": 0.7, "evidence": ["Incident eleven days after policy start"],
                        "reasoning": "Early claim.", "weaknesses": ["No prior history"]})
LEGIT_ARG = json.dumps({"position": "legitimate", "confidence": 0.6, "evidence": ["Chemotherapy is planned care"],
                        "reasoning": "Scheduled treatment.", "weaknesses": ["Timing is early"]})
REFERRAL = json.dumps({"referral": "likely_legitimate", "confidence": 0.6, "rationale": "Plausible care."})


def build(llm, policy, tmp_path, debate=None):
    return build_claims_graph(llm, policy, Ledger(tmp_path / "ledger"), HumanQueue(tmp_path / "queue"),
                              debate_llm=debate)


def test_flagged_claim_runs_the_debate_before_the_review(policy, claims, tmp_path):
    main = RecordingFakeChat(responses=script_c1003())
    debate = RecordingFakeChat(responses=[FRAUD_ARG, LEGIT_ARG, REFERRAL])
    graph = build(main, policy, tmp_path, debate)  # one graph: its checkpointer holds the pause
    config = start_claim(graph, claims["C-1003"], actor=OWNER)

    snap = graph.get_state(config)
    assert snap.next == ("human_approval",)
    assert len(debate.seen) == 3
    assert snap.values["fraud"]["debate"]["referral"] == "likely_legitimate"
    assert snap.values["proposal"]["outcome"] == "reject"  # the referral never clears a rule hit
    assert any(e["node"] == "fraud_debate" and e["kind"] == "node_done" for e in snap.values["audit"])


def test_without_a_debate_model_the_graph_is_unchanged(policy, claims, tmp_path):
    main = RecordingFakeChat(responses=script_c1003())
    graph = build(main, policy, tmp_path)
    config = start_claim(graph, claims["C-1003"], actor=OWNER)

    snap = graph.get_state(config)
    assert snap.next == ("human_approval",)
    assert "debate" not in snap.values["fraud"]
    assert len(main.seen) == 3


def test_a_failed_debate_escalates_the_claim(policy, claims, tmp_path):
    main = RecordingFakeChat(responses=script_c1003())
    debate = RecordingFakeChat(responses=["not json", "not json", "not json"])
    graph = build(main, policy, tmp_path, debate)
    config = start_claim(graph, claims["C-1003"], actor=OWNER)

    final = graph.get_state(config)
    assert final.next == ()
    assert final.values["status"] == "escalated"
    assert (tmp_path / "queue" / OWNER / "C-1003.json").exists()
    assert "outcome" not in final.values
