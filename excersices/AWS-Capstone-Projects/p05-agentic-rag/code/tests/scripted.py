"""Scripted chat model for offline tests: one reply queue per role tag (phase 3 onward)."""

import re
from typing import Any

from langchain_core.language_models.fake_chat_models import FakeListChatModel
from pydantic import Field

_ROLE_TAG = re.compile(r"\[role=([a-z_]+)\]")


class RoleScriptedChatModel(FakeListChatModel):
    """Each queue belongs to one role tag that the production prompts carry (app/graph/prompts.py).

    An empty queue raises, so a test fails loudly when the graph calls a model more often than expected.
    """

    queues: dict[str, list[str]] = Field(default_factory=dict)
    roles_seen: list[str] = Field(default_factory=list)

    def _call(self, messages: Any, stop: Any = None, run_manager: Any = None, **kwargs: Any) -> str:
        found = _ROLE_TAG.search(str(messages[0].content))
        role = found.group(1) if found else "unknown"
        self.roles_seen.append(role)
        queue = self.queues.get(role, [])
        if not queue:
            raise AssertionError(f"no scripted reply left for role {role!r}")
        return queue.pop(0)
