"""Test helpers. Offline only: a scripted model that answers per role, and a stub web search.

RoleScriptedChatModel is a FakeListChatModel. Each queue belongs to one role tag that the production
prompts already carry (app/graph/prompts.py). An empty queue raises, so a test fails loudly when the
graph calls a model more often than the test expects.
"""

import json
import re
from pathlib import Path
from typing import Any

from langchain_core.language_models.fake_chat_models import FakeListChatModel
from pydantic import Field

from app.core.config import Settings
from app.graph.build import build_agent_graph
from app.graph.deps import Deps
from app.ingest.chunker import chunk_pages
from app.ingest.ingest import ingest_document
from app.ingest.readers import MarkdownPageReader
from app.retrieval.memory_store import MemoryChunkStore
from app.retrieval.store import Passage
from app.tools.web_search import WebResult, WebSearchError

FIXTURES = Path(__file__).parent / "fixtures"
FIXTURE = FIXTURES / "ardenvale_handbook.md"
OVERTIME_Q = "How much is overtime for a Mark II bike?"
REFUND_Q = "What is the refund window for a membership?"
CHESS_Q = "Who won the 1998 chess championship?"
CLAIM_OVERTIME = "Overtime on a Mark II bike costs 5 credits per 15 minutes."
CLAIM_CHESS = "Ada Vance won the 1998 chess championship."
_ROLE_TAG = re.compile(r"\[role=([a-z_]+)\]")


class RoleScriptedChatModel(FakeListChatModel):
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


class StubWebSearch:
    """Canned results for tests. Records every query so a test can assert the fallback ran."""

    def __init__(self, results: list[WebResult] | None = None, fail: bool = False) -> None:
        self._results = list(results or [])
        self._fail = fail
        self.queries: list[str] = []

    def search(self, query: str) -> list[WebResult]:
        self.queries.append(query)
        if self._fail:
            raise WebSearchError("stub failure")
        return list(self._results)


def canned_web() -> list[WebResult]:
    rows = json.loads((FIXTURES / "web_results.json").read_text(encoding="utf-8"))
    return [WebResult(**row) for row in rows]


def fixture_passages() -> list[Passage]:
    return chunk_pages(MarkdownPageReader().read_pages(FIXTURE), source=FIXTURE.name)


def build_world(
    queues: dict[str, list[str]],
    web: StubWebSearch | None = None,
    max_rounds: int = 3,
) -> tuple[Any, RoleScriptedChatModel, StubWebSearch]:
    """Real graph, in-memory store loaded with the fixture, scripted model, stub web search."""
    llm = RoleScriptedChatModel(responses=[], queues={k: list(v) for k, v in queues.items()})
    store = MemoryChunkStore()
    ingest_document(FIXTURE, MarkdownPageReader(), store)
    if web is None:
        web = StubWebSearch(canned_web())
    deps = Deps(llm=llm, store=store, web=web, settings=Settings(max_rounds=max_rounds))
    return build_agent_graph(deps), llm, web


def route_json(route: str) -> str:
    return json.dumps({"route": route, "reason": "scripted"})


def grade_json(verdict: str) -> str:
    return json.dumps({"verdict": verdict, "reason": "scripted"})


def draft_json(claims: list[tuple[str, list[str]]]) -> str:
    return json.dumps({"claims": [{"text": text, "cites": cites} for text, cites in claims]})


GOOD_OVERTIME_DRAFT = draft_json([(CLAIM_OVERTIME, ["p2-c1"])])
GOOD_CHESS_DRAFT = draft_json([(CLAIM_CHESS, ["w1"])])
