"""Test helpers: the fixture location, the action builder and the scripted fake model. No network."""

from __future__ import annotations

import json
from pathlib import Path

from langchain_core.language_models.fake_chat_models import FakeListChatModel

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "workspace"


def act(tool: str, **args: object) -> str:
    """Build one reply in the action protocol, for example act("read_file", path="calc.py")."""
    return json.dumps({"tool": tool, "args": args})


def scripted(*replies: str) -> FakeListChatModel:
    """A fake chat model that returns these replies in order. It cycles when they run out."""
    return FakeListChatModel(responses=list(replies))
