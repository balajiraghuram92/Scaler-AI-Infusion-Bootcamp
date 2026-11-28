"""Container health check in Python (DESIGN row 32). Standard library only, so the image needs no curl.

Usage: python scripts/healthcheck.py [URL]   (default http://127.0.0.1:8000/health, or HEALTH_URL)
Exit 0 when the URL answers HTTP 200 with JSON {"status": "ok"}; exit 1 otherwise, including when nothing listens.
"""

import json
import os
import sys
import urllib.request

DEFAULT_URL = "http://127.0.0.1:8000/health"
TIMEOUT_S = 3.0


def is_healthy(status: int, body: bytes) -> bool:
    """Pure check: the status must be 200 and the body must say ok. Anything else is unhealthy."""
    if status != 200:
        return False
    try:
        return json.loads(body).get("status") == "ok"
    except (ValueError, AttributeError):
        return False


def check(url: str, timeout: float = TIMEOUT_S) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:  # noqa: S310 (URL comes from the operator)
            return is_healthy(response.status, response.read())
    except OSError:  # connection refused, timeout, DNS failure, and HTTPError (a subclass of OSError)
        return False


def main(argv: list[str]) -> int:
    url = argv[1] if len(argv) > 1 else os.environ.get("HEALTH_URL", DEFAULT_URL)
    return 0 if check(url) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
