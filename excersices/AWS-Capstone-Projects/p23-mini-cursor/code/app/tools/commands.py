"""run_command: the model's one command entry point. An allow-list, no shell, and secret names hidden from every output."""

from __future__ import annotations

import shlex
import subprocess

from app.errors import GuardError, ToolError
from app.guards import Workspace, is_hidden
from app.state import ToolContext
from app.tools.common import cap
from app.tools.runner import clean_env, run_tests

READ_ONLY = ("ls", "cat", "head", "tail", "wc", "grep", "find", "pwd")  # run freely
PYTEST_FLAGS = ("-q", "-v", "-x", "--tb=short")  # pytest runs only with approval, and only these flags
FORBIDDEN_CHARS = set("|;&<>`$\n")
BLOCKED_FIND = ("-exec", "-execdir", "-delete", "-ok", "-okdir", "-fprint", "-fprintf", "-fls")
GREP_SECRET_EXCLUDES = (  # a recursive grep must not read or name secret files
    "--exclude=.env*", "--exclude=*.pem", "--exclude=*.key", "--exclude=id_*",
    "--exclude-dir=.git", "--exclude-dir=.ssh", "--exclude-dir=.aws",
)


def run_command(ctx: ToolContext, command: str) -> str:
    if any(ch in FORBIDDEN_CHARS for ch in command):
        raise GuardError("Pipes, redirects, chaining (; && |) and $ are not allowed. Send one simple command.")
    try:
        argv = shlex.split(command)  # quoting only; no expansion, no globbing, no variables
    except ValueError as exc:
        raise ToolError(f"bad quoting: {exc}") from exc
    if not argv:
        raise ToolError("empty command")
    program, args = argv[0], argv[1:]
    if program == "pytest":
        return _pytest(ctx, args)
    if program not in READ_ONLY:
        allowed = ", ".join(sorted((*READ_ONLY, "pytest")))
        raise GuardError(f"'{program}' is not allowed. Allowed commands: {allowed}.")
    if program == "find" and any(option in args for option in BLOCKED_FIND):
        raise GuardError("find may only search (no -exec, -delete or -fprint).")
    for arg in args:
        _check_arg(ctx.ws, arg)
    if program == "grep":
        args = [*GREP_SECRET_EXCLUDES, *args]
    return _execute(ctx, [program, *args], program)


def _check_arg(ws: Workspace, arg: str) -> None:
    """An argument that looks like a path must resolve inside the workspace and pass the denylist."""
    if arg.startswith("-"):
        return  # a flag
    if "/" in arg or arg.startswith((".", "~")) or (ws.root / arg).exists():
        ws.resolve(arg)


def _pytest(ctx: ToolContext, args: list[str]) -> str:
    for arg in args:
        if arg in PYTEST_FLAGS:
            continue
        if arg.startswith("-"):
            raise GuardError(f"pytest flag not allowed: {arg}. Allowed flags: {', '.join(PYTEST_FLAGS)}.")
        ctx.ws.resolve(arg)  # a test file or folder inside the workspace
    return run_tests(ctx, tuple(args))


def _execute(ctx: ToolContext, argv: list[str], program: str) -> str:
    try:
        proc = subprocess.run(
            argv,
            cwd=ctx.ws.root,
            env=clean_env(),
            shell=False,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=ctx.limits.command_timeout_s,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ToolError(f"command timed out after {ctx.limits.command_timeout_s} s") from exc
    except OSError as exc:
        raise ToolError(f"could not run {program}: {type(exc).__name__}") from exc
    lines = [line for line in (proc.stdout + proc.stderr).splitlines() if not _hides_line(program, line)]
    text = "\n".join(lines) or "(no output)"
    return f"exit code {proc.returncode}\n" + cap(text, ctx.limits.max_output_chars)


def _hides_line(program: str, line: str) -> bool:
    """Drop output lines that name a secret: find prints the path first, ls prints the name last, grep prints file:line."""
    if program == "find":
        name = line.removeprefix("./")
    elif program == "ls":
        name = line.split()[-1] if line.split() else ""
    elif program == "grep":
        name = line.split(":", 1)[0] if ":" in line else ""
    else:
        return False
    return bool(name) and is_hidden(name)
