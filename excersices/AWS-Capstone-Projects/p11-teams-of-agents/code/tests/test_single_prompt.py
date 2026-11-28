"""Offline check for the single-prompt arm (ADR-001): one model call per case, through the same decision path."""

from app.baseline.single_prompt import answer_case
from helpers import RecordingFakeChat, reply


def test_single_arm_makes_one_call(companies):
    scripted = reply({
        "argument": {"points": [{"text": "Revenue grew 24% and net debt is zero.", "fact_ids": ["F-01"]}]},
        "verdict": {"decision": "BUY", "rationale": "scripted rationale", "cited_fact_ids": ["F-01"]},
    })
    llm = RecordingFakeChat(responses=[scripted])
    final = answer_case(llm, companies, "IC-04", "LDG", "3", actor="analyst-01")

    assert len(llm.seen) == 1  # one prompt, one reply: no debate calls and no chair call
    assert final["verdict"]["final_decision"] == "BUY"
    assert final["risk"]["passed"] is True  # LDG at 3% is at the single-name cap (28 Nov: was 4% under the old 5% cap)
    assert [e["node"] for e in final["audit"]] == ["single_prompt"]
