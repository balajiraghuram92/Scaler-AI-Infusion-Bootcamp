"""Graph order and the approval pause. Offline: scripted fakes only, no network, no keys."""

from app.graph.orchestrate import resume_review, run_review
from app.schemas import RiskReview
from tests.fakes import NOT_SUPPORTED, REQUESTER, REVIEWER, make_logging_store, make_model, policy_met

LOW_ANSWERS = {"L1": {"retention": "yes"}, "L2": {"region": "yes"}}
HIGH_ANSWERS = {"R1": {"encryption": "yes"}, "R2": {"no_suspension": "no"}}


def _config(thread_id: str) -> dict:
    return {"configurable": {"user_id": REQUESTER, "thread_id": thread_id}}


def _node_names(graph, *, thread_id: str, vendor, requirements, answers) -> list[str]:
    request = {
        "vendor": vendor.model_dump(mode="json"),
        "requirements": [r.model_dump(mode="json") for r in requirements],
        "answers": answers,
    }
    names: list[str] = []
    for chunk in graph.stream(request, _config(thread_id), stream_mode="updates"):
        names.extend(name for name in chunk if not name.startswith("__"))
    return names


def _is_subsequence(expected: list[str], actual: list[str]) -> bool:
    remaining = iter(actual)
    return all(any(name == seen for seen in remaining) for name in expected)


def test_low_risk_review_runs_in_order_and_finishes(make_graph, vendor, low_requirements):
    graph = make_graph()
    outcome = run_review(
        graph, user_id=REQUESTER, thread_id="rev-low", vendor=vendor, requirements=low_requirements, answers=LOW_ANSWERS
    )
    assert isinstance(outcome, RiskReview)
    assert outcome.risk_level == "low"
    assert outcome.needs_human_approval is False
    assert outcome.approval_status == "pending"
    assert outcome.checks == []  # the router skipped research for these categories
    assert outcome.notes == ["no must-have requirement in a category the open web can check"]


def test_nodes_run_in_contract_order(make_graph, vendor, low_requirements, high_requirements):
    low = _node_names(make_graph(), thread_id="order-low", vendor=vendor, requirements=low_requirements, answers=LOW_ANSWERS)
    assert _is_subsequence(
        ["intake", "policy_answers", "rule_match", "risk_level", "questionnaire", "finish"], low
    )
    assert "vendor_checks" not in low

    high = _node_names(make_graph(), thread_id="order-high", vendor=vendor, requirements=high_requirements, answers=HIGH_ANSWERS)
    assert _is_subsequence(
        ["intake", "policy_answers", "rule_match", "vendor_checks", "risk_level", "questionnaire"], high
    )
    assert "finish" not in high  # interrupt() pauses at approval, so the review does not finish


def test_high_risk_review_pauses_at_approval_and_does_not_finish(make_graph, vendor, high_requirements):
    graph = make_graph()
    paused = run_review(
        graph, user_id=REQUESTER, thread_id="rev-high", vendor=vendor, requirements=high_requirements, answers=HIGH_ANSWERS
    )
    assert isinstance(paused, dict)
    assert paused["kind"] == "approval"
    assert paused["risk_level"] == "high"
    assert len(paused["payload_hash"]) == 64
    snapshot = graph.get_state(_config("rev-high"))
    assert "approval" in snapshot.next
    assert "review" not in snapshot.values  # finish has not run


def test_met_policy_answer_stands_when_grader_supports_it(make_graph, vendor, low_requirements):
    model = make_model(policy_reply=policy_met("P1"))
    graph = make_graph(model=model, store=make_logging_store())
    outcome = run_review(
        graph, user_id=REQUESTER, thread_id="rev-grader-ok", vendor=vendor, requirements=low_requirements, answers=LOW_ANSWERS
    )
    assert isinstance(outcome, RiskReview)
    assert outcome.risk_level == "low"
    l1 = next(f for f in outcome.findings if f.requirement_id == "L1")
    assert l1.verdict == "met"
    assert l1.citations[0].source_url == "policy://P1"
    assert "policy_grader" in model.seen


def test_met_policy_answer_becomes_unknown_when_grader_refuses(make_graph, vendor, low_requirements):
    model = make_model(policy_reply=policy_met("P1"), policy_grade=NOT_SUPPORTED)
    graph = make_graph(model=model, store=make_logging_store())
    # No L1 answer: the rule is unknown, so the policy answer decides. A decided rule would stand (ADR-003).
    paused = run_review(
        graph,
        user_id=REQUESTER,
        thread_id="rev-grader-no",
        vendor=vendor,
        requirements=low_requirements,
        answers={"L2": {"region": "yes"}},
    )
    assert isinstance(paused, dict)  # unknown must-have is medium risk, so a human signs off
    assert paused["risk_level"] == "medium"
    l1 = next(f for f in paused["review"]["findings"] if f["requirement_id"] == "L1")
    assert l1["verdict"] == "unknown"
    assert l1["rationale"].startswith("grader:")


def test_valid_reviewer_approves_and_review_finishes(make_graph, vendor, high_requirements):
    graph = make_graph()
    paused = run_review(
        graph, user_id=REQUESTER, thread_id="rev-approve", vendor=vendor, requirements=high_requirements, answers=HIGH_ANSWERS
    )
    done = resume_review(
        graph,
        user_id=REVIEWER,
        thread_id="rev-approve",
        reviewer_id=REVIEWER,
        decision="approved",
        payload_hash=paused["payload_hash"],
    )
    assert isinstance(done, RiskReview)
    assert done.approval_status == "approved"
    assert done.reviewer_id == REVIEWER


def test_refusals_keep_review_paused_until_a_valid_reviewer(make_graph, vendor, high_requirements):
    graph = make_graph()
    paused = run_review(
        graph, user_id=REQUESTER, thread_id="rev-refuse", vendor=vendor, requirements=high_requirements, answers=HIGH_ANSWERS
    )
    self_refused = resume_review(
        graph,
        user_id=REQUESTER,
        thread_id="rev-refuse",
        reviewer_id=REQUESTER,
        decision="approved",
        payload_hash=paused["payload_hash"],
    )
    assert isinstance(self_refused, dict)
    assert "own review" in self_refused["refused"]

    wrong_hash = resume_review(
        graph,
        user_id=REVIEWER,
        thread_id="rev-refuse",
        reviewer_id=REVIEWER,
        decision="approved",
        payload_hash="0" * 64,
    )
    assert isinstance(wrong_hash, dict)
    assert "payload hash" in wrong_hash["refused"]

    done = resume_review(
        graph,
        user_id=REVIEWER,
        thread_id="rev-refuse",
        reviewer_id=REVIEWER,
        decision="approved",
        payload_hash=paused["payload_hash"],
    )
    assert isinstance(done, RiskReview)
    assert done.approval_status == "approved"
