"""Shared fixtures for the offline issue-intel tests (synthetic repo, no network, no DB)."""

from pathlib import Path

import pytest

from bots.issue_intel.repo_fixture import AcmeRepo, build_acme_repo


@pytest.fixture
def acme_repo(tmp_path: Path) -> AcmeRepo:
    """Fresh synthetic `acme-engine` repo per test: main (with fix), release/2022.3, release/2021.3."""
    return build_acme_repo(tmp_path / "acme-engine")
