"""Real readers for GitHub and YouTube (27 Nov pass). Only GitHub is wired here.

GitHub is plain REST to a non-LLM service, so httpx.AsyncClient is allowed (ADR-003). YouTube needs a transcript
client that this repo has not chosen yet, so its reader raises NotImplementedError when called, and no fake
transcript is ever returned as if it were real.
"""

from __future__ import annotations

from urllib.parse import urlparse

import httpx

GITHUB_API = "https://api.github.com"


def repo_parts(url: str) -> tuple[str, str]:
    """owner and repo from https://github.com/owner/repo[/...]. Any other URL is refused."""
    parsed = urlparse(url)
    if (parsed.hostname or "").lower() != "github.com":
        raise ValueError(f"Not a GitHub repo URL: {url}")
    parts = [part for part in parsed.path.split("/") if part]
    if len(parts) < 2:
        raise ValueError(f"GitHub URL has no owner and repo: {url}")
    return parts[0], parts[1].removesuffix(".git")


class HttpxRepoReader:
    """Reads a repository's README as raw text through the GitHub REST API. Close it with aclose()."""

    def __init__(self, token: str | None = None, timeout_s: float = 10.0) -> None:
        headers = {"Accept": "application/vnd.github.raw", "User-Agent": "p20-blog-writer/0.1"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self._client = httpx.AsyncClient(base_url=GITHUB_API, timeout=timeout_s, headers=headers)

    async def read_repo(self, url: str) -> str:
        owner, repo = repo_parts(url)
        response = await self._client.get(f"/repos/{owner}/{repo}/readme")
        response.raise_for_status()
        return response.text

    async def aclose(self) -> None:
        await self._client.aclose()


class UnwiredTranscriptReader:
    """Placeholder until a transcript client is chosen. It fails when used, so a run cannot pass off nothing as a transcript."""

    async def transcript(self, url: str) -> str:
        raise NotImplementedError("YouTube transcripts need a transcript client (not chosen yet; live phase).")
