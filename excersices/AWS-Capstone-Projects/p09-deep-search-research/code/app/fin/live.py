"""Live clients for the finance tools: thin HTTP wrappers around the offline parsers in data.py.
OUT OF SCOPE FOR THE OFFLINE REFERENCE (DESIGN section 0, rows 21 to 23): these calls need keys and the network.
Reference code, never run. Only the parsing in data.py and the fail-fast checks here are tested offline.
Non-LLM REST calls may use httpx (AGENTS.md). Every model call still goes through get_llm."""
import os
import re

import httpx

from app.config import check_positive_seconds, tool_timeout_s_from_env
from app.fin.data import edgar_user_agent, format_news, parse_metrics, trim_risk_section
from app.fin.models import CompanyMetrics
from app.tools.search import call_with_timeout

TRUSTED_DOMAINS = ["reuters.com", "bloomberg.com", "wsj.com", "cnbc.com", "seekingalpha.com", "ft.com"]
FD_BASE_URL = "https://api.financialdatasets.ai"
EDGAR_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
EDGAR_SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
EDGAR_DOCUMENT_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/{document}"


def _required_env(name: str) -> str:
    value = (os.getenv(name) or "").strip()
    if not value:
        raise ValueError(f"{name} is missing: set it in .env (see .env.example).")
    return value


def _timeout_s(explicit: float | None) -> float:
    """Explicit value wins; otherwise TOOL_TIMEOUT_S (default 20). Both must be above zero."""
    if explicit is None:
        return tool_timeout_s_from_env()
    return check_positive_seconds(explicit, "timeout_s")


class FinancialDatasetsClient:
    """Structured metrics: two calls per company (income statements, price snapshot).
    Each HTTP request has a timeout of TOOL_TIMEOUT_S seconds (httpx: per connect, read, write and pool step)."""

    def __init__(self, api_key: str | None = None, timeout_s: float | None = None) -> None:
        key = api_key or _required_env("FINANCIAL_DATASETS_API_KEY")
        self.timeout_s = _timeout_s(timeout_s)
        self._http = httpx.Client(base_url=FD_BASE_URL, headers={"X-API-KEY": key}, timeout=self.timeout_s)

    def get_metrics(self, ticker: str) -> CompanyMetrics:
        income = self._http.get(
            "/financials/income-statements", params={"ticker": ticker, "period": "annual", "limit": 2}
        )
        snapshot = self._http.get("/prices/snapshot", params={"ticker": ticker})
        income.raise_for_status()  # 401, 404, 429 and 500 become errors, which the wave records as FAILED
        snapshot.raise_for_status()
        return parse_metrics(ticker, income.json(), snapshot.json())


class EdgarClient:
    """Risk factors from the latest 10-K. EDGAR asks for a contact email in the User-Agent and about 10 requests a second."""

    def __init__(self, email: str | None = None, timeout_s: float | None = None) -> None:
        agent = edgar_user_agent(email or os.getenv("SEC_EDGAR_EMAIL"))
        self.timeout_s = _timeout_s(timeout_s)  # each request (tickers, submissions, filing) gets this limit
        self._http = httpx.Client(headers={"User-Agent": agent}, timeout=self.timeout_s)

    def get_risk_factors(self, ticker: str) -> str:
        companies = self._http.get(EDGAR_TICKERS_URL).json()
        cik = next((int(row["cik_str"]) for row in companies.values() if row["ticker"].upper() == ticker.upper()), None)
        if cik is None:
            raise ValueError(f"no SEC CIK for {ticker}")
        recent = self._http.get(EDGAR_SUBMISSIONS_URL.format(cik=cik)).json()["filings"]["recent"]
        index = next((i for i, form in enumerate(recent["form"]) if form == "10-K"), None)
        if index is None:
            raise ValueError(f"no 10-K found for {ticker}")
        url = EDGAR_DOCUMENT_URL.format(
            cik=cik,
            accession=recent["accessionNumber"][index].replace("-", ""),
            document=recent["primaryDocument"][index],
        )
        html = self._http.get(url).text
        return trim_risk_section(re.sub(r"<[^>]+>", " ", html))


class TavilyNews:
    """News from trusted publishers only. Calls the search through langchain-tavily."""

    def __init__(self, api_key: str | None = None, timeout_s: float | None = None) -> None:
        if not (api_key or os.getenv("TAVILY_API_KEY") or "").strip():  # fail fast, as in tools/search.py
            raise ValueError("TAVILY_API_KEY is missing: set it in .env (see .env.example).")
        self.timeout_s = _timeout_s(timeout_s)
        from langchain_tavily import TavilySearch  # lazy import: offline tests never need the package

        self._tool = TavilySearch(max_results=5, topic="news", include_domains=TRUSTED_DOMAINS)

    def search_news(self, query: str) -> str:
        payload = call_with_timeout(lambda: self._tool.invoke({"query": query}), self.timeout_s, "Tavily news search")
        return format_news(payload)
