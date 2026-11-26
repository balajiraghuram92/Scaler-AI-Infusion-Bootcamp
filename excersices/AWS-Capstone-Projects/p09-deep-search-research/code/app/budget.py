"""Run budget in plain Python: search count, page count and wall-clock limit. No model is involved."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Budget:
    max_searches: int = 5
    max_pages: int = 20
    timeout_s: float = 90.0

    def __post_init__(self) -> None:
        if self.max_searches < 1 or self.max_pages < 1:
            raise ValueError("max_searches and max_pages must be at least 1")
        if self.timeout_s <= 0:
            raise ValueError("timeout_s must be greater than 0")


def expired(started_at: float, now: float, timeout_s: float) -> bool:
    """True once the wall-clock limit is spent. Both times must come from the same clock."""
    return now - started_at >= timeout_s
