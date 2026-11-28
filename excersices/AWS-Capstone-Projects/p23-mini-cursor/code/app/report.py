"""Final report. The test status line comes from the tool result. A summary that contradicts it is withheld."""

from __future__ import annotations

from app.state import TestStatus

_STATUS_TEXT: dict[str, str] = {
    "passed": "PASSED",
    "failed": "FAILED",
    "error": "ERROR (pytest did not finish cleanly)",
    "stale": "STALE (files changed after the last pytest run; run pytest again)",
    "not_run": "NOT RUN",
}


def build_report(
    stop_reason: str,
    summary: str,
    steps: int,
    tests_status: TestStatus,
    claim_mismatch: bool,
) -> str:
    if stop_reason == "step_limit":
        head = f"Stopped: step limit reached after {steps} model replies, before the agent finished."
    elif stop_reason == "model_error":
        head = f"Stopped: {summary}."
    elif claim_mismatch:
        head = "Summary withheld: it disagrees with the tool result on whether the tests passed."
    else:
        head = summary
    return f"{head}\nTests (verified by the tool): {_STATUS_TEXT[tests_status]}"
