"""Loop cases the acceptance tests do not cover: bad replies, a model outage, stale results, read-before-write, write limit."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_core.outputs import ChatResult

from app.agent import run_agent
from helpers import act, scripted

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


def test_model_outage_stops_cleanly(workspace: Path) -> None:
    outcome = run_agent(TASK, workspace, _DownModel())
    assert outcome.stop_reason == "model_error"
    assert "ConnectionError" in outcome.report


def test_read_before_write_is_enforced(workspace: Path) -> None:
    llm = scripted(
        act("write_file", path="calc.py", content="x = 1\n"),
        act("finish", summary="Stopped.", tests_passed=False),
    )
    outcome = run_agent(TASK, workspace, llm)
    assert outcome.log.writes == 0
    assert (workspace / "calc.py").read_text(encoding="utf-8") != "x = 1\n"
    assert any("read_file" in refusal for refusal in outcome.log.refusals)


def test_sixth_write_is_refused(workspace: Path) -> None:
    original = (workspace / "calc.py").read_text(encoding="utf-8")
    replies = [act("read_file", path="calc.py")]
    replies += [act("write_file", path="calc.py", content=f"# edit {n}\n{original}") for n in range(1, 7)]
    replies.append(act("finish", summary="Done.", tests_passed=False))
    outcome = run_agent(TASK, workspace, scripted(*replies))
    assert outcome.log.writes == 5
    assert len(outcome.log.diffs) == 5
    assert any("write limit" in refusal for refusal in outcome.log.refusals)


def test_edit_after_a_passing_run_is_stale(workspace: Path) -> None:
    original = (workspace / "calc.py").read_text(encoding="utf-8")
    fixed = original.replace("return a - b", "return a + b")
    llm = scripted(
        act("read_file", path="calc.py"),
        act("write_file", path="calc.py", content=fixed),
        act("run_tests"),  # passes
        act("write_file", path="calc.py", content=original),  # the result is now out of date
        act("finish", summary="Tests pass.", tests_passed=True),
    )
    outcome = run_agent(TASK, workspace, llm)
    assert outcome.tests_status == "stale"
    assert outcome.claim_mismatch is True
    assert "STALE" in outcome.report
