"""Test doubles for the finance track. Same method names as the live clients. Companies and figures are the site's
NVIDIA numbers; AMD and Intel values are fictional test values in the range of the site's sample memo."""
import json
import threading
from decimal import Decimal
from pathlib import Path

from langchain_core.language_models.fake_chat_models import FakeListChatModel

from app.fin.data import parse_metrics
from app.fin.execute import ExecContext
from app.fin.models import CompanyMetrics
from app.fin.ratelimit import RateGate

FIXTURES = Path(__file__).parent / "fixtures"
NAMES = {"NVDA": "NVIDIA", "AMD": "AMD", "INTC": "INTEL"}
TICKERS = ["NVDA", "AMD", "INTC"]


def load_fixture(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def nvda_metrics() -> CompanyMetrics:
    payload = load_fixture("fin_payloads.json")
    return parse_metrics("NVDA", payload["income_payload"], payload["snapshot_payload"])


def fictional_metrics(ticker: str) -> CompanyMetrics:
    """Fictional values in the range of the site's sample memo. Intel's operating margin is set so the clean run has no error."""
    table = {
        "AMD": dict(revenue=Decimal("22700.0"), revenue_growth=Decimal("-3.9"), gross_margin=Decimal("46.1"),
                    operating_margin=Decimal("10.5"), pe_ratio=Decimal("195.3"), eps=Decimal("1.2")),
        "INTC": dict(revenue=Decimal("54200.0"), revenue_growth=Decimal("-14.0"), gross_margin=Decimal("41.5"),
                     operating_margin=Decimal("12.0"), pe_ratio=Decimal("95.2"), eps=Decimal("0.6")),
    }
    return CompanyMetrics(ticker=ticker, fiscal_year=2024, year_end_month=12, **table[ticker])


class FakeMetrics:
    """Returns parsed metrics. failures[ticker] = how many calls raise before the call succeeds (99 means down all day)."""

    def __init__(self, failures: dict[str, int] | None = None) -> None:
        self._failures = dict(failures or {})
        self._lock = threading.Lock()
        self.calls: list[str] = []

    def get_metrics(self, ticker: str) -> CompanyMetrics:
        with self._lock:
            self.calls.append(ticker)
            if self._failures.get(ticker, 0) > 0:
                self._failures[ticker] -= 1
                raise RuntimeError("simulated provider outage")
        return nvda_metrics() if ticker == "NVDA" else fictional_metrics(ticker)


class FakeFilings:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def get_risk_factors(self, ticker: str) -> str:
        self.calls.append(ticker)
        return f"Supply of advanced chips may be constrained. Export rules may change for {NAMES[ticker]}."


class FakeNews:
    def __init__(self) -> None:
        self.queries: list[str] = []

    def __call__(self, query: str) -> str:
        self.queries.append(query)
        return "Reuters (https://reuters.com/x)\nAI-chip demand stayed strong this quarter."


class ManualClock:
    def __init__(self) -> None:
        self._now = 0.0
        self._lock = threading.Lock()

    def __call__(self) -> float:
        with self._lock:
            return self._now

    def advance(self, seconds: float) -> None:
        with self._lock:
            self._now += seconds


def make_ctx(
    replies: list[str],
    *,
    metrics: FakeMetrics | None = None,
    filings: FakeFilings | None = None,
    news: FakeNews | None = None,
    clock=None,
    timeout_s: float = 90.0,
) -> ExecContext:
    return ExecContext(
        llm=FakeListChatModel(responses=list(replies)),
        metrics=metrics or FakeMetrics(),
        filings=filings or FakeFilings(),
        news=news or FakeNews(),
        tickers=TICKERS,
        names=NAMES,
        gate=RateGate(max_concurrent=4, max_per_minute=10_000),
        started_at=0.0,
        timeout_s=timeout_s,
        clock=clock or (lambda: 0.0),
    )
