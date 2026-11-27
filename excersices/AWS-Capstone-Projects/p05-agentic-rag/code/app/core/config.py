"""Agent limits and document settings, read from environment variables with defaults. Secrets are not read here.

Model and tool credentials are read inside app/core/llminfo.py and app/tools/tavily_search.py.
"""

import os
from dataclasses import dataclass

DEFAULT_TOPIC = (
    "the Ardenvale rider handbook: bike models, membership fees, overtime, refunds, "
    "lost bikes, servicing and rider safety"
)


def _int_env(name: str, default: int) -> int:
    raw = (os.getenv(name) or "").strip()
    return int(raw) if raw else default


def _float_env(name: str, default: float) -> float:
    raw = (os.getenv(name) or "").strip()
    return float(raw) if raw else default


def _str_env(name: str, default: str) -> str:
    return (os.getenv(name) or "").strip() or default


@dataclass(frozen=True)
class Settings:
    max_rounds: int = 3          # generation attempts per question: the loop cap
    top_k: int = 3               # passages fetched from the handbook store (the site's default is 4)
    min_relevant: int = 1        # graded-relevant passages needed before web search is skipped
    min_coverage: float = 0.6    # share of a claim's terms that must appear in its cited text
    web_max_results: int = 3     # results kept from one web search
    max_rpm: int = 60            # model calls per minute for the whole run (ratelimit.py); the site uses 10
    run_deadline_s: float = 120.0  # wall-clock budget per question (deadline.py); the run stops at its next call
    pdf_topic: str = DEFAULT_TOPIC        # one line the router reads; the router never opens the document
    answers_log: str = "answers_log.md"   # every question and reply is appended here; "" turns it off
    doc_path: str = "tests/fixtures/ardenvale_handbook.md"  # .md fixture, or a .pdf (needs pypdf)
    doc_url: str = ""            # downloaded to doc_path once, if doc_path is a .pdf and missing

    def __post_init__(self) -> None:
        if not 1 <= self.max_rounds <= 5:
            raise ValueError("AGENT_MAX_ROUNDS must be between 1 and 5")
        if self.top_k < 1 or self.min_relevant < 1 or self.web_max_results < 1:
            raise ValueError("AGENT_TOP_K, WEB_MAX_RESULTS and min_relevant must be at least 1")
        if not 0.0 < self.min_coverage <= 1.0:
            raise ValueError("AGENT_MIN_COVERAGE must be above 0 and at most 1")
        if self.max_rpm < 1:
            raise ValueError("MAX_RPM must be at least 1")
        if self.run_deadline_s <= 0:
            raise ValueError("RUN_DEADLINE_S must be greater than 0")
        if not self.pdf_topic.strip():
            raise ValueError("PDF_TOPIC must not be empty")

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            max_rounds=_int_env("AGENT_MAX_ROUNDS", 3),
            top_k=_int_env("AGENT_TOP_K", 3),
            min_coverage=_float_env("AGENT_MIN_COVERAGE", 0.6),
            web_max_results=_int_env("WEB_MAX_RESULTS", 3),
            max_rpm=_int_env("MAX_RPM", 60),
            run_deadline_s=_float_env("RUN_DEADLINE_S", 120.0),
            pdf_topic=_str_env("PDF_TOPIC", DEFAULT_TOPIC),
            answers_log=os.environ.get("ANSWERS_LOG", "answers_log.md").strip(),
            doc_path=_str_env("DOC_PATH", "tests/fixtures/ardenvale_handbook.md"),
            doc_url=_str_env("DOC_URL", ""),
        )
