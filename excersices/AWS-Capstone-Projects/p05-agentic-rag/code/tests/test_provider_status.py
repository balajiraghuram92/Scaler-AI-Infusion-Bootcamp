"""HTTP 402 and 404 from the provider: 402 fails fast with a clear error, 404 is not retried and returns an empty reply."""
import logging

import pytest

from app.core.provider_errors import ProviderCreditError, is_not_found, is_payment_required, is_rate_limit
from app.graph.prompts import ask
from tests.test_ask import ScriptedLLM


class StatusError(Exception):
    """Carries the status on the SDK attribute, like an SDK exception with status_code."""

    def __init__(self, status_code: int) -> None:
        super().__init__(f"provider said {status_code}")
        self.status_code = status_code


class ResponseStatusError(Exception):
    """Carries the status only on the response, like httpx.HTTPStatusError."""

    def __init__(self, status_code: int) -> None:
        super().__init__("provider said no")
        self.response = type("Response", (), {"status_code": status_code})()


def _no_sleep(_seconds: float) -> None:
    return None


@pytest.mark.parametrize("exc", [StatusError(402), ResponseStatusError(402)])
def test_each_shape_of_402_is_recognised(exc):
    assert is_payment_required(exc)
    assert not is_rate_limit(exc) and not is_not_found(exc)


@pytest.mark.parametrize("exc", [StatusError(404), ResponseStatusError(404)])
def test_each_shape_of_404_is_recognised(exc):
    assert is_not_found(exc)
    assert not is_rate_limit(exc) and not is_payment_required(exc)


def test_a_402_fails_fast_with_a_clear_error_and_no_retry():
    llm = ScriptedLLM([StatusError(402), "never reached"])
    waits: list[float] = []

    with pytest.raises(ProviderCreditError, match="402"):
        ask(llm, "router", "rules", "payload", sleep=waits.append)
    assert llm.calls == 1
    assert waits == []


@pytest.mark.parametrize("exc", [StatusError(404), ResponseStatusError(404)])
def test_a_404_is_not_retried_and_returns_an_empty_reply_with_a_note(exc, caplog):
    llm = ScriptedLLM([exc, "never reached"])
    waits: list[float] = []

    with caplog.at_level(logging.WARNING, logger="app.graph.prompts"):
        reply = ask(llm, "generator", "rules", "payload", sleep=waits.append)

    assert reply == ""
    assert llm.calls == 1
    assert waits == []
    assert "404" in caplog.text and "generator" in caplog.text


def test_a_429_still_retries_and_is_not_mistaken_for_402_or_404():
    llm = ScriptedLLM([StatusError(429), "ok"])
    assert ask(llm, "router", "rules", "payload", sleep=_no_sleep) == "ok"
    assert llm.calls == 2
