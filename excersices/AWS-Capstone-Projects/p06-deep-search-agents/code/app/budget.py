"""Run budget in plain Python: check count, search count, page count and wall-clock limit. No model is involved."""
from dataclasses import dataclass

MAX_CHECKS = 5  # hard limit from the brief: planner output is cut to this many checks
STOP_SEARCH_CAP = "search cap"
STOP_PAGE_CAP = "page cap"
STOP_WALL_CLOCK = "wall-clock limit"


@dataclass(frozen=True)
class Budget:
    max_searches: int = 5
    max_pages: int = 12
    timeout_s: float = 90.0

    def __post_init__(self) -> None:
        if not 1 <= self.max_searches <= MAX_CHECKS:
            raise ValueError(f"max_searches must be between 1 and {MAX_CHECKS}")
        if self.max_pages < 1:
            raise ValueError("max_pages must be at least 1")
        if self.timeout_s <= 0:
            raise ValueError("timeout_s must be greater than 0")


def expired(started_at: float, now: float, timeout_s: float) -> bool:
    """True once the wall-clock limit is spent. Both times must come from the same clock."""
    return now - started_at >= timeout_s


def page_quota(max_pages: int, workers: int) -> int:
    """Pages each check worker may fetch. workers times quota never exceeds max_pages (the quota can be 0)."""
    if workers < 1:
        raise ValueError("workers must be at least 1")
    return max_pages // workers
