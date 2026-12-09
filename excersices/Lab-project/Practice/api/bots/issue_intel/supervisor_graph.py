"""LangGraph multi-agent supervisor: triage -> fix -> backport (subgraph) -> review (interrupt) ([DESIGN]).

Records per-stage timing, attempts, tokens, and USD cost in `state["stages"]`.
"""

from __future__ import annotations

import asyncio
import re
import tempfile
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Literal, TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.store.base import BaseStore
from langgraph.types import Command, interrupt
from pydantic import BaseModel

from bots.issue_intel.agents import FixAgent, IssueIntelMCPClient, TriageAgent, TriageResult
from bots.issue_intel.backport import Adapter
from bots.issue_intel.gitops import run_git
from bots.issue_intel.graph import build_backport_graph
from bots.issue_intel.repo_fixture import build_acme_repo
from bots.issue_intel.schemas import BranchResult, PRRecord
from core.llminfo import extract_text

_TICKET_RE = re.compile(r"\b(ACME-\d+)\b", re.IGNORECASE)

# ASSUMPTION: list-price USD per 1M tokens for run-summary cost estimation.
INPUT_USD_PER_MTOK = 3.00
OUTPUT_USD_PER_MTOK = 15.00
DEFAULT_MAX_STEPS = 12


class StageRecord(BaseModel):
    """Per-stage trace stored in graph state for latency and cost reporting."""

    name: str
    start: float
    end: float
    attempt: int = 1
    tokens_in: int = 0
    tokens_out: int = 0
    cost: float = 0.0


class SupervisorRoute(BaseModel):
    """Structured routing decision emitted by an optional LLM supervisor."""

    next_node: Literal["triage", "fix", "backport", "review", "__end__"]
    reason: str = ""


class SupervisorState(TypedDict, total=False):
    """Shared state spanning supervisor, triage, fix, embedded backport subgraph, and review."""

    message: str
    repo_path: str
    ticket: str
    affected_versions: list[str]
    eol: list[str]
    regression_path: str
    regression_source: str

    triage: dict[str, Any]
    fix_sha: str
    fix_diff: str
    fix_attempts: int
    fix_passed: bool
    fix_reason: str

    targets: list[str]
    results: list[dict[str, Any]]
    pr_records: list[dict[str, Any]]
    approval: dict[str, Any] | None

    outcome: str
    stages: list[dict[str, Any]]
    steps: int
    max_steps: int
    reply: str


def _cost_usd(tokens_in: int, tokens_out: int) -> float:
    return round((tokens_in * INPUT_USD_PER_MTOK + tokens_out * OUTPUT_USD_PER_MTOK) / 1_000_000, 6)


def _stage_dict(name: str, start: float, end: float, *, attempt: int = 1, tokens_in: int = 0, tokens_out: int = 0) -> dict[str, Any]:
    return StageRecord(
        name=name,
        start=round(start, 4),
        end=round(end, 4),
        attempt=attempt,
        tokens_in=tokens_in,
        tokens_out=tokens_out,
        cost=_cost_usd(tokens_in, tokens_out),
    ).model_dump(mode="json")


def _expected_next_stage(state: SupervisorState) -> str:
    # PATCH-POINT CA3-a: supervisor routing function — deterministic state-machine guardrails.
    if "triage" not in state:
        return "triage"
    if "fix_passed" not in state:
        return "fix"
    if not state.get("fix_passed"):
        return END
    if "results" not in state:
        return "backport"
    if "approval" not in state:
        return "review"
    return END


def format_run_summary(state: Mapping[str, Any]) -> str:
    """Format a concise per-stage latency, token, and cost summary."""
    stages = [StageRecord.model_validate(s) for s in state.get("stages", [])]
    total_ms = sum((s.end - s.start) * 1000 for s in stages)
    total_in = sum(s.tokens_in for s in stages)
    total_out = sum(s.tokens_out for s in stages)
    total_cost = sum(s.cost for s in stages)
    lines = [
        f"Run summary ({state.get('ticket', 'ACME-123')}): outcome={state.get('outcome', 'unknown')} "
        f"latency={total_ms:.1f}ms tokens={total_in}/{total_out} cost=${total_cost:.6f}"
    ]
    for s in stages:
        lines.append(
            f"  - {s.name} (attempt={s.attempt}): {(s.end - s.start) * 1000:.1f}ms "
            f"tokens={s.tokens_in}/{s.tokens_out} cost=${s.cost:.6f}"
        )
    return "\n".join(lines)


def _resolve_ticket(state: SupervisorState) -> str:
    if state.get("ticket"):
        return str(state["ticket"])
    msg = str(state.get("message") or "")
    m = _TICKET_RE.search(msg)
    return m.group(1).upper() if m else "ACME-123"


