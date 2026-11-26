"""Offline fakes. CountingFakeLLM counts calls so tests can assert how many generations ran."""

import json
import time

from langchain_core.language_models.fake_chat_models import FakeListChatModel


class CountingFakeLLM(FakeListChatModel):
    calls: int = 0
    delay: float = 0.0  # seconds per call; keeps the call in flight so concurrent requests overlap

    def _call(self, messages, stop=None, run_manager=None, **kwargs):  # type: ignore[override]
        self.calls += 1
        if self.delay:
            time.sleep(self.delay)
        return super()._call(messages, stop=stop, run_manager=run_manager, **kwargs)


def lesson_json(body_md: str) -> str:
    return json.dumps({"body_md": body_md})
