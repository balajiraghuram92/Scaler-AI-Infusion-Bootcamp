"""Shared fixtures. Every vendor, requirement and person here is fictional."""

from collections.abc import Callable
from typing import Any

import pytest

from app.schemas import Requirement, Vendor

# Phase rule: this file imports only app.schemas at the top. Graph, policy and fake modules come from later phases,
# so each fixture imports them when it runs. A Phase 1 test must collect when only Phase 1 files exist.


@pytest.fixture
def vendor() -> Vendor:
    return Vendor(
        vendor_id="v-cobalt",
        name="Cobalt Pay Ltd (fictional)",
        domain="cobalt-pay.example.test",
        service_description="Fictional card payments for small merchants",
    )


@pytest.fixture
def low_requirements() -> list[Requirement]:
    # Categories the open web does not check, so the router skips research.
    return [
        Requirement(
            requirement_id="L1",
            text="Audit logs are kept for 12 months",
            category="logging",
            must_have=True,
            controls=["retention"],
        ),
        Requirement(
            requirement_id="L2",
            text="Data stays in an approved region",
            category="data_location",
            must_have=True,
            controls=["region"],
        ),
    ]


@pytest.fixture
def high_requirements() -> list[Requirement]:
    # 'licence' is a research category, so the router runs vendor checks for this review.
    return [
        Requirement(
            requirement_id="R1",
            text="Card data is encrypted at rest",
            category="security",
            must_have=True,
            controls=["encryption"],
        ),
        Requirement(
            requirement_id="R2",
            text="No unresolved licence suspension",
            category="licence",
            must_have=True,
            controls=["no_suspension"],
        ),
    ]


@pytest.fixture
def make_graph() -> Callable[..., Any]:
    def _make(*, model: Any = None, store: Any = None, search: Any = None) -> Any:
        from langgraph.checkpoint.memory import MemorySaver

        from app.graph.orchestrate import build_review_graph
        from app.policy.store import InMemoryPolicyStore
        from app.research.search import StubSearchClient
        from app.schemas import Budget
        from tests.fakes import AS_OF, make_model

        return build_review_graph(
            model=make_model() if model is None else model,
            policy_store=InMemoryPolicyStore() if store is None else store,
            search_client=StubSearchClient({}) if search is None else search,
            budget=Budget(max_searches=4, max_pages=8, timeout_s=60.0),
            as_of=AS_OF,
            checkpointer=MemorySaver(),
        )

    return _make
