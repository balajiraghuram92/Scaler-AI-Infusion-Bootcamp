"""Test doubles for the model and the clock. Web doubles are in fake_web.py. Every model reply is scripted from fixtures."""
import json
import threading
from datetime import date
from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field

from app.budget import Budget
from app.config import DEFAULT_TRUST_CONFIG
from app.graph.deps import Deps
from app.sources.domains import load_trust_config
from tests.fake_web import StubFetchTool, StubSearchTool, load_pages, load_search_index

AS_OF = date(2026, 11, 26)
FIXTURES = Path(__file__).parent / "fixtures"


class KeyedFakeChatModel(BaseChatModel):
    """Returns the scripted reply whose key appears in the prompt. Records every prompt, so tests can inspect them.

    Keyed replies do not depend on the order in which parallel workers call the model.
    """

    replies: dict[str, str]
    recorded: list[str] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "keyed-fake"

    def _generate(self, messages: list[BaseMessage], stop: Any = None, run_manager: Any = None, **kwargs: Any) -> ChatResult:
        prompt = str(messages[-1].content)
        self.recorded.append(prompt)
        for key, reply in self.replies.items():
            if key in prompt:
                return ChatResult(generations=[ChatGeneration(message=AIMessage(content=reply))])
        raise KeyError(f"no scripted reply for prompt: {prompt[:80]!r}")


class ScriptedClock:
    """Returns the scripted readings in order, then `after` forever. Moves a run past its deadline without sleeping."""

    def __init__(self, readings: list[float], after: float) -> None:
        self._readings = list(readings)
        self._after = after
        self._lock = threading.Lock()

    def __call__(self) -> float:
        with self._lock:
            return self._readings.pop(0) if self._readings else self._after


def _as_text(value: Any) -> str:
    return json.dumps(value) if isinstance(value, dict) else str(value)


def load_replies() -> dict[str, str]:
    raw = json.loads((FIXTURES / "llm_replies.json").read_text(encoding="utf-8"))
    return {key: _as_text(value) for key, value in raw.items() if not key.startswith("_")}


def load_brief() -> str:
    return (FIXTURES / "brief.txt").read_text(encoding="utf-8").strip()


def load_expected() -> dict[str, str]:
    raw = json.loads((FIXTURES / "expected_verdicts.json").read_text(encoding="utf-8"))
    return {key: value for key, value in raw.items() if not key.startswith("_")}


def make_deps(
    *,
    replies: dict[str, Any] | None = None,
    budget: Budget | None = None,
    clock: Any = None,
    fetch_overrides: dict[str, str] | None = None,
    search_fail_on: frozenset[str] = frozenset(),
    max_age_days: int = 365,
) -> Deps:
    """The production Deps shape, with fakes. `replies` overrides scripted replies by marker key."""
    pages = load_pages()
    scripted = load_replies()
    scripted.update({key: _as_text(value) for key, value in (replies or {}).items()})
    return Deps(
        llm=KeyedFakeChatModel(replies=scripted),
        search=StubSearchTool(load_search_index(), pages, fail_on=search_fail_on),
        fetch=StubFetchTool(pages, fetch_overrides),
        trust=load_trust_config(DEFAULT_TRUST_CONFIG),
        as_of=AS_OF,
        budget=budget or Budget(max_searches=5, max_pages=12, timeout_s=90.0),
        max_age_days=max_age_days,
        clock=clock or (lambda: 0.0),
    )
