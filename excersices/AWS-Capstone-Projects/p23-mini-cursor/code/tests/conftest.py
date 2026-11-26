"""Shared pytest fixture: a fresh copy of the fictional workspace for every test."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from helpers import FIXTURE


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    target = tmp_path / "workspace"
    shutil.copytree(FIXTURE, target)
    return target
