"""Graph routes: approve ends without an interrupt, refer pauses for a human, resume completes, bad JSON routes to refer."""
from langgraph.types import Command

from tests.helpers import (
    CLEAN_RATIONALE,
    build_test_graph,
    case_by_id,
    config_for,
    fake_llm,
    payload_for,
)


def test_clean_applicant_approves_without_interrupt():
    graph = build_test_graph(fake_llm(CLEAN_RATIONALE))
    result = graph.invoke(payload_for(case_by_id("KYC-001")), config_for("t-001"))
    assert "__interrupt__" not in result
    assert result["decision"]["decision"] == "approve"


def test_refer_creates_an_interrupt_and_pauses_at_human_review():
    graph = build_test_graph(fake_llm(CLEAN_RATIONALE))
    config = config_for("t-022")
    result = graph.invoke(payload_for(case_by_id("KYC-022")), config)
    assert "__interrupt__" in result
    assert graph.get_state(config).next == ("human_review",)


def test_reviewer_resume_completes_the_refer():
    graph = build_test_graph(fake_llm(CLEAN_RATIONALE))
    config = config_for("t-025")
    graph.invoke(payload_for(case_by_id("KYC-025")), config)
    final = graph.invoke(Command(resume={"decision": "approve", "note": "fresh document seen"}), config)
    assert final["decision"]["decision"] == "approve"
    assert "__interrupt__" not in final


def test_reject_path_has_no_interrupt_and_cites_a_fail():
    graph = build_test_graph(fake_llm(CLEAN_RATIONALE))
    result = graph.invoke(payload_for(case_by_id("KYC-013")), config_for("t-013"))
    assert "__interrupt__" not in result
    assert result["decision"]["decision"] == "reject"
    assert any(f["status"] == "fail" for f in result["decision"]["rule_findings"])


def test_invalid_rationale_routes_to_refer():
    graph = build_test_graph(fake_llm("this is not JSON"))
    result = graph.invoke(payload_for(case_by_id("KYC-001")), config_for("t-001-bad"))
    assert result["rationale_valid"] is False
    assert result["decision"]["decision"] == "refer"
    assert "__interrupt__" in result


def test_llm_reject_suggestion_on_a_clean_applicant_is_refer():
    graph = build_test_graph(fake_llm('{"rationale": "Risky.", "suggested_decision": "reject"}'))
    result = graph.invoke(payload_for(case_by_id("KYC-001")), config_for("t-001-rej"))
    assert result["decision"]["decision"] == "refer"
    assert not any(f["status"] == "fail" for f in result["decision"]["rule_findings"])
