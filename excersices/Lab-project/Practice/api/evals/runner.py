"""Shared eval runner with Decimal CostMeter, retry policy, and adapter protocol."""

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Protocol

from langchain_core.language_models import BaseChatModel

from evals.dataset import CaseResult, EvalCase
from evals.judge import judge_response

TOKENS_PER_MILLION = Decimal(1_000_000)


class CostCapExceeded(RuntimeError):
    pass


@dataclass
class CostMeter:
    cap_usd: Decimal = Decimal("1.00")
    input_usd_per_mtok: Decimal = Decimal("1.00")
    output_usd_per_mtok: Decimal = Decimal("5.00")
    spent_usd: Decimal = field(default=Decimal("0"))

    def record(self, input_tokens: int, output_tokens: int) -> Decimal:
        if input_tokens < 0 or output_tokens < 0:
            raise ValueError("token counts cannot be negative")
        billed = (
            Decimal(input_tokens) * self.input_usd_per_mtok
            + Decimal(output_tokens) * self.output_usd_per_mtok
        ) / TOKENS_PER_MILLION
        self.spent_usd += billed
        if self.spent_usd > self.cap_usd:
            raise CostCapExceeded(f"spent {self.spent_usd} USD > cap {self.cap_usd} USD")
        return self.spent_usd


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 2
    base_delay_s: float = 0.0


class EvalAdapter(Protocol):
    suite: str

    def run_case(self, case: EvalCase) -> tuple[str, bool, bool, str, int, int]:
        """Return (predicted, passed, grounded, context_text, tokens_in, tokens_out)."""
        ...


def call_with_retries(fn: Callable[[], object], policy: RetryPolicy, sleep: Callable[[float], None] = time.sleep) -> object:
    last_exc: Exception | None = None
    for attempt in range(1, policy.max_attempts + 1):
        try:
            return fn()
        except TimeoutError as exc:
            last_exc = exc
            if attempt < policy.max_attempts and policy.base_delay_s > 0:
                sleep(policy.base_delay_s * attempt)
    assert last_exc is not None
    raise last_exc


def run_eval_suite(
    cases: list[EvalCase],
    adapters: dict[str, EvalAdapter],
    judge_llm: BaseChatModel,
    *,
    meter: CostMeter | None = None,
    retry: RetryPolicy | None = None,
) -> list[CaseResult]:
    meter = meter or CostMeter()
    retry = retry or RetryPolicy()
    results: list[CaseResult] = []
    for case in cases:
        adapter = adapters[case.suite]
        t0 = time.perf_counter()
        try:
            predicted, passed, grounded, context, tok_in, tok_out = call_with_retries(
                lambda c=case, a=adapter: a.run_case(c), retry
            )  # type: ignore[misc]
        except TimeoutError as exc:
            results.append(
                CaseResult(
                    case_id=case.case_id,
                    suite=case.suite,
                    expected=case.expected,
                    should_refuse=case.should_refuse,
                    error=type(exc).__name__,
                )
            )
            continue
        elapsed = round(time.perf_counter() - t0, 4)
        meter.record(tok_in, tok_out)
        verdict = judge_response(
            judge_llm,
            question=case.question,
            predicted=predicted,
            expected=case.expected,
            context=context or case.gold_facts,
        )
        results.append(
            CaseResult(
                case_id=case.case_id,
                suite=case.suite,
                expected=case.expected,
                predicted=predicted,
                passed=passed,
                grounded=grounded,
                should_refuse=case.should_refuse,
                judge_passes=bool(verdict and verdict.passes),
                judge_score=verdict.score if verdict else 0,
                latency_s=elapsed,
                tokens_in=tok_in,
                tokens_out=tok_out,
            )
        )
    return results
