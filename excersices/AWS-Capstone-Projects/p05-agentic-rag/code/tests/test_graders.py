"""Document grader: keeps relevant passages, drops the rest, and fails closed on unreadable output."""

import pytest

from app.core.config import Settings
from app.graph.deps import Deps
from app.graph.nodes_route import grade_documents
from app.retrieval.memory_store import MemoryChunkStore
from tests.helpers import OVERTIME_Q, RoleScriptedChatModel, StubWebSearch, fixture_passages, grade_json


def _deps(replies: list[str]) -> tuple[Deps, RoleScriptedChatModel]:
    llm = RoleScriptedChatModel(responses=[], queues={"doc_grader": list(replies)})
    deps = Deps(llm=llm, store=MemoryChunkStore(), web=StubWebSearch(), settings=Settings())
    return deps, llm


def _by_id() -> dict:
    return {p.passage_id: p for p in fixture_passages()}


def test_grader_rejects_irrelevant_chunks_and_keeps_the_relevant_one():
    by_id = _by_id()
    passages = [by_id["p2-c1"], by_id["p1-c3"], by_id["p3-c3"]]  # all share 'Mark II' with the question
    deps, llm = _deps([grade_json("yes"), grade_json("no"), grade_json("no")])

    out = grade_documents({"question": OVERTIME_Q, "passages": passages}, deps)

    assert [p.passage_id for p in out["evidence"]] == ["p2-c1"]
    assert llm.roles_seen == ["doc_grader", "doc_grader", "doc_grader"]
    assert out["trace"] == ["grade_documents"]


@pytest.mark.parametrize(
    "reply, kept",
    [
        (grade_json("yes"), True),
        (grade_json("no"), False),
        ("I am not sure, maybe", False),  # unreadable output must not let a chunk through
        ('{"verdict": "probably"}', False),  # a verdict outside yes/no is also unreadable
    ],
)
def test_unreadable_grader_output_fails_closed(reply, kept):
    deps, _ = _deps([reply])

    out = grade_documents({"question": OVERTIME_Q, "passages": [_by_id()["p2-c1"]]}, deps)

    assert bool(out["evidence"]) is kept
