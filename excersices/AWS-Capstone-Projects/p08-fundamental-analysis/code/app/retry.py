"""Exponential backoff for analyst retries (27 Nov open item 4; base chosen 28 Nov, reference default, learner may change).

Attempt 1 runs at once. Each retry waits base x 2^(n-1) seconds first: 1 s, then 2 s with the default MAX_ATTEMPTS of 2.
"""

BACKOFF_BASE_SECONDS = 1.0  # reference default; tests pass base=0 so the suite does not sleep


def backoff_delays(attempts: int, base: float | None = None) -> list[float]:
    """The pause before each retry, one entry per retry (so attempts - 1 entries). base=None reads the module value."""
    base = BACKOFF_BASE_SECONDS if base is None else base
    if attempts < 1:
        raise ValueError("attempts must be at least 1")
    if base < 0:
        raise ValueError("the backoff base cannot be negative")
    return [base * 2**retry for retry in range(attempts - 1)]
