"""The agent loop. Each step is one model call, then one tool call or a finish. Live runs and tests share this code."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from app.config import DEFAULT_LIMITS, Limits
from app.errors import ActionError
from app.guards import Workspace
from app.prompts import SYSTEM_PROMPT
from app.report import build_report
from app.schemas import FinishCall, parse_action
from app.state import RunLog, RunOutcome, StopReason, ToolContext
from app.tools.dispatch import execute


def run_agent(
    task: str,
    workspace: Path,
    llm: BaseChatModel,
    limits: Limits = DEFAULT_LIMITS,
) -> RunOutcome:
    ctx = ToolContext(ws=Workspace(workspace), log=RunLog(), limits=limits)
    messages: list[BaseMessage] = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"Task: {task}"),
    ]
    for step in range(1, limits.max_steps + 1):
        try:
            reply = llm.invoke(messages)
        except Exception as exc:  # provider down, timeout, bad key: stop cleanly and keep the record
            return _outcome(ctx.log, "model_error", f"model call failed ({type(exc).__name__})", None, step)
        text = _text_of(reply.content)
        messages.append(AIMessage(content=text))
        try:
            action = parse_action(text)
        except ActionError as exc:
            messages.append(HumanMessage(content=f"Observation: error: {exc}. Reply with one JSON action."))
            continue
        if isinstance(action, FinishCall):
            return _outcome(ctx.log, "finished", action.args.summary, action.args.tests_passed, step)
        messages.append(HumanMessage(content=f"Observation: {execute(ctx, action)}"))
    return _outcome(ctx.log, "step_limit", "", None, limits.max_steps)


def _text_of(content: Any) -> str:
    """Chat models return a string or a list of content blocks. Keep only the text."""
    if isinstance(content, str):
        return content
    return "".join(block.get("text", "") for block in content if isinstance(block, dict))


def _outcome(
    log: RunLog,
    stop_reason: StopReason,
    summary: str,
    claimed_pass: bool | None,
    steps: int,
) -> RunOutcome:
    tests_status = log.test_status()  # the tool's view, never the model's
    verified_pass = tests_status == "passed"
    mismatch = claimed_pass is not None and claimed_pass != verified_pass
    report = build_report(stop_reason, summary, steps, tests_status, mismatch)
    return RunOutcome(
        stop_reason=stop_reason,
        tests_status=tests_status,
        claim_mismatch=mismatch,
        steps=steps,
        report=report,
        log=log,
    )
