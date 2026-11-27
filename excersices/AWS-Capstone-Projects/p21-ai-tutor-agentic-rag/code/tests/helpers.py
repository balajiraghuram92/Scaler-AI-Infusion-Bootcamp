"""Shared lesson-extension test helpers. Offline only: scripted replies and deterministic fake embeddings.

App modules are imported inside the functions, so a test file that imports only this module
(for example the Phase E1 config test) collects before the later-phase modules exist.
The fake embeddings are seeded from text length, so vector ranking here is noise. The
acceptance tests are built so that one keyword match decides the top hit (see test_acceptance.py).
"""

from pathlib import Path
from typing import Any

from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from pydantic import Field

CORPUS_DIR = Path(__file__).parent / "fixtures" / "corpus"
EMBEDDER = DeterministicFakeEmbedding(size=16)


class RecordingFakeLLM(FakeListChatModel):
    """Replies in order (FakeListChatModel) and keeps every prompt it was given."""

    prompts: list[str] = Field(default_factory=list)

    def _call(self, messages: Any, stop: Any = None, run_manager: Any = None, **kwargs: Any) -> str:
        self.prompts.append("\n".join(str(m.content) for m in messages))
        return super()._call(messages, stop=stop, run_manager=run_manager, **kwargs)


def build_world(replies: list[str]) -> tuple[Any, RecordingFakeLLM, Any]:
    """Real graph, in-memory store loaded with the fictional lessons, scripted LLM."""
    from app.graph.nodes import Deps
    from app.graph.tutor import build_tutor_graph
    from app.ingest.ingest import ingest_dir
    from app.retrieval.store import MemoryStore

    llm = RecordingFakeLLM(responses=replies)
    store = MemoryStore()
    ingest_dir(CORPUS_DIR, store=store, embedder=EMBEDDER)
    graph = build_tutor_graph(Deps(llm=llm, embedder=EMBEDDER, store=store))
    return graph, llm, store


def config_for(user_id: str, thread_id: str = "thread-1") -> dict[str, Any]:
    """Same shape the API builds: scoped thread id plus user id, both in configurable."""
    from app.graph.tutor import scoped_thread_id

    return {
        "configurable": {
            "thread_id": scoped_thread_id(user_id, thread_id),
            "user_id": user_id,
        }
    }


def add_note(store: Any, user_id: str, source: str, text: str) -> int:
    from app.ingest.ingest import ingest_text

    return ingest_text(source, text, store=store, embedder=EMBEDDER, owner_id=user_id)
