"""Per-call timeouts (LLM_TIMEOUT_S, TOOL_TIMEOUT_S): defaults, bad values, and that a slow call stops with a clear error.
Offline only: langchain_tavily is replaced by a fake module, and the slow calls wait on an Event that the test releases."""
import sys
import threading
import types

import pytest

from app.config import check_positive_seconds, tool_timeout_s_from_env
from app.core.llminfo import get_llm
from app.fin.live import EdgarClient, FinancialDatasetsClient, TavilyNews
from app.tools.search import ToolTimeoutError, TavilySearchTool, call_with_timeout

AZURE = {
    "AZURE_HAIKU_ENDPOINT": "https://example.test/anthropic",
    "AZURE_API_KEY": "placeholder-key",
    "AZURE_HAIKU_MODEL_NAME": "placeholder-model",
}


@pytest.fixture
def azure_settings(monkeypatch):
    for name, value in AZURE.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("LLM_TIMEOUT_S", raising=False)
    monkeypatch.delenv("TOOL_TIMEOUT_S", raising=False)


@pytest.fixture
def fake_tavily(monkeypatch):
    """Replaces the langchain_tavily module. The class is set per test through FakeTavily.behaviour."""

    class FakeTavily:
        behaviour = None  # callable(query) -> payload dict

        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def invoke(self, params):
            return FakeTavily.behaviour(params["query"])

    module = types.ModuleType("langchain_tavily")
    module.TavilySearch = FakeTavily
    monkeypatch.setitem(sys.modules, "langchain_tavily", module)
    monkeypatch.setenv("TAVILY_API_KEY", "placeholder-key")
    return FakeTavily


def test_llm_timeout_defaults_to_60_and_reaches_the_model(azure_settings):
    model = get_llm()
    assert model.default_request_timeout == 60.0


def test_llm_timeout_is_read_from_env(azure_settings, monkeypatch):
    monkeypatch.setenv("LLM_TIMEOUT_S", "7.5")
    assert get_llm().default_request_timeout == 7.5


@pytest.mark.parametrize("raw", ["0", "-3", "nan", "inf", "soon"])
def test_bad_llm_timeout_fails_fast_and_names_the_variable(azure_settings, monkeypatch, raw):
    monkeypatch.setenv("LLM_TIMEOUT_S", raw)
    with pytest.raises(ValueError, match="LLM_TIMEOUT_S"):
        get_llm()


def test_missing_azure_settings_still_fail_before_the_timeout_is_read(monkeypatch):
    for name in AZURE:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LLM_TIMEOUT_S", "0")
    with pytest.raises(ValueError, match="AZURE_HAIKU_ENDPOINT"):
        get_llm()


def test_tool_timeout_defaults_to_20_and_bad_values_are_refused(monkeypatch):
    monkeypatch.delenv("TOOL_TIMEOUT_S", raising=False)
    assert tool_timeout_s_from_env() == 20.0
    monkeypatch.setenv("TOOL_TIMEOUT_S", "0")
    with pytest.raises(ValueError, match="TOOL_TIMEOUT_S"):
        tool_timeout_s_from_env()
    monkeypatch.setenv("TOOL_TIMEOUT_S", "x")
    with pytest.raises(ValueError, match="TOOL_TIMEOUT_S"):
        tool_timeout_s_from_env()


def test_check_positive_seconds_rejects_zero_negative_and_non_finite():
    assert check_positive_seconds(2, "T") == 2.0
    for bad in (0, -1, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="T must be"):
            check_positive_seconds(bad, "T")


def test_call_with_timeout_returns_a_fast_result_and_passes_errors_through():
    assert call_with_timeout(lambda: 42, 1.0, "fast call") == 42
    with pytest.raises(KeyError):
        call_with_timeout(lambda: {}["missing"], 1.0, "failing call")


def test_call_with_timeout_stops_a_slow_call_with_a_clear_error():
    release = threading.Event()
    try:
        with pytest.raises(ToolTimeoutError, match="TOOL_TIMEOUT_S") as info:
            call_with_timeout(lambda: release.wait(5) and "late", 0.05, "Slow tool")
        assert isinstance(info.value, TimeoutError)
        assert "0.05s" in str(info.value)
    finally:
        release.set()  # let the abandoned helper thread finish


def test_tavily_search_tool_takes_tool_timeout_from_env(fake_tavily, monkeypatch):
    monkeypatch.setenv("TOOL_TIMEOUT_S", "4")
    assert TavilySearchTool().timeout_s == 4.0
    monkeypatch.delenv("TOOL_TIMEOUT_S")
    assert TavilySearchTool().timeout_s == 20.0


def test_tavily_search_returns_hits_within_the_limit(fake_tavily):
    fake_tavily.behaviour = lambda query: {
        "results": [{"url": "https://ledgerbrief.test/a", "content": "Revenue rose 9%.", "published_date": "2026-10-14"}]
    }
    hits = TavilySearchTool().search("example question", max_results=3)
    assert [hit.url for hit in hits] == ["https://ledgerbrief.test/a"]


def test_tavily_search_past_the_limit_raises_instead_of_hanging(fake_tavily, monkeypatch):
    release = threading.Event()
    fake_tavily.behaviour = lambda query: release.wait(5) and {"results": []}
    monkeypatch.setenv("TOOL_TIMEOUT_S", "0.05")
    try:
        with pytest.raises(ToolTimeoutError, match="Tavily search"):
            TavilySearchTool().search("slow question", max_results=3)
    finally:
        release.set()


def test_tavily_news_past_the_limit_raises(fake_tavily, monkeypatch):
    release = threading.Event()
    fake_tavily.behaviour = lambda query: release.wait(5) and {"results": []}
    monkeypatch.setenv("TOOL_TIMEOUT_S", "0.05")
    try:
        with pytest.raises(ToolTimeoutError, match="Tavily news search"):
            TavilyNews().search_news("slow news")
    finally:
        release.set()


def test_tavily_news_takes_tool_timeout_from_env(fake_tavily, monkeypatch):
    monkeypatch.setenv("TOOL_TIMEOUT_S", "9")
    assert TavilyNews().timeout_s == 9.0
    assert TavilyNews(timeout_s=2.5).timeout_s == 2.5
    with pytest.raises(ValueError, match="timeout_s"):
        TavilyNews(timeout_s=0)


def test_finance_http_clients_use_tool_timeout(monkeypatch):
    monkeypatch.setenv("FINANCIAL_DATASETS_API_KEY", "placeholder-key")
    monkeypatch.setenv("SEC_EDGAR_EMAIL", "analyst@example.test")
    monkeypatch.setenv("TOOL_TIMEOUT_S", "6")
    fd = FinancialDatasetsClient()
    edgar = EdgarClient()
    assert fd.timeout_s == 6.0
    assert fd._http.timeout.read == 6.0
    assert edgar._http.timeout.read == 6.0


def test_finance_http_clients_refuse_a_bad_timeout(monkeypatch):
    monkeypatch.setenv("FINANCIAL_DATASETS_API_KEY", "placeholder-key")
    monkeypatch.setenv("SEC_EDGAR_EMAIL", "analyst@example.test")
    with pytest.raises(ValueError, match="timeout_s"):
        FinancialDatasetsClient(timeout_s=0)
    with pytest.raises(ValueError, match="timeout_s"):
        EdgarClient(timeout_s=-1)
    monkeypatch.setenv("TOOL_TIMEOUT_S", "abc")
    with pytest.raises(ValueError, match="TOOL_TIMEOUT_S"):
        EdgarClient()
