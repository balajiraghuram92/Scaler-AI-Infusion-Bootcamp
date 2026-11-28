"""P2. Fan-out: one Send per check, a page quota split over checks and rounds, and no fan-out after a failed plan."""
from langgraph.types import Send

from app.graph.plan import make_fanout
from app.schemas import CheckSpec
from tests.fakes import make_deps


def _checks() -> list[CheckSpec]:
    queries = [
        "Does NimbusPay hold a current payment aggregator licence?",
        "Who is the chief executive of NimbusPay?",
        "What is the current per-transaction fee charged by NimbusPay?",
        "Did NimbusPay report any security incident in 2026?",
    ]
    return [CheckSpec(id=f"c{i}", key=f"check_key_{i}", description=q, asserted_value="x") for i, q in enumerate(queries, start=1)]


def test_fanout_sends_one_worker_per_check():
    deps = make_deps()
    sends = make_fanout(deps)({"checks": _checks(), "started_at": 0.0})
    assert all(isinstance(send, Send) for send in sends)
    assert [send.node for send in sends] == ["check_worker"] * 4
    assert sorted(send.arg["check"].id for send in sends) == ["c1", "c2", "c3", "c4"]


def test_quota_is_split_over_checks_and_rounds():
    deps = make_deps()
    sends = make_fanout(deps)({"checks": _checks(), "started_at": 0.0})
    workers = 4 * deps.budget.max_rounds
    assert {send.arg["quota"] for send in sends} == {deps.budget.max_pages // workers}
    assert sum(send.arg["quota"] for send in sends) * deps.budget.max_rounds <= deps.budget.max_pages


def test_first_round_starts_with_nothing_seen():
    deps = make_deps()
    sends = make_fanout(deps)({"checks": _checks(), "started_at": 0.0})
    assert all(send.arg["round"] == 1 and send.arg["seen"] == [] for send in sends)


def test_fanout_goes_straight_to_report_when_planning_failed():
    deps = make_deps()
    assert make_fanout(deps)({"plan_error": "planner reply is not a valid plan"}) == "report"
