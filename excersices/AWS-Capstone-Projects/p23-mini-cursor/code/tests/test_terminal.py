"""Phase 7 terminal: the approval prompt answers only yes or y, and a closed input counts as no. Live steps are printed as given."""

from __future__ import annotations

import pytest

from app.terminal import ask_approval, show_step


@pytest.mark.parametrize(("answer", "expected"), [("y", True), ("YES", True), ("", False), ("n", False), ("maybe", False)])
def test_only_yes_is_a_yes(monkeypatch: pytest.MonkeyPatch, answer: str, expected: bool) -> None:
    monkeypatch.setattr("builtins.input", lambda prompt="": answer)
    assert ask_approval("write bill_splitter.py\n--- a/x\n+++ b/x\n-old\n+new\n") is expected


def test_a_closed_input_counts_as_no(monkeypatch: pytest.MonkeyPatch) -> None:
    def closed(prompt: str = "") -> str:
        raise EOFError

    monkeypatch.setattr("builtins.input", closed)
    assert ask_approval("run `pytest -q`") is False


def test_live_steps_are_printed_as_given(capsys: pytest.CaptureFixture[str]) -> None:
    show_step('-> run_command(command="pytest -q")')
    show_step("<- exit code 1 · 1 failed, 3 passed in 0.03s")
    out = capsys.readouterr().out
    assert 'run_command(command="pytest -q")' in out
    assert "1 failed, 3 passed" in out
