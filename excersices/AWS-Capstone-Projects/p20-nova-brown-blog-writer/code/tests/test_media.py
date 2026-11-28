"""GitHub and YouTube ingestion with fake readers and a scripted model (27 Nov pass). No network."""

from __future__ import annotations

import asyncio

import pytest

from app.core.errors import ResearchStepFailed
from app.core.schemas import LinkSet
from app.tools.media import ingest_media
from app.tools.media_clients import UnwiredTranscriptReader, repo_parts
from app.tools.research_file import render_research
from tests.fakes import scripted_llm

REPO = "https://github.com/acme/rag-demo"
VIDEO = "https://www.youtube.com/watch?v=fictional123"


class FakeRepos:
    async def read_repo(self, url: str) -> str:
        return "# rag-demo\nA fictional README."


class BrokenRepos:
    async def read_repo(self, url: str) -> str:
        raise RuntimeError("repo is private (fictional)")


class FakeVideos:
    async def transcript(self, url: str) -> str:
        return "Hello, this is a fictional transcript."


def _links() -> LinkSet:
    return LinkSet(github=[REPO], youtube=[VIDEO])


def test_repo_parts_reads_owner_and_repo_and_refuses_other_hosts():
    assert repo_parts(REPO + ".git") == ("acme", "rag-demo")
    with pytest.raises(ValueError, match="Not a GitHub repo URL"):
        repo_parts("https://example.com/acme/rag-demo")


def test_github_summary_and_youtube_transcript_become_notes():
    llm = scripted_llm(["- point one\n- point two"])
    notes = asyncio.run(ingest_media(_links(), FakeRepos(), FakeVideos(), llm))
    by_kind = {note.kind: note for note in notes}
    assert by_kind["github"].text == "- point one\n- point two"
    assert by_kind["youtube"].text == "Hello, this is a fictional transcript."
    assert all(note.error == "" for note in notes)


def test_one_failed_link_is_reported_in_its_note_and_the_rest_still_run():
    llm = scripted_llm([])  # the github summary never runs, because the reader fails first
    notes = asyncio.run(ingest_media(_links(), BrokenRepos(), FakeVideos(), llm))
    by_kind = {note.kind: note for note in notes}
    assert "RuntimeError" in by_kind["github"].error
    assert by_kind["youtube"].text.startswith("Hello")


def test_every_link_failing_stops_the_step():
    with pytest.raises(ResearchStepFailed, match="media: 0 of 2 succeeded"):
        asyncio.run(ingest_media(_links(), BrokenRepos(), UnwiredTranscriptReader(), scripted_llm([])))


def test_a_kind_without_a_reader_is_skipped_and_makes_no_model_call():
    notes = asyncio.run(ingest_media(_links(), None, None, scripted_llm([])))
    assert notes == []


def test_research_file_lists_each_media_note_in_a_collapsible_block():
    llm = scripted_llm(["- point one"])
    notes = asyncio.run(ingest_media(_links(), FakeRepos(), None, llm))
    text = render_research([], notes)
    assert "## Media Notes" in text
    assert f"<summary>github: {REPO}</summary>" in text
    assert "- point one" in text
