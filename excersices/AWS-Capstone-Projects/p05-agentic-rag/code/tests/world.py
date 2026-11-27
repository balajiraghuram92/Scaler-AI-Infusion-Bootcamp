"""Build the real graph with a scripted model, the fixture store and a stub web search (phase 7 onward).

The graph imports are inside build_world, so a test file that imports this module still collects in
earlier phases; only a call to build_world needs the later code.
"""

from typing import Any

from tests.scripted import RoleScriptedChatModel
from tests.stubs import StubWebSearch


def build_world(
    queues: dict[str, list[str]],
    web: StubWebSearch | None = None,
    max_rounds: int = 3,
) -> tuple[Any, RoleScriptedChatModel, StubWebSearch]:
    from app.core.config import Settings
    from app.graph.build import build_agent_graph
    from app.graph.deps import Deps
    from app.ingest.ingest import ingest_document
    from app.ingest.readers import MarkdownPageReader
    from app.retrieval.memory_store import MemoryChunkStore
    from tests.helpers import FIXTURE
    from tests.stubs import canned_web

    llm = RoleScriptedChatModel(responses=[], queues={k: list(v) for k, v in queues.items()})
    store = MemoryChunkStore()
    ingest_document(FIXTURE, MarkdownPageReader(), store)
    if web is None:
        web = StubWebSearch(canned_web())
    # One scripted model serves both roles, so roles_seen shows every call in order.
    deps = Deps(llm=llm, fast_llm=llm, store=store, web=web, settings=Settings(max_rounds=max_rounds))
    return build_agent_graph(deps), llm, web
