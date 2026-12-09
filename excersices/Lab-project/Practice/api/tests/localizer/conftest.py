"""Offline fixtures for the localizer foundation: synthetic catalog, glossary and a source-string factory."""

from collections.abc import Callable

import pytest

from bots.localizer.models import Glossary, SourceString, load_catalog, load_glossary


@pytest.fixture(scope="session")
def catalog() -> list[SourceString]:
    """The 40-string synthetic en-US catalog."""
    return load_catalog()


@pytest.fixture(scope="session")
def by_key(catalog: list[SourceString]) -> dict[str, SourceString]:
    """Catalog indexed by key."""
    return {source.key: source for source in catalog}


@pytest.fixture(scope="session")
def glossary() -> Glossary:
    """Synthetic glossary (do-not-translate: ClientOrg, Turbo Boost)."""
    return load_glossary()


@pytest.fixture
def make_source() -> Callable[..., SourceString]:
    """Factory for ad-hoc source strings in tests."""

    def _make(text: str, max_len: int | None = None, key: str = "test.key") -> SourceString:
        return SourceString(key=key, text=text, max_len=max_len)

    return _make
