"""Validator: plain Python checks on the finance findings. No model is called here.
A ticker counts as covered only when a parsed metrics form for it exists. Text that mentions a ticker
(news, or an error message that carries a URL with the ticker) does not count (the AMD trap on the site)."""
from app.fin.models import CompanyMetrics, FinancePlan, TaskStatus, ValidationResult


def _metrics_in(results: dict[int, str]) -> dict[str, CompanyMetrics]:
    found: dict[str, CompanyMetrics] = {}
    for text in results.values():
        try:
            metrics = CompanyMetrics.model_validate_json(text)
        except ValueError:  # news, filings, "ERROR: ..." and thinking-task text are not metrics forms
            continue
        found[metrics.ticker.upper()] = metrics
    return found


def _check_metrics(metrics: CompanyMetrics, errors: list[str], warnings: list[str]) -> None:
    name = metrics.ticker
    if metrics.gross_margin is not None and not -50 <= metrics.gross_margin <= 100:
        errors.append(f"{name}: gross margin {metrics.gross_margin}% is impossible")
    if (
        metrics.gross_margin is not None
        and metrics.operating_margin is not None
        and metrics.operating_margin > metrics.gross_margin
    ):
        errors.append(f"{name}: operating margin is above gross margin")
    if metrics.pe_ratio is not None and not 0 < metrics.pe_ratio <= 150:
        warnings.append(f"{name}: P/E of {metrics.pe_ratio} is extreme - check earnings")
    if metrics.revenue_growth is not None and abs(metrics.revenue_growth) > 300:
        warnings.append(f"{name}: revenue growth {metrics.revenue_growth}% - unit error?")


def validate_research(plan: FinancePlan, results: dict[int, str], required_tickers: list[str]) -> ValidationResult:
    errors: list[str] = []
    warnings: list[str] = []
    gaps: list[str] = []
    for task in plan.sub_tasks:  # every task must be COMPLETED: a failed or stuck task is a gap, not an error
        if task.status != TaskStatus.COMPLETED:
            gaps.append(f"Task {task.id} {task.status.value}: {task.description}")
    metrics = _metrics_in(results)
    for ticker in required_tickers:
        if ticker.upper() not in metrics:
            gaps.append(f"Missing data for {ticker}")
    for found in metrics.values():
        _check_metrics(found, errors, warnings)
    return ValidationResult(
        is_valid=not errors and not gaps,
        errors=errors,
        warnings=warnings,
        gaps=gaps,
    )
