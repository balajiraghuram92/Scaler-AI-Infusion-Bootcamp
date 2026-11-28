"""Phase 3 action protocol: valid replies parse; extra fields, unknown tools, empty or oversized batches and a finish mixed into a batch are refused."""

from __future__ import annotations

import json

import pytest

from app.errors import ActionError
from app.schemas import FinishCall, FindFilesCall, ListFilesCall, ReadFileCall, RunCommandCall, parse_actions

FIVE = "[" + ", ".join(['{"tool": "list_files", "args": {}}'] * 5) + "]"

BAD_REPLIES = [
    "not json at all",
    '{"tool": "shell", "args": {"command": "rm -rf /"}}',
    '{"tool": "run_tests", "args": {}}',  # replaced by run_command in Phase 4
    '{"tool": "run_command", "args": {"command": "ls", "cwd": "/"}}',  # extra field
    '{"tool": "run_command", "args": {}}',  # command is required
    '{"tool": "read_file", "args": {"path": "bill_splitter.py", "extra": 1}}',
    '{"tool": "finish", "args": {"summary": "done"}}',  # tests_passed is required
    "[]",
    FIVE,
    '[{"tool": "finish", "args": {"summary": "a", "tests_passed": true}}, {"tool": "list_files", "args": {}}]',
]


def test_parses_a_valid_read() -> None:
    (action,) = parse_actions('{"tool": "read_file", "args": {"path": "bill_splitter.py"}}')
    assert isinstance(action, ReadFileCall)


def test_list_files_path_defaults_to_the_root() -> None:
    (action,) = parse_actions('{"tool": "list_files", "args": {}}')
    assert isinstance(action, ListFilesCall)
    assert action.args.path == "."


def test_parses_find_and_run_command() -> None:
    find, command = parse_actions(
        '[{"tool": "find_files", "args": {"pattern": "**/*.py"}}, '
        '{"tool": "run_command", "args": {"command": "pytest -q"}}]'
    )
    assert isinstance(find, FindFilesCall)
    assert isinstance(command, RunCommandCall)
    assert command.args.command == "pytest -q"


def test_accepts_json_inside_a_code_fence() -> None:
    (action,) = parse_actions('```json\n{"tool": "list_files", "args": {}}\n```')
    assert isinstance(action, ListFilesCall)


def test_a_batch_of_reads_keeps_its_order() -> None:
    reads = parse_actions(json.dumps([
        {"tool": "read_file", "args": {"path": "bill_splitter.py"}},
        {"tool": "read_file", "args": {"path": "test_bill_splitter.py"}},
    ]))
    assert [action.args.path for action in reads] == ["bill_splitter.py", "test_bill_splitter.py"]


def test_finish_alone_is_accepted() -> None:
    (action,) = parse_actions('{"tool": "finish", "args": {"summary": "done", "tests_passed": true}}')
    assert isinstance(action, FinishCall)


@pytest.mark.parametrize("reply", BAD_REPLIES)
def test_refuses_invalid_replies(reply: str) -> None:
    with pytest.raises(ActionError):
        parse_actions(reply)
