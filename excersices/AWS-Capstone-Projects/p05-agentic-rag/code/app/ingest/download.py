"""Download the document once, if it is not already on disk. Used for a PDF; offline tests pass an opener.

An existing file is never replaced. Without a URL and without a file, the function fails with a message.
"""

import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any


def download_if_missing(url: str, path: Path, opener: Callable[..., Any] = urllib.request.urlopen) -> bool:
    """Return True when a download happened, False when the file was already there."""
    if path.exists():
        return False
    if not url:
        raise ValueError(f"{path.name} is missing and DOC_URL is empty: set DOC_URL in .env or copy the file")
    path.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with opener(request, timeout=60) as response:
        path.write_bytes(response.read())
    return True
