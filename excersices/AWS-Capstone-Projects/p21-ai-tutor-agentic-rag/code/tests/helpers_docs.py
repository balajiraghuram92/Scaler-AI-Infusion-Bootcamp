"""Offline helpers for the docs-tutor tests (site scope). No network, no .env.

ScriptedToolModel replies with the AIMessages it is given, in order, and records every message
list it receives. Its _stream yields the whole reply as one chunk, so tool calls survive the
streaming path that stream_turn uses. bind_tools returns self, so create_agent can run.
App imports happen inside the functions, so each test file imports only the phases it needs.
Verify on first install: see code/README.md, "Verify on first install".
"""

import asyncio
from pathlib import Path
from typing import Any

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, AIMessageChunk
from langchain_core.outputs import ChatGenerationChunk
from pydantic import Field

FIXTURE_DOCS = Path(__file__).parent / "fixtures" / "docs"
EMBED_SIZE = 16


class ScriptedToolModel(GenericFakeChatModel):
    """Scripted chat model that accepts tools. `seen` keeps each call's message contents."""

    seen: list[list[str]] = Field(default_factory=list)

    def _record(self, messages: Any) -> None:
        self.seen.append([str(m.content) for m in messages])

    def _generate(self, messages: Any, stop: Any = None, run_manager: Any = None, **kwargs: Any):
        self._record(messages)
        return super()._generate(messages, stop=stop, run_manager=run_manager, **kwargs)

    def _stream(self, messages: Any, stop: Any = None, run_manager: Any = None, **kwargs: Any):
        self._record(messages)
        message = next(self.messages)
        yield ChatGenerationChunk(
            message=AIMessageChunk(content=message.content, tool_calls=message.tool_calls)
        )

    def bind_tools(self, tools: Any, **kwargs: Any) -> "ScriptedToolModel":
        return self


def tool_call(name: str, args: dict, call_id: str) -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id, "type": "tool_call"}])


def tool_calls(calls: list[tuple[str, dict, str]]) -> AIMessage:
    """One model step that asks for several tools at once (a parallel step)."""
    return AIMessage(content="", tool_calls=[
        {"name": name, "args": args, "id": call_id, "type": "tool_call"} for name, args, call_id in calls
    ])


def text(reply: str) -> AIMessage:
    return AIMessage(content=reply)


def build_fixture_site(kb_root: Path, replies: list[AIMessage]):
    """Full docs world over the fictional pages: documents, chunks, KB on disk, index, agent."""
    from langchain_core.embeddings import DeterministicFakeEmbedding

    from app.agent.site import build_site_state
    from app.docs_config import SOURCES
    from app.pipeline.corpus import chunk_documents, read_documents
    from app.pipeline.index import index_chunks
    from app.pipeline.kb import build_kb
    from app.search.doc_index import MemoryDocIndex

    embedder = DeterministicFakeEmbedding(size=EMBED_SIZE)
    documents = read_documents(FIXTURE_DOCS, SOURCES)
    chunks = chunk_documents(documents)
    build_kb(documents, kb_root)
    index = MemoryDocIndex()
    index_chunks(chunks, embedder, index)
    model = ScriptedToolModel(messages=iter(replies))
    pages = {key: sum(1 for doc in documents if doc["source"] == key) for key in SOURCES}
    state = build_site_state(model, index, embedder, kb_root=kb_root, pages=pages, model_name="test")
    return state, model


def run_turn(state, question: str, thread_id: str = "t1", sources: list[str] | None = None) -> list[dict]:
    """Run one turn through stream_turn and return every event, in order."""
    from app.agent.events import stream_turn
    from app.docs_config import SOURCES

    chosen = list(SOURCES) if sources is None else sources

    async def collect() -> list[dict]:
        return [event async for event in stream_turn(state.agent, question, thread_id, chosen)]

    return asyncio.run(collect())


def events_of(events: list[dict], kind: str) -> list[dict]:
    return [event for event in events if event["type"] == kind]


def answer_text(events: list[dict]) -> str:
    return "".join(event["delta"] for event in events_of(events, "text-delta"))
