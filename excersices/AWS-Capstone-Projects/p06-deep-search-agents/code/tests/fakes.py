"""Test doubles for the model and the clock. Web doubles are in fake_web.py. Every model reply is scripted from fixtures.
Module-level imports stay light; make_deps imports the graph only when it is called."""
import threading
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field

from tests.fake_web import StubFetchTool, StubSearchTool
from tests.loaders import AS_OF, load_pages, load_replies, load_search_index

FAKE_USAGE = {"input_tokens": 500, "output_tokens": 100, "total_tokens": 600}


class KeyedFakeChatModel(BaseChatModel):
    """Returns the scripted reply whose key appears in the prompt. Records every prompt, so tests can inspect them.
    Each reply reports FAKE_USAGE, so token accounting runs offline."""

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
                message = AIMessage(content=reply, usage_metadata=FAKE_USAGE)
                return ChatResult(generations=[ChatGeneration(message=message)])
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


def make_deps(
    *,
    replies: dict[str, Any] | None = None,
    budget: Any = None,
    clock: Any = None,
    fetch_overrides: dict[str, str] | None = None,
    search_fail_on: frozenset[str] = frozenset(),
    search_index: dict[str, list[str]] | None = None,
    validate: bool = True,
) -> Any:
    """The production Deps shape, with fakes. `replies` overrides scripted replies by marker key."""
    from app.budget import Budget
    from app.config import load_entity
    from app.config import DEFAULT_ENTITY, DEFAULT_HALF_LIVES, DEFAULT_TRUST_CONFIG
    from app.graph.deps import Deps
    from app.sources.domains import load_trust_config
    from app.sources.freshness import load_half_lives

    pages = load_pages()
    scripted = load_replies()
    scripted.update({key: value if isinstance(value, str) else _as_text(value) for key, value in (replies or {}).items()})
    index = {**load_search_index(), **(search_index or {})}
    half_lives, default = load_half_lives(DEFAULT_HALF_LIVES)
    return Deps(
        llm=KeyedFakeChatModel(replies=scripted),
        search=StubSearchTool(index, pages, fail_on=search_fail_on),
        fetch=StubFetchTool(pages, fetch_overrides),
        trust=load_trust_config(DEFAULT_TRUST_CONFIG),
        entity=load_entity(DEFAULT_ENTITY),
        half_lives=half_lives,
        default_half_life=default,
        as_of=AS_OF,
        budget=budget or Budget(),
        clock=clock or (lambda: 0.0),
        validate=validate,
    )


def _as_text(value: Any) -> str:
    import json

    return json.dumps(value) if isinstance(value, (dict, list)) else str(value)
