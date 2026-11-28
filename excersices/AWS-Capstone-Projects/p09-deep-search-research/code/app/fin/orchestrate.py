"""The desk manager: plan, execute, validate, and re-plan with the problems, at most twice (site: MAX_REPLAN_ATTEMPTS = 2).
Errors block the memo. Warnings and gaps go into it. Status and confidence lines are written by code."""
from dataclasses import dataclass

from app.fin.execute import ExecContext, execute_plan
from app.fin.models import ValidationResult
from app.fin.plan import PlanError, plan_finance
from app.fin.synth import confidence_score, synthesize
from app.fin.validate import validate_research
from app.schemas import check_question

MAX_REPLAN_ATTEMPTS = 2


@dataclass(frozen=True)
class FinanceResult:
    status: str
    memo: str
    confidence: float
    attempts: int
    validation: ValidationResult | None
    notes: list[str]


def status_for(validation: ValidationResult, attempts: int) -> str:
    if validation.errors:
        return f"blocked: {len(validation.errors)} impossible number(s); no memo was written"
    if validation.gaps:
        return f"partial: {len(validation.gaps)} gap(s) remain after {attempts} attempt(s)"
    return f"complete after {attempts} attempt(s)"


def _render(question: str, status: str, confidence: float, body: str, notes: list[str], validation) -> str:
    checks = [f"- Warning: {w}" for w in (validation.warnings if validation else [])]
    checks += [f"- Gap: {g}" for g in (validation.gaps if validation else [])]
    checks += [f"- Error: {e}" for e in (validation.errors if validation else [])]
    checks += [f"- Note: {n}" for n in notes] or ["- Note: none"]
    lines = [
        "# Investment research memo",
        "",
        f"**Question:** {question}",
        f"**Status:** {status}",
        f"**Confidence:** {confidence:.0%} (code: 100 less 15 per warning, 25 per gap, 50 per error)",
        "",
        "## Memo",
        body,
        "",
        "## Checks (code-written)",
        *checks,
    ]
    return "\n".join(lines) + "\n"


def deep_search(question: str, tickers: list[str], ctx: ExecContext) -> FinanceResult:
    question = check_question(question)
    notes: list[str] = []
    results: dict[int, str] = {}
    problems: list[str] = []
    validation: ValidationResult | None = None
    attempts = 0
    for attempt in range(MAX_REPLAN_ATTEMPTS + 1):
        attempts = attempt + 1
        try:
            plan = plan_finance(ctx.llm, question, problems)
        except PlanError as exc:
            status = f"failed: {exc}; no searches were run"
            body = "No memo: the planner reply was not a valid plan."
            return FinanceResult(status, _render(question, status, 0.0, body, notes, None), 0.0, attempts, None, notes)
        results, exec_notes = execute_plan(plan, ctx)
        notes += exec_notes
        validation = validate_research(plan, results, tickers)
        if validation.is_valid or attempt == MAX_REPLAN_ATTEMPTS:
            break
        problems = validation.gaps + validation.errors  # the next plan is told what is missing
    assert validation is not None  # the loop always runs at least once
    status = status_for(validation, attempts)
    confidence = confidence_score(validation)
    if validation.errors:
        body = "Memo withheld: the validator found impossible numbers. Fix the data before reading any figure."
    else:
        body = synthesize(ctx.llm, question, results, validation)
    memo = _render(question, status, confidence, body, notes, validation)
    return FinanceResult(status, memo, confidence, attempts, validation, notes)
