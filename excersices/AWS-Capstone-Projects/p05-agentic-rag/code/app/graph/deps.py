"""Everything the nodes need from outside: the model, the store, web search and the limits."""

from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel

from app.core.config import Settings
from app.retrieval.store import ChunkStore
from app.tools.web_search import WebSearch


@dataclass(frozen=True)
class Deps:
    llm: BaseChatModel
    store: ChunkStore
    web: WebSearch
    settings: Settings
