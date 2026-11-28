"""Sort the references in a guideline into GitHub, YouTube, other web links and local files. Pure regex, no LLM."""

from __future__ import annotations

import re
from collections.abc import Iterable
from urllib.parse import urlparse

from app.core.schemas import LinkSet

URL_RE = re.compile(r"https?://[^\s)\]>\"'`]+")
LOCAL_RE = re.compile(r"(?<![\w/:.-])((?:\.{0,2}/)?[\w./-]+\.(?:py|ipynb|md))(?![\w/-])")
YOUTUBE_HOSTS = ("youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be")


def _unique(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def extract_links(markdown: str) -> LinkSet:
    urls = _unique(url.rstrip(".,;:") for url in URL_RE.findall(markdown))
    github: list[str] = []
    youtube: list[str] = []
    web: list[str] = []
    for url in urls:
        host = (urlparse(url).hostname or "").lower()
        if host == "github.com":
            github.append(url)
        elif host in YOUTUBE_HOSTS:
            youtube.append(url)
        else:
            web.append(url)
    # Remove URLs first, so a file name inside a link is not also reported as a local file.
    without_urls = URL_RE.sub(" ", markdown)
    local = _unique(match.group(1) for match in LOCAL_RE.finditer(without_urls))
    return LinkSet(github=github, youtube=youtube, web=web, local=local)
