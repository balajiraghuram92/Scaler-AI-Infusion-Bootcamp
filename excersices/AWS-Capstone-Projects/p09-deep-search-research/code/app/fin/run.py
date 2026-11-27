"""Entry point for the finance track: python -m app.fin.run "question". Builds the live clients from .env and runs deep_search.
OUT OF SCOPE FOR THE OFFLINE REFERENCE (DESIGN section 0, rows 21 to 23): reference code, never run.
Needs FINANCIAL_DATASETS_API_KEY, SEC_EDGAR_EMAIL, TAVILY_API_KEY and the Azure settings.
The finance track applies the wall-clock limit (RESEARCH_TIMEOUT_S) only; see DESIGN section 14.6."""
import sys
import time

from app.config import budget_from_env
from app.core.llminfo import get_llm
from app.fin.execute import ExecContext
from app.fin.live import EdgarClient, FinancialDatasetsClient, TavilyNews
from app.fin.orchestrate import deep_search
from app.fin.ratelimit import RateGate

FINANCE_TICKERS = ["NVDA", "AMD", "INTC"]
FINANCE_NAMES = {"NVDA": "NVIDIA", "AMD": "AMD", "INTC": "INTEL"}


def build_live_context() -> ExecContext:
    """Live clients and the wall-clock limit. Fails fast on the first missing key, before any call."""
    budget = budget_from_env()
    news = TavilyNews()
    return ExecContext(
        llm=get_llm(max_tokens=1200, temperature=0.0),
        metrics=FinancialDatasetsClient(),
        filings=EdgarClient(),
        news=news.search_news,
        tickers=FINANCE_TICKERS,
        names=FINANCE_NAMES,
        gate=RateGate(max_concurrent=4, max_per_minute=60),
        started_at=time.monotonic(),
        timeout_s=budget.timeout_s,
        clock=time.monotonic,
    )


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print('usage: python -m app.fin.run "your research question"', file=sys.stderr)
        return 2
    result = deep_search(" ".join(argv[1:]), FINANCE_TICKERS, build_live_context())
    print(result.memo)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
