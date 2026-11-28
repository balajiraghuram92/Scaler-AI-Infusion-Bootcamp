"""P8 CLI and trace, offline: the card answers, the approve and reject paths, the trace order and the log file.

The CLI runs the same graph as the API, with the routed fake model and the sessions fixture (SQLite).
"""

import pytest

from app.cli import answer_card, parse_args, run_cli
from tests.fakes import RoutedFakeChat, standard_rules

ANALYSTS = {"score_analyst", "voice_of_customer", "churn_risk"}


def run_with(sessions, answers: list[str], argv: list[str] | None = None):
    """Run the CLI with scripted answers. The settings card takes two answers, the approval card one."""
    lines: list[str] = []
    replies = iter(answers)
    reply = run_cli(parse_args(argv or []), model=RoutedFakeChat(rules=standard_rules()),
                    session_factory=sessions, input_fn=lambda prompt: next(replies), out=lines.append)
    return reply, lines


def test_approve_path_queues_the_callbacks(sessions):
    reply, _ = run_with(sessions, ["house", "wealth clients", "y"])
    assert "Queued 10 callbacks" in reply


def test_reject_path_saves_nothing_and_says_so(sessions):
    reply, _ = run_with(sessions, ["house", "", "n"])
    assert "nothing was sent or saved" in reply


def test_trace_shows_the_three_analysts_before_the_planner(sessions):
    _, lines = run_with(sessions, ["house", "", "n"], ["--trace"])
    calls = [line for line in lines if line.startswith("CALL ")]
    assert set(calls[:3]) == {f"CALL {name}" for name in ANALYSTS}
    assert calls[3:] == ["CALL action_planner", "CALL report_writer"]
    # The planner starts only after every analyst has returned (fan-in).
    last_analyst_output = max(lines.index(f"OUTPUT {name}") for name in ANALYSTS)
    assert lines.index("CALL action_planner") > last_analyst_output


def test_log_dir_writes_one_trace_file(sessions, tmp_path):
    reply, lines = run_with(sessions, ["house", "", "n"], ["--log-dir", str(tmp_path / "logs")])
    # no --trace: no CALL/OUTPUT lines on the terminal; the cards are still shown so the person can answer them
    assert not any(line.startswith(("CALL ", "OUTPUT ")) for line in lines)
    assert lines[-1] == reply
    files = list((tmp_path / "logs").glob("trace-*.log"))
    assert len(files) == 1
    assert "CALL score_analyst" in files[0].read_text(encoding="utf-8")


def test_skip_style_answers_use_house_defaults():
    answers = iter(["", ""])
    card = {"kind": "input", "title": "Run settings", "prompt": "Pick the churn scenario."}
    value = answer_card(card, lambda prompt: next(answers), lambda line: None)
    assert value == {"scenario": "house", "focus": ""}


def test_unknown_card_kind_is_refused():
    with pytest.raises(ValueError, match="unknown card kind"):
        answer_card({"kind": "mystery"}, lambda prompt: "", lambda line: None)


def test_parse_args_defaults():
    args = parse_args([])
    assert args.question == "Why did NPS drop this quarter?"
    assert args.trace is False and args.log_dir is None and args.survey is None
