"""Offline test helpers. Only library imports sit at the top. Every app module from a later phase is imported
inside the function that needs it, so a Phase 1 test file collects with only the Phase 0 and 1 files present."""
import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.messages import AIMessage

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


class RecordingLLM:
    """Records every prompt it receives, then answers with a fixed reply. Used to prove what the model never sees."""

    def __init__(self, reply: str = CLEAN_RATIONALE):
        self.reply = reply
        self.prompts: list[str] = []

    def invoke(self, messages: Any) -> AIMessage:
        self.prompts.append("\n".join(str(message.content) for message in messages))
        return AIMessage(content=self.reply)


def load_fixture_sanctions() -> list[dict[str, Any]]:
    """Plain JSON read, so Phase 1 tests need no app module. Phase 3 switches to app.eval.dataset.load_sanctions."""
    return json.loads((FIXTURES / "sanctions_fictional.json").read_text(encoding="utf-8"))


def make_meter(cap: str = "1.00"):
    from app.eval.cost import CostMeter  # Phase 4 module, imported here on purpose

    return CostMeter(
        cap_usd=Decimal(cap),
        input_usd_per_mtok=Decimal("1.00"),
        output_usd_per_mtok=Decimal("5.00"),
    )


def load_fixture_cases() -> list:
    """All 49 fixture cases from the three dataset files (Phase 3 module, imported here on purpose)."""
    from app.eval.dataset import load_all_cases  # Phase 3 module

    return load_all_cases([FIXTURES / "kyc_cases.json", FIXTURES / "kyc_extra_cases.json", FIXTURES / "kyc_twins.json"])


def build_test_graph(llm: Any, checkpointer: Any = None):
    from langgraph.checkpoint.memory import MemorySaver  # library, imported here to keep Phase 1 imports minimal

    from app.kyc.graph import build_kyc_graph  # Phase 2 module

    return build_kyc_graph(
        llm=llm,
        sanctions=load_fixture_sanctions(),
        as_of=AS_OF,
        checkpointer=checkpointer or MemorySaver(),
    )


def case_by_id(case_id: str):
    return next(case for case in load_fixture_cases() if case.case_id == case_id)


def payload_for(case) -> dict[str, Any]:
    return {"applicant": case.applicant.model_dump(mode="json")}


def config_for(thread_id: str) -> dict[str, Any]:
    return {"configurable": {"thread_id": thread_id}}
