"""Offline fakes for the tool loop and the transcript reader. No network, no real model.

ScriptedToolModel returns its scripted AIMessages in order; a message may carry tool_calls. bind_tools returns the
same object, because the script already says which tool to call. An empty script raises, so an extra call fails
the test instead of returning a made-up answer.
"""

from __future__ import annotations

from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field


class ScriptedToolModel(BaseChatModel):
    script: list[AIMessage] = Field(default_factory=list)
    seen: list[list[BaseMessage]] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "scripted-tool-model"

    def bind_tools(self, tools: Any, *, tool_choice: str | None = None, **kwargs: Any) -> "ScriptedToolModel":
        return self

    def _generate(self, messages: list[BaseMessage], stop: list[str] | None = None,
                  run_manager: Any = None, **kwargs: Any) -> ChatResult:
        self.seen.append(list(messages))
        if not self.script:
            raise AssertionError("ScriptedToolModel: no scripted reply left")
        return ChatResult(generations=[ChatGeneration(message=self.script.pop(0))])


def call(name: str, args: dict[str, Any], call_id: str) -> AIMessage:
    """An AIMessage that asks for one tool call."""
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id}])


class FakeTranscriptClient:
    """Returns fixed caption segments for known video ids. Unknown ids get an empty list, as a real service might."""

    def __init__(self, segments: dict[str, list[dict[str, str]]]) -> None:
        self._segments = segments
        self.requested: list[str] = []

    async def fetch(self, video_id: str) -> list[dict[str, str]]:
        self.requested.append(video_id)
        return list(self._segments.get(video_id, []))
