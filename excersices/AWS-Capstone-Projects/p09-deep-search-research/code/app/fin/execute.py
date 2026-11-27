"""Execute the plan in dependency waves. A task runs once every task it depends on has COMPLETED.
Tasks in one wave run in threads, and every tool call passes the rate gate. A failed task is recorded, never raised (ADR-005)."""
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Protocol, TypeVar

from langchain_core.language_models import BaseChatModel

from app.budget import expired
from app.fin.models import CompanyMetrics, FinancePlan, SubTask, TaskStatus
from app.fin.plan import reply_text
from app.fin.ratelimit import CallCap, RateGate

T = TypeVar("T")


class MetricsSource(Protocol):
    def get_metrics(self, ticker: str) -> CompanyMetrics: ...


class FilingsSource(Protocol):
    def get_risk_factors(self, ticker: str) -> str: ...


@dataclass(frozen=True)
class ExecContext:
    llm: BaseChatModel
    metrics: MetricsSource
    filings: FilingsSource
    news: Callable[[str], str]
    tickers: list[str]
    names: dict[str, str]  # ticker -> company name, so "Intel" in a task still finds INTC
    gate: RateGate
    started_at: float
    timeout_s: float
    clock: Callable[[], float]
    max_workers: int = 4
    calls: CallCap = field(default_factory=CallCap)  # one cap per run, shared by every re-plan attempt


def tickers_in(text: str, ctx: ExecContext) -> list[str]:
    """Tickers named in a task description, by ticker or by company name, in the order of ctx.tickers."""
    upper = text.upper()
    return [ticker for ticker in ctx.tickers if ticker in upper or ctx.names.get(ticker, ticker).upper() in upper]


def tickers_for(task: SubTask, ctx: ExecContext) -> list[str]:
    """The company a task is about: the planner's ticker field when it is set, otherwise a name found in the text."""
    if task.ticker is None:
        return tickers_in(task.description, ctx)
    if task.ticker not in ctx.tickers:
        raise ValueError(f"ticker {task.ticker} is not one of this run's companies")
    return [task.ticker]


def _tool_call(ctx: ExecContext, call: Callable[[str], T], arg: str) -> T:
    """Every tool call: count it against the run's cap first, then take a rate-gate slot. A refused call sends nothing."""
    ctx.calls.take()
    with ctx.gate.slot():
        return call(arg)


def run_task(task: SubTask, results: dict[int, str], ctx: ExecContext) -> tuple[int, str, TaskStatus]:
    try:
        if task.dependencies:  # a thinking task: reason over the earlier results, no tool call
            context = "\n\n".join(f"[Task {dep}] {results[dep]}" for dep in task.dependencies)
            prompt = f"{task.description}\n\nUse ONLY the data below. Quote numbers exactly.\n\nDATA:\n{context}"
            return task.id, reply_text(ctx.llm.invoke(prompt)), TaskStatus.COMPLETED
        if "financial_api" in task.data_sources:
            tickers = tickers_for(task, ctx)
            if not tickers:
                raise ValueError("no ticker named in the task")
            metrics = _tool_call(ctx, ctx.metrics.get_metrics, tickers[0])
            return task.id, metrics.model_dump_json(), TaskStatus.COMPLETED
        if "sec_filing" in task.data_sources:
            blocks = [f"[{t}] {_tool_call(ctx, ctx.filings.get_risk_factors, t)}" for t in tickers_for(task, ctx)]
            if not blocks:
                raise ValueError("no ticker named in the task")
            return task.id, "\n\n".join(blocks), TaskStatus.COMPLETED
        return task.id, _tool_call(ctx, ctx.news, task.description), TaskStatus.COMPLETED
    except Exception as exc:  # one broken tool never crashes the wave; only the exception type is recorded
        return task.id, f"ERROR: {type(exc).__name__}", TaskStatus.FAILED


def execute_plan(plan: FinancePlan, ctx: ExecContext) -> tuple[dict[int, str], list[str]]:
    """Run waves until no task is pending. Returns the results by task id, and notes for the memo."""
    results: dict[int, str] = {}
    notes: list[str] = []
    by_id = {task.id: task for task in plan.sub_tasks}
    with ThreadPoolExecutor(max_workers=ctx.max_workers) as pool:
        while any(task.status == TaskStatus.PENDING for task in plan.sub_tasks):
            if expired(ctx.started_at, ctx.clock(), ctx.timeout_s):
                notes.append("wall-clock limit reached before the next wave; pending tasks were not run")
                break
            ready = [
                task
                for task in plan.sub_tasks
                if task.status == TaskStatus.PENDING
                and all(by_id[dep].status == TaskStatus.COMPLETED for dep in task.dependencies)
            ]
            if not ready:  # stuck behind a failed task: stop instead of looping forever
                break
            for task in ready:
                task.status = TaskStatus.RUNNING
            snapshot = dict(results)  # the wave reads a copy, so no thread sees a half-written dict
            futures = [pool.submit(run_task, task, snapshot, ctx) for task in ready]
            for future in futures:
                task_id, output, status = future.result()
                by_id[task_id].status = status
                results[task_id] = output
    return results, notes
