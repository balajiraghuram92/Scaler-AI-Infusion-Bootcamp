"""LangChain callback that sends one trace event per LLM call. Records counts only, never the reply text."""

from __future__ import annotations

from typing import Any

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult

from app.core.tracing import Tracer


class TraceCallback(BaseCallbackHandler):
    def __init__(self, tracer: Tracer) -> None:
        self._tracer = tracer

    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> None:
        first = response.generations[0] if response.generations else []
        text = first[0].text if first else ""
        self._tracer.event("llm.call", {"chars": len(text)})
