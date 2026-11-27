"""A question that uses up RUN_DEADLINE_S ends with a timeout reply at the next model call, not a crash."""

from app.graph.runner import answer_question, journey_line
from app.graph.state import TIMEOUT_TEXT
from tests.helpers import GOOD_OVERTIME_DRAFT, OVERTIME_Q, grade_json, route_json
from tests.world import build_world

QUEUES = {
    "router": [route_json("pdf")],
    "doc_grader": [grade_json("yes"), grade_json("yes"), grade_json("no")],
    "generator": [GOOD_OVERTIME_DRAFT],
    "grounding": [grade_json("yes")],
    "answer_grader": [grade_json("yes")],
}


class TickingClock:
    """Each read moves time forward by one second, so the budget runs out after a fixed number of model calls."""

    def __init__(self) -> None:
        self.now = -1.0

    def __call__(self) -> float:
        self.now += 1.0
        return self.now


def test_a_run_past_its_deadline_ends_with_a_timeout_reply_before_the_generator():
    graph, llm, _web = build_world(QUEUES)

    result = answer_question(graph, OVERTIME_Q, run_deadline_s=2.5, clock=TickingClock())

    assert result.timed_out is True
    assert result.route == "timeout"
    assert result.reply == TIMEOUT_TEXT
    assert "generator" not in llm.roles_seen  # the budget ended during grading, before any draft
    assert journey_line(result).startswith("route=timeout relevant=n/a grounded=n/a rounds=0")


def test_a_run_inside_its_deadline_is_not_touched():
    graph, llm, _web = build_world(QUEUES)

    result = answer_question(graph, OVERTIME_Q, run_deadline_s=1000.0, clock=lambda: 0.0)

    assert result.timed_out is False
    assert "generator" in llm.roles_seen
