"""Shared pytest fixtures. Everything is offline: no network, no real keys.

Imports happen inside each fixture, so a test file from an early phase collects without later-phase modules.
"""

from __future__ import annotations

import pytest


@pytest.fixture
def settings():
    from tests.fakes import make_settings

    return make_settings()


@pytest.fixture
def style_guide() -> str:
    from tests.fakes import style_guide_text

    return style_guide_text()
