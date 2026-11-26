"""Shared pytest fixtures. Everything is offline: no network, no real keys."""

from __future__ import annotations

import pytest

from tests.fakes import make_settings, style_guide_text


@pytest.fixture
def settings():
    return make_settings()


@pytest.fixture
def style_guide() -> str:
    return style_guide_text()
