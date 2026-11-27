"""Everything the nodes need from outside: the models, the store, web search, the limits and the rate gate."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from langchain_core.language_models import BaseChatModel

from app.core.config import Settings
from app.core.ratelimit import RateGate
from app.retrieval.store import ChunkStore

if TYPE_CHECKING:  # the web layer is imported only for type checkers, so Phase 3 code runs without it
    from app.tools.web_search import WebSearch


@dataclass(frozen=True)
class Deps:
    llm: BaseChatModel          # main brain: router, generator, grounding and answer checks
    fast_llm: BaseChatModel     # second, smaller model: the per-passage document grader
    store: ChunkStore
    web: "WebSearch"
    settings: Settings
    gate: RateGate | None = None  # shared by every call in one run; None means no pacing (tests)
