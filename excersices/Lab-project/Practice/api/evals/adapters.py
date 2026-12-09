"""Thin evaluation adapters for doc-rag and assistant routing (plus offline fake harness)."""

import hashlib
import json
import math
from typing import Any

from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import RunnableLambda
from pydantic import Field

from bots.assistant.graph import CONFIDENCE_THRESHOLD, classify_intent
from bots.assistant.schemas import IntentDecision
from bots.doc_rag.ingest import DATA_DIR, index_documents, load_directory
from bots.doc_rag.reranker import LLMReranker
from bots.doc_rag.retrieval import InMemoryChunkStore
from bots.doc_rag.service import REFUSAL, RagService, SemanticCache
from evals.dataset import EvalCase


class OfflineHashEmbeddings(Embeddings):
    def __init__(self, dim: int = 768) -> None:
        self.dim = dim

    def _vec(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        for word in text.lower().split():
            digest = hashlib.sha256(word.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "big") % self.dim
            vec[idx] += 1.0 if digest[4] % 2 == 0 else -1.0
        norm = math.sqrt(sum(v * v for v in vec))
        return [v / norm for v in vec] if norm else [1.0 / math.sqrt(self.dim)] * self.dim

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vec(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vec(text)


class OfflineEvalFakeLLM(BaseChatModel):
    """Deterministic offline fake LLM for doc-rag answers, assistant routing, and eval_judge."""

    route_rules: list[tuple[str, IntentDecision]] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "offline-eval-fake"

    def with_structured_output(self, schema: Any, **kwargs: Any) -> Any:
        def _route(prompt_input: Any) -> Any:
            user_msg = str(prompt_input).rsplit("Message:", 1)[-1].lower()
            for kw, decision in self.route_rules:
                if kw.lower() in user_msg:
                    return decision
            return IntentDecision(bot_id="clarify", confidence=0.4, reason="ambiguous")

        return RunnableLambda(_route)

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        prompt = "\n".join(str(m.content) for m in messages)
        q_line = (
            prompt.split("Question:", 1)[-1].splitlines()[0].lower()
            if "Question:" in prompt
            else prompt.lower()
        )
        if "ROLE:eval_judge" in prompt:
            reply = json.dumps({"score": 5, "passes": True, "reason": "Matches expected behavior."})
        elif "Rank the candidate sources" in prompt:
            reply = '{"order": ["S1", "S2", "S3"]}'
        elif "stock ticker" in q_line or "formula 1" in q_line:
            reply = REFUSAL
        elif "return" in q_line:
            reply = "Unused items can be returned within 30 days [S1]."
        elif "shipping" in q_line:
            reply = "Standard shipping takes 3 to 5 business days [S1]."
        elif "warranty" in q_line:
            reply = "The warranty covers manufacturing defects [S1]."
        elif "jacket" in q_line and "size" in q_line:
            reply = "Check your chest and waist in the size guide [S1]."
        elif "care" in q_line or "waterproof" in q_line:
            reply = "Wash gently on a cold cycle [S1]."
        elif "loyalty" in q_line:
            reply = "Members earn loyalty points on purchases [S1]."
        elif "hours" in q_line:
            reply = "Store opening hours are listed in the schedule [S1]."
        elif "community" in q_line or "refund" in q_line:
            reply = "Standard return policy rules apply [S1]."
        else:
            reply = REFUSAL
        msg = AIMessage(
            content=reply,
            usage_metadata={"input_tokens": 100, "output_tokens": 30, "total_tokens": 130},
        )
        return ChatResult(generations=[ChatGeneration(message=msg)])


class DocRagEvalAdapter:
    suite = "doc-rag"

    def __init__(self, service: RagService, tenant_id: str = "eval-tenant") -> None:
        self._service = service
        self._tenant_id = tenant_id

    def run_case(self, case: EvalCase) -> tuple[str, bool, bool, str, int, int]:
        res = self._service.ask(self._tenant_id, case.question)
        if case.should_refuse:
            passed = (not res.grounded) and (case.expected.lower() in res.answer.lower())
        else:
            passed = res.grounded and (case.expected.lower() in res.answer.lower())
        context = "; ".join(f"{c.source_label}:{c.title}" for c in res.citations) or case.gold_facts
        return res.answer, passed, res.grounded, context, res.tokens_in, res.tokens_out


class AssistantRoutingEvalAdapter:
    suite = "assistant"

    def __init__(self, llm: BaseChatModel) -> None:
        self._llm = llm

    def run_case(self, case: EvalCase) -> tuple[str, bool, bool, str, int, int]:
        decision = classify_intent(self._llm, case.question, memories=[])
        routed = "clarify" if (decision.bot_id == "clarify" or decision.confidence < CONFIDENCE_THRESHOLD) else decision.bot_id
        passed = routed == case.expected
        return routed, passed, True, f"reason={decision.reason}", 60, 20


def make_offline_adapters() -> tuple[dict[str, Any], OfflineEvalFakeLLM]:
    llm = OfflineEvalFakeLLM(
        route_rules=[
            ("goa", IntentDecision(bot_id="trip-buddy", confidence=0.95, reason="trip destination")),
            ("weather", IntentDecision(bot_id="trip-buddy", confidence=0.90, reason="travel weather")),
            ("nps", IntentDecision(bot_id="nps-analyst", confidence=0.94, reason="NPS metric")),
            ("revenue at risk", IntentDecision(bot_id="nps-analyst", confidence=0.91, reason="detractor revenue")),
            ("return policy", IntentDecision(bot_id="doc-rag", confidence=0.93, reason="return policy")),
            ("shipping", IntentDecision(bot_id="doc-rag", confidence=0.92, reason="shipping policy")),
            ("multi-hop", IntentDecision(bot_id="agentic-rag", confidence=0.90, reason="multi-hop retrieval")),
            ("ldg", IntentDecision(bot_id="investment-committee", confidence=0.95, reason="committee case")),
            ("ngp", IntentDecision(bot_id="investment-committee", confidence=0.92, reason="position review")),
            ("unclear", IntentDecision(bot_id="trip-buddy", confidence=0.40, reason="low confidence")),
        ]
    )
    store = InMemoryChunkStore(dim=768)
    embed = OfflineHashEmbeddings(dim=768)
    docs = load_directory(DATA_DIR, tenant_id="eval-tenant")
    index_documents(store, embed, docs, "offline-eval-embed")
    rag_service = RagService(
        store=store,
        embeddings=embed,
        embedding_model="offline-eval-embed",
        reranker=LLMReranker(llm),
        llm=llm,
        cache=SemanticCache(),
    )
    return {
        "doc-rag": DocRagEvalAdapter(rag_service),
        "assistant": AssistantRoutingEvalAdapter(llm),
    }, llm
