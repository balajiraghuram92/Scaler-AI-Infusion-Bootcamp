"""YouTube transcript reader behind a client interface (28 Nov build pass). The live transcript service is not chosen.

TranscriptClient.fetch(video_id) returns caption segments in order, each a dict with a "text" key. The reader:
- accepts only youtube.com /watch?v= and youtu.be/ links; any other host is refused before the client is called;
- raises ValueError when the client returns no text, so an empty result is never written as a transcript.
Tests pass FakeTranscriptClient (tests/fakes_tools.py). media_clients.UnwiredTranscriptReader stays the default.
"""

from __future__ import annotations

import re
from typing import Protocol
from urllib.parse import parse_qs, urlparse

WATCH_HOSTS = frozenset({"youtube.com", "www.youtube.com", "m.youtube.com"})
SHORT_HOST = "youtu.be"
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")


class TranscriptClient(Protocol):
    async def fetch(self, video_id: str) -> list[dict[str, str]]: ...


def video_id(url: str) -> str:
    """The 11-character id from a YouTube watch or short link. Any other URL raises ValueError."""
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower()
    if host in WATCH_HOSTS and parsed.path == "/watch":
        candidate = parse_qs(parsed.query).get("v", [""])[0]
    elif host == SHORT_HOST:
        candidate = parsed.path.lstrip("/")
    else:
        raise ValueError(f"Not a YouTube video URL: {url}")
    if not VIDEO_ID.fullmatch(candidate):
        raise ValueError(f"No 11-character YouTube video id in: {url}")
    return candidate


class YouTubeTranscriptReader:
    """Implements the TranscriptReader protocol used by media.ingest_media: transcript(url) -> str."""

    def __init__(self, client: TranscriptClient) -> None:
        self._client = client

    async def transcript(self, url: str) -> str:
        vid = video_id(url)
        segments = await self._client.fetch(vid)
        parts = [str(seg.get("text", "")).strip() for seg in segments]
        text = " ".join(part for part in parts if part)
        if not text:
            raise ValueError(f"No transcript text for video {vid}")
        return text
