"""Retry backoff for the outbox relay: exponential, capped. Pure function, no I/O.

Decided 28 Nov 2026 (DESIGN section 12): reference default, learner may change. After the first failed publish
a row waits 1 s, then 2 s, 4 s, 8 s and so on, and never more than 60 s (docs/adr/ADR-007).
"""

from __future__ import annotations

BASE_SECONDS = 1
CAP_SECONDS = 60


def retry_delay_seconds(attempts: int) -> int:
    """Seconds to wait after the given number of failed attempts (1 means the first failure)."""
    if attempts < 1:
        raise ValueError("attempts must be 1 or more: a delay is only defined after a failure")
    if attempts - 1 >= 6:  # 2**6 * 1 = 64 > 60, so the cap has been reached; also avoids a huge power
        return CAP_SECONDS
    return min(BASE_SECONDS * 2 ** (attempts - 1), CAP_SECONDS)
