"""P8 CLI and trace, offline: card prompts, approve/reject paths, fan-in trace order, and log file."""

import pytest

from bots.nps_analyst.cli import answer_card, parse_args, run_cli
from tests.nps_analyst.fakes import InMemoryRunStore, RoutedFakeChat, standard_rules

ANALYSTS = {"score_analyst", "voice_of_customer", "churn_risk"}


def run_with(run_store: InMemoryRunStore, answers: list[str], argv: list[str] | None = None):
    lines: list[str] = []
    replies = iter(answers)
    reply = run_cli(
        parse_args(argv or []),
        model=RoutedFakeChat(rules=standard_rules()),
        run_store=run_store,
        input_fn=lambda prompt: next(replies),
        out=lines.append,
    )
    return reply, lines


def test_approve_path_queues_the_callbacks(run_store: InMemoryRunStore) -> None:
    reply, _ = run_with(run_store, ["house", "wealth clients", "y"])
    assert "Queued 10 callbacks" in reply


def test_reject_path_saves_nothing_and_says_so(run_store: InMemoryRunStore) -> None:
    reply, _ = run_with(run_store, ["house", "", "n"])
    assert "nothing was sent or saved" in reply


def test_trace_shows_the_three_analysts_before_the_planner(run_store: InMemoryRunStore) -> None:
    _, lines = run_with(run_store, ["house", "", "n"], ["--trace"])
    calls = [line for line in lines if line.startswith("CALL ")]
    assert set(calls[:3]) == {f"CALL {name}" for name in ANALYSTS}
    assert calls[3:] == ["CALL action_planner", "CALL report_writer"]
    last_analyst_output = max(lines.index(f"OUTPUT {name}") for name in ANALYSTS)
    assert lines.index("CALL action_planner") > last_analyst_output


def test_log_dir_writes_one_trace_file(run_store: InMemoryRunStore, tmp_path) -> None:
    reply, lines = run_with(run_store, ["house", "", "n"], ["--log-dir", str(tmp_path / "logs")])
    assert not any(line.startswith(("CALL ", "OUTPUT ")) for line in lines)
    assert lines[-1] == reply
    files = list((tmp_path / "logs").glob("trace-*.log"))
    assert len(files) == 1
    assert "CALL score_analyst" in files[0].read_text(encoding="utf-8")


def test_skip_style_answers_use_house_defaults() -> None:
    answers = iter(["", ""])
    card = {"kind": "input", "title": "Run settings", "prompt": "Pick the churn scenario."}
    value = answer_card(card, lambda prompt: next(answers), lambda line: None)
    assert value == {"scenario": "house", "focus": ""}


def test_unknown_card_kind_is_refused() -> None:
    with pytest.raises(ValueError, match="unknown card kind"):
        answer_card({"kind": "mystery"}, lambda prompt: "", lambda line: None)


def test_parse_args_defaults() -> None:
    args = parse_args([])
    assert args.question == "Why did NPS drop this quarter?"
    assert args.trace is False and args.log_dir is None and args.survey is None
