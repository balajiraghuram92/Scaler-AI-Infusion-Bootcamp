"""Offline check for the single-prompt arm (ADR-001): one model call per case, through the same decision path."""

from app.baseline.single_prompt import answer_case
from helpers import RecordingFakeChat, reply


def test_single_arm_makes_one_call(companies):
    scripted = reply({
        "argument": {"points": [{"text": "Revenue grew 24% and net debt is zero.", "fact_ids": ["F-01"]}]},
        "verdict": {"decision": "BUY", "rationale": "scripted rationale", "cited_fact_ids": ["F-01"]},
    })
    llm = RecordingFakeChat(responses=[scripted])
    final = answer_case(llm, companies, "IC-04", "LDG", "4", actor="analyst-01")

    assert len(llm.seen) == 1  # one prompt, one reply: no debate calls and no chair call
    assert final["verdict"]["final_decision"] == "BUY"
    assert final["risk"]["passed"] is True  # LDG at 4% is inside the limits
    assert [e["node"] for e in final["audit"]] == ["single_prompt"]
