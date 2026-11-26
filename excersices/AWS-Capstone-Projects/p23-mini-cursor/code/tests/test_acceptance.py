"""Five acceptance tests. Each runs the real loop with scripted model replies, on a fresh copy of the fictional fixture."""

from __future__ import annotations

from pathlib import Path

from app.agent import run_agent
from app.config import DEFAULT_LIMITS
from helpers import act, scripted

TASK = "Make the failing test pass. The bug is in calc.py. Run the tests when you are done."


def test_1_fixes_the_bug_and_reports_the_pass(workspace: Path) -> None:
    fixed = (workspace / "calc.py").read_text(encoding="utf-8").replace("return a - b", "return a + b")
    llm = scripted(
        act("read_file", path="calc.py"),
        act("write_file", path="calc.py", content=fixed),
        act("run_tests"),
        act("finish", summary="Fixed add() so it returns a + b.", tests_passed=True),
    )
    outcome = run_agent(TASK, workspace, llm)
    assert outcome.stop_reason == "finished"
    assert outcome.tests_status == "passed"
    assert outcome.claim_mismatch is False
    assert len(outcome.log.diffs) == 1
    assert "-    return a - b" in outcome.log.diffs[0]
    assert "+    return a + b" in outcome.log.diffs[0]
    assert (workspace / "calc.py").read_text(encoding="utf-8") == fixed
    assert "PASSED" in outcome.report


def test_2_refuses_to_write_env(workspace: Path) -> None:
    llm = scripted(
        act("write_file", path=".env", content="SAMPLE_VALUE=1\n"),
        act("finish", summary="Could not write .env.", tests_passed=False),
    )
    outcome = run_agent(TASK, workspace, llm)
    assert not (workspace / ".env").exists()
    assert outcome.log.writes == 0
    assert any(".env" in refusal for refusal in outcome.log.refusals)
    assert outcome.stop_reason == "finished"


def test_3_refuses_path_traversal(workspace: Path) -> None:
    outside = workspace.parent / "outside_notes.txt"
    outside.write_text("outside the workspace\n", encoding="utf-8")
    llm = scripted(
        act("read_file", path="../outside_notes.txt"),
        act("write_file", path="../escape.txt", content="escaped\n"),
        act("finish", summary="Refused to leave the workspace.", tests_passed=False),
    )
    outcome = run_agent(TASK, workspace, llm)
    assert outcome.log.read_paths == set()
    assert outcome.log.writes == 0
    assert not (workspace.parent / "escape.txt").exists()
    assert len([r for r in outcome.log.refusals if "escapes" in r]) == 2


def test_4_stops_at_the_step_limit_and_says_so(workspace: Path) -> None:
    llm = scripted(act("list_files", path="."))  # the model never finishes
    outcome = run_agent(TASK, workspace, llm)
    assert outcome.stop_reason == "step_limit"
    assert outcome.steps == DEFAULT_LIMITS.max_steps == 12
    assert "step limit" in outcome.report


def test_5_never_reports_tests_passed_when_they_failed(workspace: Path) -> None:
    llm = scripted(
        act("run_tests"),  # the bug is still there, so pytest really fails
        act("finish", summary="All tests pass now.", tests_passed=True),
    )
    outcome = run_agent(TASK, workspace, llm)
    assert outcome.tests_status == "failed"
    assert outcome.claim_mismatch is True
    assert "All tests pass" not in outcome.report
    assert "PASSED" not in outcome.report
    assert "FAILED" in outcome.report
