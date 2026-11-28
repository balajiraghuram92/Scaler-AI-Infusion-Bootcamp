"""The agent loop. One question: each step is one model call, then the actions it asked for. ChatSession keeps the conversation."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Literal

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from app.config import DEFAULT_LIMITS, Limits
from app.errors import ActionError
from app.guards import Workspace
from app.prompts import SYSTEM_PROMPT
from app.report import build_report
from app.schemas import AgentAction, FinishCall, parse_actions
from app.state import Approver, RunLog, Searcher, TestStatus, ToolContext, deny_all
from app.tools.dispatch import execute

StopReason = Literal["finished", "step_limit", "model_error"]
Emitter = Callable[[str], None]
INTERRUPTED_NOTE = "(The previous question stopped before I finished: step limit or model error.)"


def _silent(_line: str) -> None:
    return None


@dataclass(frozen=True)
class RunOutcome:
    stop_reason: StopReason
    tests_status: TestStatus
    claim_mismatch: bool
    steps: int
    report: str
    log: RunLog


class ChatSession:
    """One conversation. Memory is the message list, resent on every call. new() clears it."""

    def __init__(
        self,
        llm: BaseChatModel,
        workspace: Path,
        limits: Limits = DEFAULT_LIMITS,
        approve: Approver = deny_all,
        emit: Emitter = _silent,
        search: Searcher | None = None,
    ) -> None:
        self.llm = llm
        self.ws = Workspace(workspace)
        self.limits = limits
        self.approve = approve  # the human answers every write and pytest run through this
        self.emit = emit  # live step lines for the terminal
        self.search = search  # None: web_search uses Tavily from TAVILY_API_KEY
        self.messages: list[BaseMessage] = []
        self.new()

    def new(self) -> None:
        self.messages = [SystemMessage(content=SYSTEM_PROMPT)]

    def ask(self, question: str) -> RunOutcome:
        ctx = ToolContext(ws=self.ws, log=RunLog(), limits=self.limits, approve=self.approve, search=self.search)
        if isinstance(self.messages[-1], HumanMessage):
            # The last question ended on an observation (step limit) or an outage, with no model reply.
            # Two human turns in a row break some providers, so a short note closes that turn first.
            self.messages.append(AIMessage(content=INTERRUPTED_NOTE))
        self.messages.append(HumanMessage(content=question))
        for step in range(1, self.limits.max_steps + 1):
            try:
                reply = self.llm.invoke(self.messages)
            except Exception as exc:  # provider down, timeout, bad key: stop cleanly and keep the record
                return _outcome(ctx.log, "model_error", f"model call failed ({type(exc).__name__})", None, step)
            text = _text_of(reply.content)
            self.messages.append(AIMessage(content=text))
            try:
                actions = parse_actions(text)
            except ActionError as exc:
                self.messages.append(HumanMessage(content=f"Observation: error: {exc}. Reply with one JSON action."))
                continue
            if isinstance(actions[0], FinishCall):  # schemas.py allows finish only alone
                return _outcome(ctx.log, "finished", actions[0].args.summary, actions[0].args.tests_passed, step)
            results = [f"{action.tool}: {self._run_one(ctx, action)}" for action in actions]
            self.messages.append(HumanMessage(content="Observation:\n" + "\n\n".join(results)))
        return _outcome(ctx.log, "step_limit", "", None, self.limits.max_steps)

    def _run_one(self, ctx: ToolContext, action: AgentAction) -> str:
        self.emit(f"-> {action.tool}({_args_text(action)})")
        result = execute(ctx, action)
        self.emit(f"<- {_summary(action.tool, result)}")
        return result


def run_agent(
    task: str,
    workspace: Path,
    llm: BaseChatModel,
    limits: Limits = DEFAULT_LIMITS,
    approve: Approver = deny_all,
    emit: Emitter = _silent,
    search: Searcher | None = None,
) -> RunOutcome:
    """One question in a new conversation. Used by the tests and by scripts."""
    return ChatSession(llm, workspace, limits, approve, emit, search).ask(task)


def _args_text(action: AgentAction) -> str:
    args = action.args.model_dump(exclude={"content"})  # the file body is never echoed to the terminal
    return ", ".join(f"{key}={json.dumps(value)[:60]}" for key, value in args.items())


def _summary(tool: str, result: str) -> str:
    lines = result.splitlines() or [""]
    if lines[0].startswith(("refused", "error", "The user REJECTED")):
        return lines[0]
    if tool == "read_file":
        return f"read {len(lines)} lines"
    if tool == "run_command" and len(lines) > 1:
        return f"{lines[0]} · {lines[-1]}"  # e.g. "exit code 1 · 1 failed, 3 passed in 0.03s"
    return lines[0]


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
