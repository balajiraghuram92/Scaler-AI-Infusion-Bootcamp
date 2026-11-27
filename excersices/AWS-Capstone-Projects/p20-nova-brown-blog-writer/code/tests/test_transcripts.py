"""YouTube transcript reader behind the client interface, with a fake client. Offline, no network."""

from __future__ import annotations

import asyncio

import pytest

from app.tools.media import ingest_media
from app.tools.transcripts import YouTubeTranscriptReader, video_id
from app.core.schemas import LinkSet
from tests.fakes_tools import FakeTranscriptClient

VID = "abc123DEF_-"
SEGMENTS = {VID: [{"text": " Welcome to the talk. "}, {"text": ""}, {"text": "Rainfall fell in July."}]}


@pytest.mark.parametrize("url", [
    f"https://www.youtube.com/watch?v={VID}",
    f"https://youtube.com/watch?v={VID}&t=42s",
    f"https://youtu.be/{VID}?si=share",
    f"https://m.youtube.com/watch?v={VID}",
])
def test_watch_and_short_links_give_the_id(url):
    assert video_id(url) == VID


@pytest.mark.parametrize("url", [
    "https://example.com/watch?v=abc123DEF_-",   # wrong host
    "https://www.youtube.com/playlist?list=x",   # not a watch link
    "https://www.youtube.com/watch?v=short",     # id too short
    "https://www.youtube.com/watch?v=",          # no id
])
def test_other_links_are_refused(url):
    with pytest.raises(ValueError):
        video_id(url)


def test_reader_joins_the_non_empty_segments():
    client = FakeTranscriptClient(SEGMENTS)
    text = asyncio.run(YouTubeTranscriptReader(client).transcript(f"https://youtu.be/{VID}"))
    assert text == "Welcome to the talk. Rainfall fell in July."
    assert client.requested == [VID]


def test_empty_transcript_raises_and_is_not_written_as_text():
    client = FakeTranscriptClient({})
    with pytest.raises(ValueError, match="No transcript text"):
        asyncio.run(YouTubeTranscriptReader(client).transcript(f"https://youtu.be/{VID}"))


def test_refused_link_never_reaches_the_client():
    client = FakeTranscriptClient(SEGMENTS)
    with pytest.raises(ValueError):
        asyncio.run(YouTubeTranscriptReader(client).transcript("https://example.com/x"))
    assert client.requested == []


def test_ingest_media_keeps_a_good_video_and_reports_a_bad_one():
    client = FakeTranscriptClient(SEGMENTS)
    links = LinkSet(github=[], youtube=[f"https://youtu.be/{VID}", "https://www.youtube.com/watch?v=nothing0000"],
                    web=[], local=[])
    notes = asyncio.run(ingest_media(links, None, YouTubeTranscriptReader(client), llm=None))
    by_url = {note.url: note for note in notes}
    assert by_url[f"https://youtu.be/{VID}"].text == "Welcome to the talk. Rainfall fell in July."
    assert by_url["https://www.youtube.com/watch?v=nothing0000"].error.startswith("ValueError")
