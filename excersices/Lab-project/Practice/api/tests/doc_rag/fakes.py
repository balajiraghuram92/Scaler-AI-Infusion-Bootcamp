"""Offline fake embeddings and scripted chat model for doc_rag tests (zero network)."""

import hashlib
import math
from typing import Any

from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field, PrivateAttr


class DeterministicFakeEmbeddings(Embeddings):
    """Hash-projection embeddings with fixed dimensionality (offline, deterministic)."""

    def __init__(self, dim: int = 768) -> None:
        self.dim = dim

    def _vec(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        for word in text.lower().split():
            digest = hashlib.sha256(word.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "big") % self.dim
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(v * v for v in vec))
        return [v / norm for v in vec] if norm else [1.0 / math.sqrt(self.dim)] * self.dim

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vec(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vec(text)


class ScriptedRagLLM(BaseChatModel):
    """Scripted offline chat model returning deterministic AIMessages with usage metadata."""

    rules: list[tuple[str, str]] = Field(default_factory=list)
    default_reply: str = '{"order": ["S1"]}'
    tokens_in: int = 120
    tokens_out: int = 40
    _calls: list[str] = PrivateAttr(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "scripted-rag-fake"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        prompt = "\n".join(str(m.content) for m in messages)
        self._calls.append(prompt)
        reply = self.default_reply
        for marker, response in self.rules:
            if marker in prompt:
                reply = response
                break
        msg = AIMessage(
            content=reply,
            usage_metadata={"input_tokens": self.tokens_in, "output_tokens": self.tokens_out, "total_tokens": self.tokens_in + self.tokens_out},
        )
        return ChatResult(generations=[ChatGeneration(message=msg)])
