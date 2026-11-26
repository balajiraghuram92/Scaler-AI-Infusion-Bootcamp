"""Offline test doubles. The production code path runs unchanged; only the chat model and the
embeddings are fakes. No network, no database.
"""

from collections.abc import Callable
from decimal import Decimal
from typing import Any

from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field

from app.answer.service import RagService
from app.cost import Pricing
from app.retrieval.reranker import LLMReranker
from app.retrieval.store import ChunkStore

PRICING = Pricing(input_per_mtok=Decimal("3.00"), output_per_mtok=Decimal("15.00"))
RERANK_KEEP_ORDER = '{"order": ["S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "S9", "S10"]}'

Responder = Callable[[str], str]


class ScriptedChatModel(BaseChatModel):
    """Returns responder(prompt) and records every prompt it was sent.

    The reply has no usage_metadata, so the code under test takes the estimate path.
    """

    responder: Callable[[str], str]
    seen: list[str] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "scripted-test"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        prompt = "\n".join(str(message.content) for message in messages)
        self.seen.append(prompt)
        reply = self.responder(prompt)
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=reply))])


def make_service(
    store: ChunkStore,
    embeddings: Embeddings,
    answer: Responder,
    rerank: Responder | None = None,
) -> tuple[RagService, ScriptedChatModel, ScriptedChatModel]:
    """Return (service, answer_llm, rerank_llm). The LLM reranker is a real LLMReranker."""
    rerank_llm = ScriptedChatModel(responder=rerank or (lambda _prompt: RERANK_KEEP_ORDER))
    answer_llm = ScriptedChatModel(responder=answer)
    service = RagService(
        store=store,
        embeddings=embeddings,
        reranker=LLMReranker(rerank_llm),
        llm=answer_llm,
        pricing=PRICING,
    )
    return service, answer_llm, rerank_llm