def _ensure_repo_path(state: SupervisorState) -> str:
    if state.get("repo_path"):
        return str(state["repo_path"])
    tmp_dir = Path(tempfile.mkdtemp(prefix="issue_intel_live_"))
    repo = build_acme_repo(tmp_dir)
    run_git(repo.path, "checkout", "-q", "main")
    run_git(repo.path, "reset", "--hard", f"{repo.fix_sha}^")
    return str(repo.path)


def build_supervisor_graph(
    *,
    triage_llm: BaseChatModel | None = None,
    fix_llm: BaseChatModel | None = None,
    adapter: Adapter,
    mcp_client: IssueIntelMCPClient | None = None,
    supervisor_llm: BaseChatModel | None = None,
    retriever: Any | None = None,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
    store: BaseStore | None = None,
    max_fix_attempts: int = 3,
    default_max_steps: int = DEFAULT_MAX_STEPS,
) -> Any:
    """Compile `supervisor -> (triage | fix | backport_subgraph | review)` with step cap and review interrupt."""
    triage_agent = TriageAgent(llm=triage_llm, mcp_client=mcp_client, retriever=retriever)
    fix_agent = FixAgent(llm=fix_llm, max_attempts=max_fix_attempts)
    backport_subgraph = build_backport_graph(adapter, include_approval=False)

    def supervisor(state: SupervisorState) -> Command[str]:
        steps = int(state.get("steps", 0))
        cap = int(state.get("max_steps", default_max_steps))
        if steps >= cap:
            return Command(
                goto=END,
                update={
                    "outcome": "needs_human",
                    "reply": f"Stopped: supervisor step cap ({cap}) reached.",
                },
            )

        expected = _expected_next_stage(state)
        if supervisor_llm is not None and expected != END:
            # Even when an LLM supervisor is wired, enforce the state-machine transition allowlist so
            # prompt injections in Jira/Slack text can never skip fix or jump straight to approval.
            msg = supervisor_llm.invoke(
                [
                    SystemMessage(content='Choose next_node as JSON: {"next_node": "triage|fix|backport|review|__end__", "reason": "..."}'),
                    HumanMessage(content=f"Done keys: {sorted(state.keys())}. Expected next: {expected}"),
                ]
            )
            raw = extract_text(msg.content).strip()
            try:
                start_i, end_i = raw.find("{"), raw.rfind("}")
                proposed = SupervisorRoute.model_validate_json(raw[start_i : end_i + 1]).next_node
            except Exception:
                proposed = expected
            next_node = expected if proposed != expected else proposed
        else:
            next_node = expected

        update: dict[str, Any] = {"steps": steps + 1}
        if next_node == END and state.get("fix_passed") is False:
            update["outcome"] = "needs_human"
            update["reply"] = state.get("fix_reason", "Fix attempts exhausted.")
        return Command(goto=next_node, update=update)

    def triage(state: SupervisorState, config: RunnableConfig) -> Command[str]:
        t0 = time.perf_counter()
        ticket = _resolve_ticket(state)
        repo_path = _ensure_repo_path(state)
        raw_scopes = (config.get("configurable") or {}).get("allowed_scopes")
        scopes = frozenset(raw_scopes) if raw_scopes else frozenset({"public", "internal"})
        result, tok_in, tok_out = triage_agent.run(ticket, allowed_scopes=scopes)
        t1 = time.perf_counter()
        stages = [*state.get("stages", []), _stage_dict("triage", t0, t1, tokens_in=tok_in, tokens_out=tok_out)]
        versions = state.get("affected_versions") or result.affected_versions
        return Command(
            goto="supervisor",
            update={
                "ticket": ticket,
                "repo_path": repo_path,
                "triage": result.model_dump(mode="json"),
                "affected_versions": versions,
                "stages": stages,
            },
        )

    def fix(state: SupervisorState) -> Command[str]:
        t0 = time.perf_counter()
        ticket = state.get("ticket") or "ACME-123"
        triage_model = TriageResult.model_validate(state["triage"])
        reg_path = state.get("regression_path") or "tests/test_acme123_regression.py"
        reg_source = state.get("regression_source") or (
            "from acme_engine.billing import compute_invoice_total\n\n\n"
            "def test_rounds_once_on_total():\n"
            "    assert compute_invoice_total([0.125, 0.125, 0.125], 0.0) == 0.38\n"
        )
        outcome = fix_agent.run(Path(state["repo_path"]), ticket, triage_model, reg_path, reg_source)
        t1 = time.perf_counter()
        stages = [
            *state.get("stages", []),
            _stage_dict(
                "fix",
                t0,
                t1,
                attempt=max(outcome.attempts, 1),
                tokens_in=outcome.tokens_in,
                tokens_out=outcome.tokens_out,
            ),
        ]
        update: dict[str, Any] = {
            "fix_passed": outcome.fixed,
            "fix_attempts": outcome.attempts,
            "fix_diff": outcome.fix_diff,
            "fix_reason": outcome.reason,
            "stages": stages,
        }
        if outcome.fix_sha:
            update["fix_sha"] = outcome.fix_sha
        return Command(goto="supervisor", update=update)

    def backport(state: SupervisorState) -> Command[str]:
        t0 = time.perf_counter()
        out = backport_subgraph.invoke(state)
        t1 = time.perf_counter()
        stages = [*state.get("stages", []), _stage_dict("backport", t0, t1)]
        return Command(
            goto="supervisor",
            update={
                "targets": out.get("targets", []),
                "results": out.get("results", []),
                "stages": stages,
            },
        )

    def review(state: SupervisorState) -> Command[str]:
        t0 = time.perf_counter()
        # Pure computation only above interrupt(): nodes re-run from the top on resume.
        records = [
            PRRecord(
                branch=r.branch,
                outcome=r.outcome,
                diff=r.diff,
                tests_passed=r.tests_passed,
            ).model_dump(mode="json")
            for r in (BranchResult.model_validate(d) for d in state.get("results", []))
        ]
        decision = interrupt(
            {
                "ticket": state.get("ticket", "ACME-123"),
                "fix_diff": state.get("fix_diff", ""),
                "pr_records": records,
            }
        )
        t1 = time.perf_counter()
        approved = bool((decision or {}).get("approved", True)) if isinstance(decision, dict) else bool(decision)
        outcome = "approved" if approved else "rejected"
        stages = [*state.get("stages", []), _stage_dict("review", t0, t1)]
        return Command(
            goto="supervisor",
            update={
                "pr_records": records,
                "approval": decision,
                "outcome": outcome,
                "stages": stages,
                "reply": f"{state.get('ticket', 'ACME-123')} {outcome}: {len(records)} backport PR record(s).",
            },
        )

    builder = StateGraph(SupervisorState)
    builder.add_node("supervisor", supervisor)
    builder.add_node("triage", triage)
    builder.add_node("fix", fix)
    builder.add_node("backport", backport)
    builder.add_node("review", review)
    builder.add_edge(START, "supervisor")
    return builder.compile(checkpointer=checkpointer, store=store)


