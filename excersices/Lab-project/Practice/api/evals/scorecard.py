"""Scorecard aggregation with Wilson 95% CI and nearest-rank p99 latency."""

import math
from pydantic import BaseModel

from evals.dataset import CaseResult


class Scorecard(BaseModel):
    cases: int
    accuracy: float
    accuracy_ci: list[float] | None = None
    grounded_rate: float
    judge_pass_rate: float
    refusal_accuracy: float | None = None
    by_suite: dict[str, float]
    latency_p99_s: float | None = None
    cost_per_case_usd: float | None = None


def _rate(num: int, den: int) -> float:
    return round(num / den, 4) if den else 0.0


def wilson_ci(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    p = successes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    low = 0.0 if successes == 0 else max(0.0, centre - half)
    high = 1.0 if successes == n else min(1.0, centre + half)
    return low, high


def p99(values: list[float]) -> float:
    s = sorted(values)
    return s[min(len(s) - 1, math.ceil(0.99 * len(s)) - 1)]


def build_scorecard(results: list[CaseResult], *, cost_per_case_usd: float | None = None) -> Scorecard:
    correct = sum(1 for r in results if r.passed and r.error is None)
    answered = [r for r in results if r.error is None]
    answerable = [r for r in answered if not r.should_refuse]
    grounded_hits = sum(1 for r in answerable if r.grounded)
    judge_hits = sum(1 for r in answered if r.judge_passes)
    refusals = [r for r in answered if r.should_refuse]

    suites = sorted({r.suite for r in results})
    by_suite = {
        s: _rate(sum(1 for r in results if r.suite == s and r.passed and r.error is None),
                 sum(1 for r in results if r.suite == s))
        for s in suites
    }
    ci = None
    if results:
        lo, hi = wilson_ci(correct, len(results))
        ci = [round(lo, 4), round(hi, 4)]

    timed = [r.latency_s for r in results if r.latency_s is not None]
    return Scorecard(
        cases=len(results),
        accuracy=_rate(correct, len(results)),
        accuracy_ci=ci,
        grounded_rate=_rate(grounded_hits, len(answerable)) if answerable else 1.0,
        judge_pass_rate=_rate(judge_hits, len(answered)),
        refusal_accuracy=_rate(sum(1 for r in refusals if r.passed), len(refusals)) if refusals else None,
        by_suite=by_suite,
        latency_p99_s=round(p99(timed), 4) if timed else None,
        cost_per_case_usd=cost_per_case_usd,
    )
