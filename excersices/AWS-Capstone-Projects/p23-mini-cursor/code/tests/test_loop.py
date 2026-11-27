"""Phase 5 loop: bad replies, batched actions, a finish alone, outages, read-before-write, write limit, stale results, rejected writes and chat memory."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatResult

from app.agent import ChatSession, run_agent
from helpers import Approvals, act, batch, scripted

TASK = "Make the failing test pass."


class _DownModel(BaseChatModel):
    """Stands in for a provider that cannot be reached."""

    @property
    def _llm_type(self) -> str:
        return "down"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        raise ConnectionError("provider unreachable")


def test_bad_reply_is_fed_back_and_the_run_goes_on(workspace: Path) -> None:
    llm = scripted("this is not JSON", act("finish", summary="Done.", tests_passed=False))
    outcome = run_agent(TASK, workspace, llm)
    assert outcome.stop_reason == "finished"
    assert outcome.steps == 2


def test_a_batch_runs_every_action_in_one_step(workspace: Path) -> None:
    llm = scripted(
        batch(act("read_file", path="bill_splitter.py"), act("read_file", path="test_bill_splitter.py")),
        act("finish", summary="Read both.", tests_passed=False),
    )
    outcome = run_agent(TASK, workspace, llm)
    assert outcome.steps == 2
    assert outcome.log.read_paths == {"bill_splitter.py", "test_bill_splitter.py"}


def test_finish_inside_a_batch_is_refused_and_the_run_continues(workspace: Path) -> None:
    session = ChatSession(
        scripted(
            batch(act("finish", summary="early", tests_passed=True), act("list_files")),
            act("finish", summary="Done.", tests_passed=False),
        ),
        workspace,
    )
    outcome = session.ask(TASK)
    assert outcome.stop_reason == "finished"
    assert outcome.steps == 2
    assert any("finish must be the only action" in str(m.content) for m in session.messages)


def test_model_outage_stops_cleanly(workspace: Path) -> None:
    outcome = run_agent(TASK, workspace, _DownModel())
    assert outcome.stop_reason == "model_error"
    assert "ConnectionError" in outcome.report


def test_read_before_write_is_enforced(workspace: Path) -> None:
    approvals = Approvals()
    llm = scripted(
        act("write_file", path="bill_splitter.py", content="x = 1\n"),
        act("finish", summary="Stopped.", tests_passed=False),
    )
    outcome = run_agent(TASK, workspace, llm, approve=approvals)
    assert outcome.log.writes == 0
    assert approvals.asked == []  # the human is never bothered with a write that the guards already refused
    assert any("read_file" in refusal for refusal in outcome.log.refusals)


def test_a_rejected_write_is_answered_and_the_run_goes_on(workspace: Path) -> None:
    original = (workspace / "bill_splitter.py").read_text(encoding="utf-8")
    session = ChatSession(
        scripted(
            act("read_file", path="bill_splitter.py"),
            act("write_file", path="bill_splitter.py", content=original.replace("tip_percent\n", "tip_percent / 100\n")),
            act("finish", summary="Asked, and the user said no.", tests_passed=False),
        ),
        workspace,
        approve=Approvals(answer=False),
    )
    outcome = session.ask(TASK)
    assert outcome.stop_reason == "finished"
    assert outcome.log.writes == 0
    assert (workspace / "bill_splitter.py").read_text(encoding="utf-8") == original
    assert any("REJECTED" in str(m.content) for m in session.messages if isinstance(m, HumanMessage))


def test_sixth_write_is_refused(workspace: Path) -> None:
    original = (workspace / "bill_splitter.py").read_text(encoding="utf-8")
    replies = [act("read_file", path="bill_splitter.py")]
    replies += [act("write_file", path="bill_splitter.py", content=f"# edit {n}\n{original}") for n in range(1, 7)]
    replies.append(act("finish", summary="Done.", tests_passed=False))
    outcome = run_agent(TASK, workspace, scripted(*replies), approve=Approvals())
    assert outcome.log.writes == 5
    assert len(outcome.log.diffs) == 5
    assert any("write limit" in refusal for refusal in outcome.log.refusals)


def test_edit_after_a_passing_run_is_stale(workspace: Path) -> None:
    original = (workspace / "bill_splitter.py").read_text(encoding="utf-8")
    fixed = original.replace("tip_percent\n", "tip_percent / 100\n")
    llm = scripted(
        act("read_file", path="bill_splitter.py"),
        act("write_file", path="bill_splitter.py", content=fixed),
        act("run_command", command="pytest -q"),  # passes
        act("write_file", path="bill_splitter.py", content=original),  # the result is now out of date
        act("finish", summary="Tests pass.", tests_passed=True),
    )
    outcome = run_agent(TASK, workspace, llm, approve=Approvals())
    assert outcome.tests_status == "stale"
    assert outcome.claim_mismatch is True
    assert "STALE" in outcome.report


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


def test_live_steps_are_emitted_for_each_action(workspace: Path) -> None:
    lines: list[str] = []
    run_agent(
        TASK,
        workspace,
        scripted(act("read_file", path="bill_splitter.py"), act("finish", summary="Done.", tests_passed=False)),
        emit=lines.append,
    )
    assert lines[0].startswith('-> read_file(path="bill_splitter.py")')
    assert lines[1].startswith("<- read")