def build_async_supervisor_graph(
    *,
    triage_llm: BaseChatModel | None = None,
    fix_llm: BaseChatModel | None = None,
    adapter: Adapter,
    mcp_client: IssueIntelMCPClient | None = None,
    supervisor_llm: BaseChatModel | None = None,
    retriever: Any | None = None,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
    store: BaseStore | None = None,
    max_fix_attempts: int = 3,
    default_max_steps: int = DEFAULT_MAX_STEPS,
) -> Any:
    """Async-safe supervisor graph wrapping blocking git/subprocess/LLM calls in `asyncio.to_thread`."""
    triage_agent = TriageAgent(llm=triage_llm, mcp_client=mcp_client, retriever=retriever)
    fix_agent = FixAgent(llm=fix_llm, max_attempts=max_fix_attempts)
    backport_subgraph = build_backport_graph(adapter, include_approval=False)

    async def supervisor(state: SupervisorState) -> Command[str]:
        steps = int(state.get("steps", 0))
        cap = int(state.get("max_steps", default_max_steps))
        if steps >= cap:
            return Command(
                goto=END,
                update={"outcome": "needs_human", "reply": f"Stopped: supervisor step cap ({cap}) reached."},
            )
        expected = _expected_next_stage(state)
        if supervisor_llm is not None and expected != END:
            msg = await asyncio.to_thread(
                supervisor_llm.invoke,
                [
                    SystemMessage(content='Choose next_node as JSON: {"next_node": "triage|fix|backport|review|__end__", "reason": "..."}'),
                    HumanMessage(content=f"Done keys: {sorted(state.keys())}. Expected next: {expected}"),
                ],
            )
            raw = extract_text(msg.content).strip()
            try:
                start_i, end_i = raw.find("{"), raw.rfind("}")
                proposed = SupervisorRoute.model_validate_json(raw[start_i : end_i + 1]).next_node
            except Exception:
                proposed = expected
            next_node = expected if proposed != expected else proposed
        else:
            next_node = expected

        update: dict[str, Any] = {"steps": steps + 1}
        if next_node == END and state.get("fix_passed") is False:
            update["outcome"] = "needs_human"
            update["reply"] = state.get("fix_reason", "Fix attempts exhausted.")
        return Command(goto=next_node, update=update)

    async def triage(state: SupervisorState, config: RunnableConfig) -> Command[str]:
        t0 = time.perf_counter()
        ticket = _resolve_ticket(state)
        repo_path = await asyncio.to_thread(_ensure_repo_path, state)
        raw_scopes = (config.get("configurable") or {}).get("allowed_scopes")
        scopes = frozenset(raw_scopes) if raw_scopes else frozenset({"public", "internal"})
        result, tok_in, tok_out = await asyncio.to_thread(triage_agent.run, ticket, allowed_scopes=scopes)
        t1 = time.perf_counter()
        stages = [*state.get("stages", []), _stage_dict("triage", t0, t1, tokens_in=tok_in, tokens_out=tok_out)]
        versions = state.get("affected_versions") or result.affected_versions
        return Command(
            goto="supervisor",
            update={
                "ticket": ticket,
                "repo_path": repo_path,
                "triage": result.model_dump(mode="json"),
                "affected_versions": versions,
                "stages": stages,
            },
        )

    async def fix(state: SupervisorState) -> Command[str]:
        t0 = time.perf_counter()
        ticket = _resolve_ticket(state)
        triage_model = TriageResult.model_validate(state["triage"])
        reg_path = state.get("regression_path") or "tests/test_acme123_regression.py"
        reg_source = state.get("regression_source") or (
            "from acme_engine.billing import compute_invoice_total\n\n\n"
            "def test_rounds_once_on_total():\n"
            "    assert compute_invoice_total([0.125, 0.125, 0.125], 0.0) == 0.38\n"
        )
        outcome = await asyncio.to_thread(
            fix_agent.run, Path(state["repo_path"]), ticket, triage_model, reg_path, reg_source
        )
        t1 = time.perf_counter()
        stages = [
            *state.get("stages", []),
            _stage_dict(
                "fix",
                t0,
                t1,
                attempt=max(outcome.attempts, 1),
                tokens_in=outcome.tokens_in,
                tokens_out=outcome.tokens_out,
            ),
        ]
        update: dict[str, Any] = {
            "fix_passed": outcome.fixed,
            "fix_attempts": outcome.attempts,
            "fix_diff": outcome.fix_diff,
            "fix_reason": outcome.reason,
            "stages": stages,
        }
        if outcome.fix_sha:
            update["fix_sha"] = outcome.fix_sha
        return Command(goto="supervisor", update=update)

    async def backport(state: SupervisorState) -> Command[str]:
        t0 = time.perf_counter()
        out = await asyncio.to_thread(backport_subgraph.invoke, state)
        t1 = time.perf_counter()
        stages = [*state.get("stages", []), _stage_dict("backport", t0, t1)]
        return Command(
            goto="supervisor",
            update={
                "targets": out.get("targets", []),
                "results": out.get("results", []),
                "stages": stages,
            },
        )

    async def review(state: SupervisorState) -> Command[str]:
        t0 = time.perf_counter()
        records = [
            PRRecord(
                branch=r.branch,
                outcome=r.outcome,
                diff=r.diff,
                tests_passed=r.tests_passed,
            ).model_dump(mode="json")
            for r in (BranchResult.model_validate(d) for d in state.get("results", []))
        ]
        decision = interrupt(
            {
                "kind": "approval",
                "title": f"Approve backport PRs for {state.get('ticket', 'ACME-123')}",
                "ticket": state.get("ticket", "ACME-123"),
                "fix_diff": state.get("fix_diff", ""),
                "pr_records": records,
            }
        )
        t1 = time.perf_counter()
        approved = bool((decision or {}).get("approved", True)) if isinstance(decision, dict) else bool(decision)
        outcome = "approved" if approved else "rejected"
        stages = [*state.get("stages", []), _stage_dict("review", t0, t1)]
        return Command(
            goto="supervisor",
            update={
                "pr_records": records,
                "approval": decision,
                "outcome": outcome,
                "stages": stages,
                "reply": f"{state.get('ticket', 'ACME-123')} {outcome}: {len(records)} backport PR record(s).",
            },
        )

    builder = StateGraph(SupervisorState)
    builder.add_node("supervisor", supervisor)
    builder.add_node("triage", triage)
    builder.add_node("fix", fix)
    builder.add_node("backport", backport)
    builder.add_node("review", review)
    builder.add_edge(START, "supervisor")
    return builder.compile(checkpointer=checkpointer, store=store)
