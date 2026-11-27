"""Test helpers: the fixture location, action builders, a recording approver and the scripted fake model. No network.

Imports only langchain_core and the standard library, so every phase's tests can collect before later phases exist.
"""

from __future__ import annotations

import json
from pathlib import Path

from langchain_core.language_models.fake_chat_models import FakeListChatModel

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "sample_project"


def act(tool: str, **args: object) -> str:
    """Build one reply in the action protocol, for example act("read_file", path="bill_splitter.py")."""
    return json.dumps({"tool": tool, "args": args})


def batch(*actions: str) -> str:
    """Several actions in one reply, as a JSON list. Each argument comes from act()."""
    return "[" + ", ".join(actions) + "]"


def scripted(*replies: str) -> FakeListChatModel:
    """A fake chat model that returns these replies in order. It cycles when they run out."""
    return FakeListChatModel(responses=list(replies))


class Approvals:
    """Records every approval request and answers with a fixed value."""

    def __init__(self, answer: bool = True) -> None:
        self.answer = answer
        self.asked: list[str] = []

    def __call__(self, request: str) -> bool:
        self.asked.append(request)
        return self.answer
