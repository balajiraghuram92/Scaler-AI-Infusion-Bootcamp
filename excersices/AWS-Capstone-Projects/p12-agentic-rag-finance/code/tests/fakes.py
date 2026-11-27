"""Offline test doubles. No network and no keys. The prompts and parsers are the same ones the live path uses."""

import json
import re
import zlib
from typing import Any

from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field

from app.config import WEB_K
from app.llm.prompts import TASK_PATTERN
from app.schemas import Chunk

UNSUPPORTED = '{"sufficient": false, "reason": "no deadline in the context"}'


class ScriptedChatModel(BaseChatModel):
    """Answers by the [[TASK: name]] tag in the prompt. A value can be a string, a list (served in call order, last item
    repeats), or a function of the prompt text. An unknown task raises, so a missing script fails loudly."""

    responses: dict[str, Any]
    calls: list[str] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "scripted-test-model"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        text = str(messages[-1].content)
        match = TASK_PATTERN.search(text)
        if match is None:
            raise AssertionError("prompt has no [[TASK: name]] tag")
        name = match.group(1)
        if name not in self.responses:
            raise AssertionError(f"no scripted response for task '{name}'")
        self.calls.append(name)
        scripted = self.responses[name]
        if callable(scripted):
            reply = scripted(text)
        elif isinstance(scripted, str):
            reply = scripted
        else:
            reply = scripted[min(self.calls.count(name) - 1, len(scripted) - 1)]
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=reply))])


def rerank_reply(prompt: str) -> str:
    """Scores the candidates in the order they were listed: the first gets 10, the next 9, and so on."""
    ids = re.findall(r"^\[([^\]]+)\] \(", prompt, flags=re.MULTILINE)
    return json.dumps({"scores": [{"chunk_id": cid, "relevance": max(1, 10 - i)} for i, cid in enumerate(ids)]})


class HashingEmbeddings(Embeddings):
    """Bag-of-words hashing, so shared words move the vector. crc32 (not hash()) keeps it stable across runs."""

    def __init__(self, dim: int = 256) -> None:
        self.dim = dim

    def _embed(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        for token in re.findall(r"[a-z0-9]+", text.lower()):
            vec[zlib.crc32(token.encode()) % self.dim] += 1.0
        return vec

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


class FakeWebSearch:
    """Records every call and returns one fictional result, so tests can see it in the context."""

    def __init__(self) -> None:
        self.queries: list[str] = []

    @property
    def calls(self) -> int:
        return len(self.queries)

    def search(self, query: str, k: int = WEB_K) -> list[Chunk]:
        self.queries.append(query)
        return [
            Chunk(
                chunk_id="web:1",
                doc_id="web-1",
                url="https://example.com/fictional-news",
                title="Fictional web result",
                domain="web",
                text="A fictional web note about surveillance deadlines.",
            )
        ]


DEFAULT_RESPONSES: dict[str, Any] = {
    "route": '{"domains": ["surveillance", "escalation", "records"], "reason": "alerts, escalation and retention"}',
    "rewrite": '{"queries": ["wash trade alert triage deadline", "confirmed market abuse escalation officer", "alert record retention years"]}',
    "decompose": '{"queries": ["How quickly must a wash trade alert be closed?", "Who receives a confirmed case?", "How long is the alert record kept?"]}',
    "plan": '{"queries": ["alert closure deadline", "confirmed case escalation", "alert record retention"]}',
    "hyde": "Alerts flagged as possible wash trades are triaged within two business days, and confirmed cases go to the Chief Compliance Officer.",
    "answer": (
        "Close the alert within 2 business days [trade-surveillance-policy#1], escalate a confirmed case "
        "to the Chief Compliance Officer within 1 business day [escalation-reporting-policy#1], and keep "
        "the alert record for 7 years [record-retention-policy#1]."
    ),
    "revise": "Close the alert within 2 business days [trade-surveillance-policy#1] and keep the record for 7 years [record-retention-policy#1].",
    "grade_chunk": '{"relevant": true}',
    "grade_evidence": '{"sufficient": true, "reason": "all three facts are present"}',
    "retry_query": "wash trade alert closure deadline business days",
    "check": '{"approved": true, "issues": ""}',
    "rerank": rerank_reply,
    "agent_step": [
        '{"action": "search", "domain": "surveillance", "query": "wash trade alert closure deadline"}',
        '{"action": "answer"}',
    ],
    "claims": '{"claims": [{"text": "Close the alert within 2 business days.", "supported": true}]}',
    "judge_context_relevance": '{"score": 0.9, "reason": "context covers the question"}',
    "judge_groundedness": '{"score": 0.9, "reason": "claims match the context"}',
    "judge_answer_relevance": '{"score": 0.9, "reason": "answers the question"}',
}
