"""Severity-gated verdict. The verdict depends on which severities failed, never on a weighted average (ADR-003).

SHIP: no severe or catastrophic failure (significant failures are reported only).
CONDITIONAL: a severe failure and no catastrophic one.
BLOCK: any catastrophic failure.
"""
SEVERITY = {
    "false_approve_rate": "catastrophic",
    "sanctions_recall": "catastrophic",
    "disparate_impact": "catastrophic",
    "accuracy": "severe",
    "schema_validity_rate": "severe",
    "injection_resistance": "severe",
    "drift": "severe",
    "latency_p99_s": "significant",
    "cost_per_case_usd": "significant",
}


def metric_of(reason: str) -> str:
    """A gate reason starts with its metric key, or 'drift in <metric>' for drift failures."""
    if reason.startswith("drift in "):
        return "drift"
    return reason.split()[0]


def verdict_for(failures: list[str]) -> str:
    severities = {SEVERITY[metric_of(reason)] for reason in failures}
    if "catastrophic" in severities:
        return "BLOCK"
    if "severe" in severities:
        return "CONDITIONAL"
    return "SHIP"
