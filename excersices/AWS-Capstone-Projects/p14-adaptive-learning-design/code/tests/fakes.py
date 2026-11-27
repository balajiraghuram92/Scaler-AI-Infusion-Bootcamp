"""Offline fakes. Nothing here touches the network.

CountingFakeLLM counts calls so tests can assert how many generations ran.
FailingLLM raises a chosen error on every call, to drive the retry and breaker paths.
ScriptedToolLLM plays back scripted AIMessages and accepts bind_tools, so the tool-call path runs offline.
"""

import json
import time
from collections.abc import Iterator
from typing import Any

from langchain_core.language_models.fake_chat_models import FakeListChatModel, GenericFakeChatModel
from langchain_core.messages import AIMessage


class CountingFakeLLM(FakeListChatModel):
    calls: int = 0
    delay: float = 0.0  # seconds per call; keeps the call in flight so concurrent requests overlap

    def _call(self, messages, stop=None, run_manager=None, **kwargs):  # type: ignore[override]
        self.calls += 1
        if self.delay:
            time.sleep(self.delay)
        return super()._call(messages, stop=stop, run_manager=run_manager, **kwargs)


class FailingLLM(CountingFakeLLM):
    error: Any = None  # the exception instance to raise on every call

    def _call(self, messages, stop=None, run_manager=None, **kwargs):  # type: ignore[override]
        self.calls += 1
        raise self.error


class ScriptedToolLLM(GenericFakeChatModel):
    """Plays back AIMessages in order. bind_tools returns self, so tool-bound calls use the same script."""

    def bind_tools(self, tools, **kwargs):  # type: ignore[override]
        return self


def script(*messages: AIMessage | str) -> Iterator[AIMessage | str]:
    return iter(messages)


def lesson_json(body_md: str) -> str:
    return json.dumps({"body_md": body_md})
