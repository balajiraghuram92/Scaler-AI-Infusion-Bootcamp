"""Action protocol: valid replies parse. Extra fields, unknown tools and free-form test commands are refused."""

from __future__ import annotations

import pytest

from app.errors import ActionError
from app.schemas import ListFilesCall, ReadFileCall, RunTestsCall, parse_action

BAD_REPLIES = [
    "not json at all",
    '{"tool": "shell", "args": {"command": "rm -rf /"}}',
    '{"tool": "run_tests", "args": {"command": "pytest -x"}}',
    '{"tool": "read_file", "args": {"path": "calc.py", "extra": 1}}',
    '{"tool": "finish", "args": {"summary": "done"}}',
]


def test_parses_a_valid_read() -> None:
    assert isinstance(parse_action('{"tool": "read_file", "args": {"path": "calc.py"}}'), ReadFileCall)


def test_accepts_json_inside_a_code_fence() -> None:
    assert isinstance(parse_action('```json\n{"tool": "list_files", "args": {}}\n```'), ListFilesCall)


def test_run_tests_takes_no_arguments() -> None:
    assert isinstance(parse_action('{"tool": "run_tests", "args": {}}'), RunTestsCall)


@pytest.mark.parametrize("reply", BAD_REPLIES)
def test_refuses_invalid_replies(reply: str) -> None:
    with pytest.raises(ActionError):
        parse_action(reply)
