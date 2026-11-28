"""pytest runs: the only way the agent runs project code. Human approval first, fixed argv, no shell, a timeout, a cleared environment.

27 Nov fix pass: a timeout kills the whole process tree (a grandchild that keeps the output pipe open
used to hang the run on Windows), and an opt-in sandbox wrapper can be set by the learner.
"""

from __future__ import annotations

import contextlib
import os
import shlex
import signal
import subprocess
import sys

from app.config import PYTEST_ARGV
from app.state import TestRun, ToolContext
from app.tools.common import cap

# Only these variables reach child processes, so API keys loaded from .env stay out of them.
KEEP_ENV = ("PATH", "SYSTEMROOT", "HOME", "USERPROFILE", "TMPDIR", "TEMP", "TMP", "LANG")
# Opt-in wrapper for the test process, for example: MINI_CURSOR_TEST_SANDBOX="firejail --net=none --quiet".
# The learner sets it in the environment; the model cannot. It is split into words and never run through a shell.
SANDBOX_ENV = "MINI_CURSOR_TEST_SANDBOX"
DRAIN_TIMEOUT_S = 5  # after a kill, how long to wait for the output pipes to close


def clean_env() -> dict[str, str]:
    env = {name: os.environ[name] for name in KEEP_ENV if name in os.environ}
    env["PYTHONDONTWRITEBYTECODE"] = "1"  # no __pycache__ written into the workspace
    return env


def sandbox_prefix() -> list[str]:
    """Words to put in front of the pytest argv when the sandbox variable is set; [] when it is not."""
    raw = os.environ.get(SANDBOX_ENV, "").strip()
    return shlex.split(raw) if raw else []


def _own_group_kwargs() -> dict[str, int | bool]:
    """Start the child in its own process group, so a timeout can reach every process it started."""
    if os.name == "nt":
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


def kill_tree(proc: subprocess.Popen) -> None:
    """Kill the child and its descendants. Windows: taskkill /T walks the tree. POSIX: kill the session's group."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True, check=False)
    else:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid, signal.SIGKILL)
    with contextlib.suppress(OSError):
        proc.kill()


def run_captured(argv: list[str], cwd: os.PathLike[str], timeout_s: int) -> tuple[str, int | None]:
    """Run argv with no shell, a cleared environment and a process-tree kill on timeout.

    Returns (stdout + stderr, exit code). Raises subprocess.TimeoutExpired after the tree is killed.
    """
    proc = subprocess.Popen(
        argv,
        cwd=cwd,
        env=clean_env(),
        shell=False,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
        **_own_group_kwargs(),
    )
    try:
        out, err = proc.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        kill_tree(proc)
        with contextlib.suppress(subprocess.TimeoutExpired, ValueError, OSError):
            proc.communicate(timeout=DRAIN_TIMEOUT_S)  # bounded: a pipe may stay open if the kill failed
        raise
    return (out or "") + (err or ""), proc.returncode


def _run_pytest(ctx: ToolContext, extra: tuple[str, ...]) -> TestRun:
    try:
        # extra was checked by run_command; the model adds nothing else to the argv
        # PYTEST_ARGV already passes -q; a second -q from the model would make -qq, which drops the "N passed" summary line
        argv = [*sandbox_prefix(), sys.executable, *PYTEST_ARGV, *(arg for arg in extra if arg != "-q")]
        output, code = run_captured(argv, ctx.ws.root, ctx.limits.test_timeout_s)
    except subprocess.TimeoutExpired:
        return TestRun("error", None, f"timed out after {ctx.limits.test_timeout_s} s")
    except ValueError:
        return TestRun("error", None, f"{SANDBOX_ENV} is not a valid list of words")
    except OSError as exc:
        return TestRun("error", None, f"could not start pytest: {type(exc).__name__}")
    if code == 0:
        status = "passed"
    elif code == 1 and "No module named pytest" not in output:
        status = "failed"
    else:
        status = "error"  # interrupted, usage error, no tests collected, or pytest missing
    return TestRun(status, code, output)


def run_tests(ctx: ToolContext, extra: tuple[str, ...] = ()) -> str:
    """Ask the human, run pytest, record the result, and return the observation the model sees."""
    shown = " ".join(["pytest", *extra])
    if not ctx.approve(f"run `{shown}`"):
        return f"The user REJECTED running `{shown}`. Ask what they want instead."
    run = _run_pytest(ctx, extra)
    ctx.log.test_runs.append(run)
    ctx.log.tests_stale = False
    header = f"tests {run.status} (exit code {run.exit_code})"
    return header + "\n" + cap(run.output, ctx.limits.max_output_chars)
