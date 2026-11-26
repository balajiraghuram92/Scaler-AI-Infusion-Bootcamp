"""run_tests: the only way the agent runs code. Fixed argv, no shell, a timeout, and a cleared environment."""

from __future__ import annotations

import os
import subprocess
import sys

from app.config import PYTEST_ARGV
from app.state import TestRun, ToolContext
from app.tools.common import cap

# Only these variables reach the test process, so API keys loaded from .env stay out of it.
KEEP_ENV = ("PATH", "SYSTEMROOT", "HOME", "USERPROFILE", "TMPDIR", "TEMP", "TMP", "LANG")


def _clean_env() -> dict[str, str]:
    env = {name: os.environ[name] for name in KEEP_ENV if name in os.environ}
    env["PYTHONDONTWRITEBYTECODE"] = "1"  # no __pycache__ written into the workspace
    return env


def _run_pytest(ctx: ToolContext) -> TestRun:
    argv = [sys.executable, *PYTEST_ARGV]  # no model output reaches this list
    try:
        proc = subprocess.run(
            argv,
            cwd=ctx.ws.root,
            env=_clean_env(),
            shell=False,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=ctx.limits.test_timeout_s,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return TestRun("error", None, f"timed out after {ctx.limits.test_timeout_s} s")
    except OSError as exc:
        return TestRun("error", None, f"could not start pytest: {type(exc).__name__}")
    output = proc.stdout + proc.stderr
    if proc.returncode == 0:
        status = "passed"
    elif proc.returncode == 1 and "No module named pytest" not in output:
        status = "failed"
    else:
        status = "error"  # interrupted, usage error, no tests collected, or pytest missing
    return TestRun(status, proc.returncode, output)


def run_tests(ctx: ToolContext) -> str:
    """Run pytest, record the result, and return the observation the model sees."""
    run = _run_pytest(ctx)
    ctx.log.test_runs.append(run)
    ctx.log.tests_stale = False
    header = f"tests {run.status} (exit code {run.exit_code})"
    return header + "\n" + cap(run.output, ctx.limits.max_output_chars)
