"""Run budget in plain Python: search, page and token limits, rounds, and a wall-clock limit. No model is involved.

Per-worker quotas split the totals, so the sum over all workers and rounds cannot exceed the total (ADR-001)."""
from dataclasses import dataclass

MAX_CHECKS = 5  # from the brief: the planner's output is cut to this many checks in one round
MAX_ROUNDS = 3  # a hard ceiling for max_rounds; the default is 2 (one more round for unknown checks)
STOP_SEARCH_CAP = "search cap"
STOP_PAGE_CAP = "page cap"
STOP_TOKEN_CAP = "token cap"
STOP_WALL_CLOCK = "wall-clock limit"


@dataclass(frozen=True)
class Budget:
    max_searches: int = 10  # total searches in the run, all rounds
    max_pages: int = 40  # total pages read in the run, all rounds
    timeout_s: float = 90.0  # wall-clock limit for the whole run
    max_tokens: int = 200_000  # total model tokens in the run, all rounds
    max_rounds: int = 2  # 1 means no second round

    def __post_init__(self) -> None:
        if not 1 <= self.max_searches <= MAX_CHECKS * MAX_ROUNDS:
            raise ValueError(f"max_searches must be between 1 and {MAX_CHECKS * MAX_ROUNDS}")
        if self.max_pages < 1:
            raise ValueError("max_pages must be at least 1")
        if self.timeout_s <= 0:
            raise ValueError("timeout_s must be greater than 0")
        if self.max_tokens < 1:
            raise ValueError("max_tokens must be at least 1")
        if not 1 <= self.max_rounds <= MAX_ROUNDS:
            raise ValueError(f"max_rounds must be between 1 and {MAX_ROUNDS}")


def expired(started_at: float, now: float, timeout_s: float) -> bool:
    """True once the wall-clock limit is spent. Both times must come from the same clock."""
    return now - started_at >= timeout_s


def _share(total: int, workers: int) -> int:
    if workers < 1:
        raise ValueError("workers must be at least 1")
    return total // workers


def page_quota(max_pages: int, workers: int) -> int:
    """Pages each worker may read in one round. workers is checks times rounds. Can be 0."""
    return _share(max_pages, workers)


def token_quota(max_tokens: int, workers: int) -> int:
    """Tokens each worker may spend on extraction. Same split as page_quota."""
    return _share(max_tokens, workers)
