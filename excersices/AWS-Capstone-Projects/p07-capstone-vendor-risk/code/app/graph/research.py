"""Vendor research: Agent C's run_checks, with two local rules.

run_checks enforces the search count and the clock, and returns stopped_reason. It is the only place that decides
the stop, so the reason reaches RiskReview.stopped_reason. A failed search does not fail the run: the exception type
name is recorded and that check comes out unknown. A 'verified' check must then pass the check grader.
"""

import time
from collections.abc import Callable
from datetime import date
from typing import Any

from langchain_core.language_models import BaseChatModel

from app.core.retry import DEFAULT_ATTEMPTS, RetryExhausted, call_with_retry
from app.graph.router import grade_check
from app.graph.state import ReviewState
from app.research.check import run_checks
from app.research.search import SEARCH_TRANSIENT, SearchClient
from app.schemas import Budget, SearchHit, Vendor


class _SafeSearch:
    """Wraps a search client (S15). Transient failures are retried a bounded number of times, with backoff.
    When the retries run out, or the error is not transient, one failed call gives no hits and records the
    exception type name (with the attempt count when it was retried). The check then comes out unknown."""

    def __init__(
        self,
        inner: SearchClient,
        *,
        attempts: int = DEFAULT_ATTEMPTS,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._inner = inner
        self._attempts = attempts
        self._sleep = sleep
        self.errors: list[str] = []

    def search(self, query: str, max_results: int) -> list[SearchHit]:
        try:
            return call_with_retry(
                lambda: self._inner.search(query, max_results),
                attempts=self._attempts,
                transient=SEARCH_TRANSIENT,
                sleep=self._sleep,
            )
        except RetryExhausted as exc:
            self.errors.append(str(exc))  # for example "TimeoutError after 3 attempts"
            return []
        except Exception as exc:
            self.errors.append(type(exc).__name__)
            return []


def make_research_node(model: BaseChatModel, search_client: Any, *, budget: Budget, as_of: date):
    def vendor_checks(state: ReviewState) -> dict:
        if not state.get("route_research"):
            return {"checks": []}
        vendor = Vendor.model_validate(state["vendor"])
        safe = _SafeSearch(search_client)
        run = run_checks(vendor, safe, as_of=as_of, budget=budget)
        graded = [grade_check(model, check) for check in run.checks]
        return {
            "checks": [check.model_dump(mode="json") for check in graded],
            "stopped_reason": run.stopped_reason,
            "research_errors": safe.errors,
        }

    return vendor_checks
