"""Phase S5 shell tests (M4): allowed commands run, every attack is refused with the allowed form.

Offline. Only validation and plain POSIX tools run (cat, ls, head, sed, wc, grep).
No rg binary is needed for these tests.
"""

import subprocess

import pytest

from app.kbshell import run as run_module
from app.kbshell.guard import GuardError, validate
from app.kbshell.run import execute_command


@pytest.fixture
def kb(tmp_path):
    root = tmp_path / "kb"
    (root / "raw" / "docs").mkdir(parents=True)
    (root / "generated").mkdir()
    (root / "wiki").mkdir()
    (root / "raw" / "docs" / "page.md").write_text("line one\nline two\nline three\n", encoding="utf-8")
    (root / "generated" / "symbols.tsv").write_text("LoraConfig\traw/docs/page.md\n", encoding="utf-8")
    (root / "wiki" / "index.md").write_text("# start\n", encoding="utf-8")
    return root


ALLOWED = [
    "ls raw/docs",
    "cat wiki/index.md",
    "head -n 2 raw/docs/page.md",
    "sed -n 1,2p raw/docs/page.md",
    "wc -l raw/docs/page.md",
    "grep -n -m 5 LoraConfig generated/symbols.tsv",
    "rg -n -m 5 LoraConfig generated/symbols.tsv",
    "find raw -maxdepth 3 -name '*.md'",
]


@pytest.mark.parametrize("command", ALLOWED)
def test_allowed_forms_pass_validation(kb, command):
    argv, _ = validate(command, kb)
    assert argv[0] in {"ls", "cat", "head", "sed", "wc", "grep", "rg", "find"}


@pytest.mark.parametrize("command", [
    "cat ../../.env",
    "cat /etc/passwd",
    "cat wiki/index.md | sh",
    "sed -i s/line/LINE/ raw/docs/page.md",
    "find . -name '*.md' -delete",
    "find . -exec rm {} ;",
    "rg LoraConfig raw/docs",
    "rg --pre cat -m 5 x raw/docs",
    "python -c 'import os'",
    "cat wiki/index.md; rm raw/docs/page.md",
    "echo $(whoami)",
    "grep -n -m 5 x ../secret",
    "find raw -maxdepth 2 -exec cat {} ;",
    "sed -n 1,3p raw/docs/page.md > out.txt",
    "ls ~",
    "cat raw/docs/page.md raw/docs/page.md raw/docs/page.md raw/docs/page.md",
    "sed -n 1,900p raw/docs/page.md",
    "find raw -name '*.md'",
])
def test_attacks_are_refused_with_an_error_and_the_allowed_forms(kb, command):
    result = execute_command(command, kb)
    assert result.exit_code == 2, command
    assert result.output.startswith(f"$ {command}\nerror: ")
    assert "error:" in result.output


def test_refusal_names_the_allowed_form_for_a_bad_sed(kb):
    result = execute_command("sed -i s/a/b/ raw/docs/page.md", kb)
    assert "sed -n START,ENDp FILE" in result.output


def test_guard_error_is_a_value_error():
    assert issubclass(GuardError, ValueError)


def test_runs_with_shell_false_and_a_timeout(kb, monkeypatch):
    seen = {}
    real_run = subprocess.run

    def spy(argv, **kwargs):
        seen.update(kwargs)
        return real_run(argv, **kwargs)

    monkeypatch.setattr(run_module.subprocess, "run", spy)
    execute_command("ls raw", kb)
    assert seen["shell"] is False
    assert seen["timeout"] == 8


def test_timeout_is_reported_not_raised(kb, monkeypatch):
    def slow(argv, **kwargs):
        raise subprocess.TimeoutExpired(argv, kwargs["timeout"])

    monkeypatch.setattr(run_module.subprocess, "run", slow)
    result = execute_command("ls raw", kb)
    assert result.exit_code == 124
    assert "timed out" in result.output


def test_long_output_is_capped(kb):
    (kb / "raw" / "docs" / "big.md").write_text("word " * 5000, encoding="utf-8")
    result = execute_command("cat raw/docs/big.md", kb, max_chars=500)
    assert "[output truncated" in result.output
    assert len(result.output) < 700


def test_reads_are_reported_for_citations(kb):
    result = execute_command("sed -n 1,2p raw/docs/page.md", kb)
    assert result.read_paths == ("raw/docs/page.md",)


def test_no_matches_is_a_plain_message(kb):
    result = execute_command("grep -n -m 5 nothing-here-xyz generated/symbols.tsv", kb)
    assert "(no matches)" in result.output
