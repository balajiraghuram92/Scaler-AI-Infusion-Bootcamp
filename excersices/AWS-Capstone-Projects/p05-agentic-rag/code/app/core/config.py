"""Agent limits, read from environment variables with defaults. Secrets are not read here.

Model and tool credentials are read inside app/core/llminfo.py and app/tools/tavily_search.py.
"""

import os
from dataclasses import dataclass


def _int_env(name: str, default: int) -> int:
    raw = (os.getenv(name) or "").strip()
    return int(raw) if raw else default


def _float_env(name: str, default: float) -> float:
    raw = (os.getenv(name) or "").strip()
    return float(raw) if raw else default


@dataclass(frozen=True)
class Settings:
    max_rounds: int = 3          # generation attempts per question: the loop cap
    top_k: int = 3               # passages fetched from the handbook store
    min_relevant: int = 1        # graded-relevant passages needed before web search is skipped
    min_coverage: float = 0.6    # share of a claim's terms that must appear in its cited text
    web_max_results: int = 3     # results kept from one web search

    def __post_init__(self) -> None:
        if not 1 <= self.max_rounds <= 5:
            raise ValueError("AGENT_MAX_ROUNDS must be between 1 and 5")
        if self.top_k < 1 or self.min_relevant < 1 or self.web_max_results < 1:
            raise ValueError("AGENT_TOP_K, WEB_MAX_RESULTS and min_relevant must be at least 1")
        if not 0.0 < self.min_coverage <= 1.0:
            raise ValueError("AGENT_MIN_COVERAGE must be above 0 and at most 1")

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            max_rounds=_int_env("AGENT_MAX_ROUNDS", 3),
            top_k=_int_env("AGENT_TOP_K", 3),
            min_coverage=_float_env("AGENT_MIN_COVERAGE", 0.6),
            web_max_results=_int_env("WEB_MAX_RESULTS", 3),
        )
