"""CLI evaluation runner for issue-intel (CA5): prints scorecard table and exits 0 / 1 / 2 / 3."""

from __future__ import annotations

import sys
from collections.abc import Callable

from pydantic import BaseModel

from bots.issue_intel.eval.retrieval_eval import RetrievalEvalReport, run_retrieval_eval
from bots.issue_intel.eval.seeded_bugs import SeededBugReport, run_seeded_bugs

# PATCH-POINT CA5-b: release thresholds (exit 1 if below, exit 2 if leakage > 0).
MIN_FIX_RATE = 0.80
MIN_RECALL_AT_5 = 0.65
MIN_MRR = 0.60
MIN_CITATION_VALIDITY = 1.0


class EvalScorecard(BaseModel):
    seeded_bugs: SeededBugReport
    retrieval: RetrievalEvalReport
    exit_code: int
    status: str


def evaluate_all(
    *,
    bug_runner: Callable[[], SeededBugReport] = run_seeded_bugs,
    retrieval_runner: Callable[[], RetrievalEvalReport] = run_retrieval_eval,
) -> EvalScorecard:
    """Evaluate seeded bugs + retrieval golden set and return scorecard + release exit code (0/1/2/3)."""
    try:
        bugs = bug_runner()
        ret = retrieval_runner()
    except Exception as exc:
        empty_bugs = SeededBugReport(
            cases=0,
            expected_counts={},
            actual_counts={},
            fix_rate=0.0,
            wrong_outcomes=[f"harness_error: {exc}"],
            cost_per_run_usd=0.0,
            p50_latency_ms=0.0,
            p95_latency_ms=0.0,
        )
        empty_ret = RetrievalEvalReport(questions=0, recall_at_5=0.0, mrr=0.0, citation_validity=0.0, leakage_count=0)
        return EvalScorecard(seeded_bugs=empty_bugs, retrieval=empty_ret, exit_code=3, status=f"ERROR: {exc}")

    if ret.leakage_count > 0:
        return EvalScorecard(seeded_bugs=bugs, retrieval=ret, exit_code=2, status="BLOCKED: scope leakage > 0")

    below = (
        bool(bugs.wrong_outcomes)
        or bugs.fix_rate < MIN_FIX_RATE
        or ret.recall_at_5 < MIN_RECALL_AT_5
        or ret.mrr < MIN_MRR
        or ret.citation_validity < MIN_CITATION_VALIDITY
    )
    if below:
        return EvalScorecard(seeded_bugs=bugs, retrieval=ret, exit_code=1, status="FAIL: quality below threshold")
    return EvalScorecard(seeded_bugs=bugs, retrieval=ret, exit_code=0, status="PASS")


def format_scorecard(card: EvalScorecard) -> str:
    b = card.seeded_bugs
    r = card.retrieval
    lines = [
        "=== issue-intel Evaluation Scorecard ===",
        f"Status         : {card.status} (exit {card.exit_code})",
        f"Seeded bugs    : {b.cases} cases | wrong={len(b.wrong_outcomes)} | fix_rate={b.fix_rate:.2%}",
        f"Outcomes       : actual={b.actual_counts} expected={b.expected_counts}",
        f"Latency / Cost : p50={b.p50_latency_ms:.1f}ms p95={b.p95_latency_ms:.1f}ms | avg_cost=${b.cost_per_run_usd:.6f}",
        f"Retrieval (10Q): Recall@5={r.recall_at_5:.4f} | MRR={r.mrr:.4f} | Citations={r.citation_validity:.4f} | Leakage={r.leakage_count}",
    ]
    return "\n".join(lines)


def main() -> int:
    card = evaluate_all()
    print(format_scorecard(card))
    return card.exit_code


if __name__ == "__main__":
    sys.exit(main())
