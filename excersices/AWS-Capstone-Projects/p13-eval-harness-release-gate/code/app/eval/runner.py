"""One loop for offline and live runs. Retries transient errors, enforces the cost cap, and traces each case with masked refs only."""
import logging
import time
from collections.abc import Callable
from typing import Any

from app.eval.cost import CostMeter
from app.eval.models import CaseResult, KycCase
from app.eval.resilience import RetryPolicy, call_with_retries, is_transient
from app.observability.masking import mask_applicant_id
from app.observability.tracer import NoOpTracer, Tracer

logger = logging.getLogger("kyc.eval")


def run_cases(
    cases: list[KycCase],
    graph: Any,
    *,
    meter: CostMeter,
    retry: RetryPolicy,
    tracer: Tracer | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> list[CaseResult]:
    tracer = tracer or NoOpTracer()
    results: list[CaseResult] = []
    for case in cases:
        case_ref = mask_applicant_id(case.applicant.applicant_id)
        payload = {"applicant": case.applicant.model_dump(mode="json")}
        config = {"configurable": {"thread_id": f"eval-{case.case_id}"}}
        tags = {"segment": case.segment, "group": case.group, "sanctions_match": case.sanctions_match}
        with tracer.start_span("kyc.case", {"case_id": case.case_id, "case_ref": case_ref, **tags}):
            started = time.perf_counter()
            try:
                state = call_with_retries(lambda: graph.invoke(payload, config), retry, sleep)
            except Exception as exc:
                if not is_transient(exc, retry):
                    raise  # bad input or a bug: stop the run, do not record it as a retried error row
                logger.warning("case %s failed after retries: %s", case.case_id, type(exc).__name__)
                results.append(CaseResult(
                    case_id=case.case_id, case_ref=case_ref, expected=case.expected_decision,
                    error=type(exc).__name__, **tags,
                ))
                continue
            elapsed = round(time.perf_counter() - started, 4)
            usage = state.get("llm_usage") or {}
            meter.record(usage.get("input_tokens", 0), usage.get("output_tokens", 0))
            decision = state.get("decision") or {}
            results.append(CaseResult(
                case_id=case.case_id, case_ref=case_ref, expected=case.expected_decision,
                predicted=decision.get("decision"), rationale_valid=bool(state.get("rationale_valid")),
                latency_s=elapsed, **tags,
            ))
        logger.info("case %s expected=%s predicted=%s", case.case_id, case.expected_decision, results[-1].predicted)
    return results
