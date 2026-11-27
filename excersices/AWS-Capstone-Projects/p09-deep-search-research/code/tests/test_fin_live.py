"""Live finance clients: only the fail-fast checks run offline. The HTTP calls are reference code, not run (needs keys)."""
import pytest

from app.fin.live import EdgarClient, FinancialDatasetsClient, TavilyNews


def test_financial_datasets_client_fails_fast_without_its_key(monkeypatch):
    monkeypatch.delenv("FINANCIAL_DATASETS_API_KEY", raising=False)
    with pytest.raises(ValueError, match="FINANCIAL_DATASETS_API_KEY"):
        FinancialDatasetsClient()


def test_tavily_news_fails_fast_without_its_key(monkeypatch):
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    with pytest.raises(ValueError, match="TAVILY_API_KEY"):
        TavilyNews()


def test_edgar_client_fails_fast_without_a_contact_email(monkeypatch):
    monkeypatch.delenv("SEC_EDGAR_EMAIL", raising=False)
    with pytest.raises(ValueError, match="SEC_EDGAR_EMAIL"):
        EdgarClient()
