"""Offline fakes for search, fetch, tracing and the LLM. Fixtures are fictional. No network anywhere.

Import rule (fix pass, 27 Nov): this module imports only Phase 0 to 2 modules at the top. Modules from later
phases (app.state, app.graph) are imported inside the function that needs them, so early tests still collect.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from langchain_core.language_models.fake_chat_models import FakeListChatModel

from app.config import Settings, load_profiles, profiles_block
from app.core.schemas import SearchHit, TrustedSource

FIXTURES = Path(__file__).parent / "fixtures"
TODAY = date(2026, 11, 26)
ALLOWLIST = frozenset({"trusted-labs.example", "gov-stats.example"})
TOPIC = "Rainfall trends in the Lake Varro basin"
PLAN_1 = '{"query": "basin rainfall reports 2026"}'
PLAN_2 = '{"query": "official rainfall tables for the basin"}'
PLAN_3 = '{"query": "expert guidance on basin water planning"}'
DRAFT_CITED = (
    "The basin received more rain this year than in a typical year [S1].\n\n"
    "Official tables show the same trend across every district [S2]."
)
DRAFT_UNCITED_SECOND = (
    "The basin received more rain this year [S1].\n\n"
    "This paragraph makes a claim and has no citation at all."
)
REVIEW_PASS = '{"reviews": []}'
REVIEW_FAIL = (
    '{"reviews": [{"profile": "article", "location": "Paragraph 2", "comment": "No citation."}]}'
)


def make_settings(max_results: int = 10, max_edits: int = 2) -> Settings:
    return Settings(
        allowlist=ALLOWLIST,
        max_source_age_days=365,
        max_results=max_results,
        max_edits=max_edits,
        fetch_enabled=False,
    )


def load_brief() -> str:
    return (FIXTURES / "brief.md").read_text(encoding="utf-8")


def style_guide_text() -> str:
    """The profiles block the live code builds from PROFILES_DIR, built here from the fixture folder."""
    return profiles_block(load_profiles(str(FIXTURES / "profiles")))


def load_hits() -> list[SearchHit]:
    raw = json.loads((FIXTURES / "search_hits.json").read_text(encoding="utf-8"))
    return [SearchHit.model_validate(item) for item in raw]


def trusted_sources() -> list[TrustedSource]:
    """Two kept hits from the fixture, numbered S1 and S2 as Nova would number them."""
    hits = load_hits()
    return [
        TrustedSource(id="S1", **hits[0].model_dump()),
        TrustedSource(id="S2", **hits[5].model_dump()),
    ]


class FakeSearch:
    def __init__(self, hits: list[SearchHit]) -> None:
        self._hits = hits
        self.calls: list[str] = []

    async def search(self, query: str, max_results: int) -> list[SearchHit]:
        self.calls.append(query)
        return [hit.model_copy() for hit in self._hits[:max_results]]


class RecordingTracer:
    def __init__(self) -> None:
        self.events: list[tuple[str, dict[str, Any]]] = []

    def event(self, name: str, attributes: dict[str, Any]) -> None:
        self.events.append((name, dict(attributes)))

    def count(self, name: str) -> int:
        return sum(1 for event_name, _ in self.events if event_name == name)


class FakeFetcher:
    def __init__(self) -> None:
        self.urls: list[str] = []

    async def fetch_text(self, url: str) -> str:
        self.urls.append(url)
        return f"Excerpt for {url}"


def scripted_llm(replies: list[str]) -> FakeListChatModel:
    """Replies are consumed in call order. The graph's call order is fixed, so the script is deterministic."""
    return FakeListChatModel(responses=replies)


def make_deps(
    replies: list[str],
    *,
    search: FakeSearch | None = None,
    tracer: RecordingTracer | None = None,
    fetcher: Any = None,
    settings: Settings | None = None,
    article_dir: Path | None = None,
):
    """Returns (deps, search, tracer). Planner and writer share one scripted model, so the replies stay in order."""
    from app.state import Deps  # imported here: app.state is a Phase 3 module

    fake_search = search or FakeSearch(load_hits())
    fake_tracer = tracer or RecordingTracer()
    llm = scripted_llm(replies)
    deps = Deps(
        search=fake_search,
        llm=llm,
        planner_llm=llm,
        settings=settings or make_settings(),
        style_guide=style_guide_text(),
        tracer=fake_tracer,
        fetcher=fetcher,
        today=TODAY,
        article_dir=article_dir,
    )
    return deps, fake_search, fake_tracer
