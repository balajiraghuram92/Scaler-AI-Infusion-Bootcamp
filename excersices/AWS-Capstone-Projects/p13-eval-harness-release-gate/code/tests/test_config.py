"""Scaffold checks: fail-fast config, the tracer stub, and the offline network block.
The tracer import sits inside its test, so this file collects in Phase 0 (the tracer arrives in Phase 7)."""
import socket

import pytest

from app.core.llminfo import get_llm


def test_get_llm_fails_fast_without_env(monkeypatch):
    for name in ("AZURE_HAIKU_ENDPOINT", "AZURE_API_KEY", "AZURE_HAIKU_MODEL_NAME"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValueError, match="AZURE_HAIKU_ENDPOINT"):
        get_llm()


def test_app_insights_tracer_needs_connection_string():
    from app.observability.tracer import AppInsightsTracer  # Phase 7 module

    with pytest.raises(ValueError, match="APPLICATIONINSIGHTS_CONNECTION_STRING"):
        AppInsightsTracer("   ")


def test_app_insights_stub_records_spans_and_refuses_export():
    from app.observability.tracer import AppInsightsTracer  # Phase 7 module

    tracer = AppInsightsTracer("test-only-connection-string")
    with tracer.start_span("kyc.case", {"case_ref": "case_0123456789"}):
        pass
    assert tracer.spans == [{"name": "kyc.case", "attributes": {"case_ref": "case_0123456789"}}]
    with pytest.raises(NotImplementedError):
        tracer.export()


def test_network_is_blocked_offline():
    with pytest.raises(RuntimeError, match="blocked"):
        socket.create_connection(("127.0.0.1", 9), timeout=1)
