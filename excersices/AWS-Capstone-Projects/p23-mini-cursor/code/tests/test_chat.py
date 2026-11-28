"""Chat memory, a new conversation, the step limit and consecutive human turns (27 Nov split from test_loop.py). Offline."""

from __future__ import annotations

from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.agent import ChatSession, run_agent
from helpers import act, scripted

TASK = "Make the failing test pass."


def test_chat_memory_carries_the_first_question_into_the_second(workspace: Path) -> None:
    session = ChatSession(
        scripted(act("finish", summary="First answer.", tests_passed=False), act("finish", summary="Second.", tests_passed=False)),
        workspace,
    )
    session.ask("first question")
    session.ask("now add a test for it")
    human = [m.content for m in session.messages if isinstance(m, HumanMessage)]
    assert human[:2] == ["first question", "now add a test for it"]


def test_new_clears_the_conversation(workspace: Path) -> None:
    session = ChatSession(scripted(act("finish", summary="Done.", tests_passed=False)), workspace)
    session.ask("first question")
    session.new()
    assert len(session.messages) == 1
    assert isinstance(session.messages[0], SystemMessage)


def test_step_limit_stops_and_says_so(workspace: Path) -> None:
    # The fake model repeats its last reply, so the model never finishes.
    outcome = run_agent(TASK, workspace, scripted(act("list_files", path=".")))
    assert outcome.stop_reason == "step_limit"
    assert outcome.steps == 12
    assert "step limit" in outcome.report


def test_no_two_human_turns_in_a_row_after_the_step_limit(workspace: Path) -> None:
    # 12 replies that never finish, then one finish for the next question.
    session = ChatSession(
        scripted(*([act("list_files", path=".")] * 12), act("finish", summary="Done.", tests_passed=False)),
        workspace,
    )
    assert session.ask("first question").stop_reason == "step_limit"
    outcome = session.ask("the next question")
    assert outcome.stop_reason == "finished"
    kinds = [type(m) for m in session.messages if not isinstance(m, SystemMessage)]
    for earlier, later in zip(kinds, kinds[1:]):
        assert not (earlier is HumanMessage and later is HumanMessage), "two human turns in a row"
    assert any(isinstance(m, AIMessage) and "stopped before I finished" in str(m.content) for m in session.messages)
    assert any(isinstance(m, HumanMessage) and m.content == "the next question" for m in session.messages)
