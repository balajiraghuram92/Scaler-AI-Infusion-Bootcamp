"""Trace lines for the CLI: a CALL line when a model call starts, an OUTPUT line when it returns.

LangGraph places the node name in callback metadata under `langgraph_node`. Chat models fire
`on_llm_end` (not `on_chat_model_end`) when finishing.
"""

from collections.abc import Callable
from typing import Any
from uuid import UUID

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import BaseMessage
from langchain_core.outputs import LLMResult


class TraceHandler(BaseCallbackHandler):
    def __init__(self, sink: Callable[[str], None]) -> None:
        self.sink = sink
        self._nodes: dict[UUID, str] = {}

    @staticmethod
    def _node(metadata: dict[str, Any] | None) -> str:
        return str((metadata or {}).get("langgraph_node", "?"))

    def on_chat_model_start(
        self,
        serialized: dict[str, Any],
        messages: list[list[BaseMessage]],
        *,
        run_id: UUID,
        parent_run_id: UUID | None = None,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> None:
        node = self._node(metadata)
        self._nodes[run_id] = node
        self.sink(f"CALL {node}")

    def on_llm_end(
        self,
        response: LLMResult,
        *,
        run_id: UUID,
        parent_run_id: UUID | None = None,
        **kwargs: Any,
    ) -> None:
        self.sink(f"OUTPUT {self._nodes.pop(run_id, '?')}")
