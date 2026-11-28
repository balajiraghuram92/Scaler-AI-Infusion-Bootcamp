"""Settings: defaults, environment reading, and the limits that must fail at construction."""

import pytest

from app.core.config import DEFAULT_TOPIC, Settings

ENV_NAMES = ["AGENT_MAX_ROUNDS", "AGENT_TOP_K", "MAX_RPM", "PDF_TOPIC", "ANSWERS_LOG", "DOC_PATH", "DOC_URL"]


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for name in ENV_NAMES:
        monkeypatch.delenv(name, raising=False)


def test_defaults_match_the_design():
    settings = Settings()

    assert (settings.max_rounds, settings.top_k, settings.min_coverage) == (3, 3, 0.6)
    assert settings.max_rpm == 60
    assert settings.pdf_topic == DEFAULT_TOPIC
    assert settings.answers_log == "answers_log.md"


def test_from_env_reads_the_new_names_and_empty_means_default(monkeypatch):
    monkeypatch.setenv("MAX_RPM", "10")
    monkeypatch.setenv("PDF_TOPIC", "  the Transformer paper  ")
    monkeypatch.setenv("AGENT_TOP_K", "")  # empty means unset, so the default applies

    settings = Settings.from_env()

    assert settings.max_rpm == 10
    assert settings.run_deadline_s == 120.0
    assert settings.pdf_topic == "the Transformer paper"
    assert settings.top_k == 3


def test_empty_answers_log_turns_logging_off(monkeypatch):
    monkeypatch.setenv("ANSWERS_LOG", "")

    assert Settings.from_env().answers_log == ""


@pytest.mark.parametrize(
    "kwargs, message",
    [
        ({"max_rounds": 0}, "AGENT_MAX_ROUNDS"),
        ({"max_rounds": 6}, "AGENT_MAX_ROUNDS"),
        ({"max_rpm": 0}, "MAX_RPM"),
        ({"run_deadline_s": 0}, "RUN_DEADLINE_S"),
        ({"pdf_topic": "   "}, "PDF_TOPIC"),
    ],
)
def test_bad_limits_fail_when_constructed(kwargs, message):
    with pytest.raises(ValueError, match=message):
        Settings(**kwargs)
