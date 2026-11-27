"""Run one validated knowledge-base command: shell=False, a timeout, and an output cap.

Every refusal returns exit code 2 and an 'error:' line, never an exception, so the agent
receives the reason as an ordinary tool result and can try again.
"""

import subprocess
from dataclasses import dataclass
from pathlib import Path

from app.docs_config import KB_COMMAND_TIMEOUT, KB_MAX_OUTPUT_CHARS
from app.kbshell.guard import validate


@dataclass(frozen=True)
class KbResult:
    command: str
    output: str
    exit_code: int
    read_paths: tuple[str, ...] = ()  # raw/ files the command read (turned into citations)


def execute_command(
    command: str,
    kb_root: Path,
    timeout_s: float = KB_COMMAND_TIMEOUT,
    max_chars: int = KB_MAX_OUTPUT_CHARS,
) -> KbResult:
    try:
        argv, read_paths = validate(command, kb_root)
    except ValueError as error:  # GuardError, or shlex's error on bad quoting
        return KbResult(command, f"$ {command}\nerror: {error}", 2)
    try:
        done = subprocess.run(
            argv,
            cwd=kb_root,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            shell=False,
            check=False,
        )
    except FileNotFoundError:
        return KbResult(
            command,
            f"$ {command}\nerror: {argv[0]} is not installed here. "
            "Use grep -n -m 20 PATTERN PATH instead.",
            127,
        )
    except subprocess.TimeoutExpired:
        return KbResult(
            command,
            f"$ {command}\nerror: timed out after {timeout_s:g}s; narrow the path or add -m.",
            124,
        )
    output = done.stdout + done.stderr
    if done.returncode == 1 and not output.strip():
        output = "(no matches)"
    if len(output) > max_chars:
        output = output[:max_chars] + "\n[output truncated: use sed -n or head to read a smaller part]"
    raw_reads = tuple(p for p in read_paths if p.startswith("raw/"))
    return KbResult(command, f"$ {command}\n{output}", done.returncode, raw_reads)
