"""Offline test helpers. Fakes come from langchain_core; WrappedFake adds scripted timeouts and token usage."""
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import MemorySaver

from app.eval.cost import CostMeter
from app.eval.dataset import load_cases, load_sanctions
from app.eval.models import KycCase
from app.kyc.graph import build_kyc_graph

FIXTURES = Path(__file__).parent / "fixtures"
AS_OF = date(2026, 11, 26)
CLEAN_RATIONALE = (
    '{"rationale": "Rule checks passed; no sanctions or age issues recorded.", "suggested_decision": "approve"}'
)


def fake_llm(*responses: str) -> FakeListChatModel:
    """Scripted text replies, returned in order and cycled. Same invoke() path the graph uses live."""
    return FakeListChatModel(responses=list(responses))


class WrappedFake:
    """Adds scripted timeouts and provider-style usage to a FakeListChatModel."""

    def __init__(self, inner: FakeListChatModel, *, fail_first: int = 0, usage: dict[str, int] | None = None):
        self.inner = inner
        self.fail_first = fail_first
        self.usage = usage
        self.calls = 0

    def invoke(self, messages: Any) -> AIMessage:
        self.calls += 1
        if self.calls <= self.fail_first:
            raise TimeoutError("scripted timeout")
        reply = self.inner.invoke(messages)
        return AIMessage(content=reply.content, usage_metadata=self.usage)


def make_meter(cap: str = "1.00") -> CostMeter:
    return CostMeter(
        cap_usd=Decimal(cap),
        input_usd_per_mtok=Decimal("1.00"),
        output_usd_per_mtok=Decimal("5.00"),
    )


def load_fixture_cases() -> list[KycCase]:
    return load_cases(FIXTURES / "kyc_cases.json")


def load_fixture_sanctions() -> list[dict[str, Any]]:
    return load_sanctions(FIXTURES / "sanctions_fictional.json")


def build_test_graph(llm: Any):
    return build_kyc_graph(
        llm=llm,
        sanctions=load_fixture_sanctions(),
        as_of=AS_OF,
        checkpointer=MemorySaver(),
    )


def case_by_id(case_id: str) -> KycCase:
    return next(case for case in load_fixture_cases() if case.case_id == case_id)


def payload_for(case: KycCase) -> dict[str, Any]:
    return {"applicant": case.applicant.model_dump(mode="json")}


def config_for(thread_id: str) -> dict[str, Any]:
    return {"configurable": {"thread_id": thread_id}}
