"""Node failure: retry twice, then escalate to the human queue. Bad model output is the realistic trigger."""

import pytest

from app.claims.graph import build_claims_graph, start_claim
from app.claims.store import HumanQueue, Ledger
from app.core.llminfo import get_llm
from helpers import RecordingFakeChat, extraction, script_c1001


def build(llm, policy, tmp_path):
    return build_claims_graph(llm, policy, Ledger(tmp_path / "ledger"), HumanQueue(tmp_path / "queue"))


def test_extractor_escalates_after_two_retries(policy, claims, tmp_path):
    llm = RecordingFakeChat(responses=[script_c1001()[0], "not json", "not json", "still not json"])
    graph = build(llm, policy, tmp_path)
    config = start_claim(graph, claims["C-1001"], actor="adjuster-07")
    final = graph.get_state(config)

    assert len(llm.seen) == 4  # 1 intake + 3 extract attempts (first try and 2 retries)
    assert final.next == ()
    assert final.values["status"] == "escalated"
    assert final.values["escalation"]["node"] == "extract"
    assert final.values["escalation"]["attempts"] == 3
    failures = [e for e in final.values["audit"] if e["node"] == "extract" and e["kind"] == "attempt_failed"]
    assert len(failures) == 3
    assert any(e["kind"] == "queued" for e in final.values["audit"])
    assert (tmp_path / "queue" / "C-1001.json").exists()
    assert "outcome" not in final.values
    assert not (tmp_path / "ledger").exists()


def test_node_recovers_on_second_retry_and_the_claim_completes(policy, claims, tmp_path):
    script = script_c1001()
    llm = RecordingFakeChat(responses=[script[0], "not json", "not json", *script[1:]])
    graph = build(llm, policy, tmp_path)
    config = start_claim(graph, claims["C-1001"], actor="adjuster-07")
    final = graph.get_state(config).values

    assert final["status"] == "settled"
    assert final["outcome"]["amount"] == "8100.00"
    extract_done = [e for e in final["audit"] if e["node"] == "extract" and e["kind"] == "node_done"]
    assert extract_done[0]["detail"]["attempt"] == 3
    assert not any(e["kind"] == "escalated" for e in final["audit"])


def test_sum_mismatch_is_retried_then_escalated(policy, claims, tmp_path):
    bad_sum = extraction([("L1", "Root canal treatment", "9000.00")], "9900.00")  # items add to 9000.00, not 9900.00
    llm = RecordingFakeChat(responses=[script_c1001()[0], bad_sum, bad_sum, bad_sum])
    graph = build(llm, policy, tmp_path)
    config = start_claim(graph, claims["C-1001"], actor="adjuster-07")
    final = graph.get_state(config).values

    assert len(llm.seen) == 4  # 1 intake + 3 extract attempts; the model's total is never trusted
    assert final["escalation"]["node"] == "extract"
    assert "sum to 9000.00" in final["escalation"]["last_error"]
    assert "outcome" not in final


def test_missing_llm_settings_fail_fast(monkeypatch):
    for name in ("AZURE_HAIKU_ENDPOINT", "AZURE_HAIKU_MODEL_NAME", "AZURE_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValueError, match="LLM settings missing"):
        get_llm()
