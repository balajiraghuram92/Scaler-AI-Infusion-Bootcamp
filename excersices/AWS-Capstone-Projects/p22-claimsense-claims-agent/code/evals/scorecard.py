"""Scorecard metrics over labelled result rows (site M5). Pure functions: no LLM, no network.

Each row: expected_route, got_route, expected_recommendation, got_recommendation, is_fraud (bool), flagged_siu (bool),
expected_payable and got_payable (Decimal or None for a rejection), cost_inr (Decimal), seconds (float), error (str|None).
The live runner that produces the rows for the 20 labelled claims is not written (code/README.md).
"""

from decimal import Decimal


def _pct(numerator: int, denominator: int) -> float | None:
    return round(100 * numerator / denominator, 1) if denominator else None


def scorecard(rows: list[dict]) -> dict:
    n = len(rows)
    if n == 0:
        raise ValueError("no rows to score")
    payable_rows = [r for r in rows if r["expected_payable"] is not None]
    flagged = sum(r["flagged_siu"] for r in rows)
    actual_fraud = sum(r["is_fraud"] for r in rows)
    true_pos = sum(r["is_fraud"] and r["flagged_siu"] for r in rows)
    total_cost = sum((Decimal(str(r["cost_inr"])) for r in rows), Decimal("0"))
    return {
        "claims": n,
        "route_accuracy": _pct(sum(r["got_route"] == r["expected_route"] for r in rows), n),
        "recommendation_accuracy": _pct(
            sum(r["got_recommendation"] == r["expected_recommendation"] for r in rows), n
        ),
        "fraud_precision": _pct(true_pos, flagged),
        "fraud_recall": _pct(true_pos, actual_fraud),
        "payable_accuracy": _pct(
            sum(r["got_payable"] == r["expected_payable"] for r in payable_rows), len(payable_rows)
        ),
        "straight_through_rate": _pct(sum(r["got_route"] == "AUTO_APPROVE" for r in rows), n),
        "avg_cost_inr": round(total_cost / n, 2),
        "avg_latency_s": round(sum(r["seconds"] for r in rows) / n, 1),
        "failed_claims": sum(bool(r["error"]) for r in rows),
    }


def wrong_answers(rows: list[dict]) -> list[str]:
    """Claim ids whose route or recommendation missed the label, so each one can be explained."""
    return [
        r["claim_id"]
        for r in rows
        if r["got_route"] != r["expected_route"] or r["got_recommendation"] != r["expected_recommendation"]
    ]
