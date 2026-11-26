"""Shared fixtures. Every company, domain and figure is fictional and lives in tests/fixtures/."""
import json
from datetime import date
from pathlib import Path

import pytest

from app.schemas import SearchHit

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture
def question() -> str:
    return _load("search_results.json")["question"]


@pytest.fixture
def raw_results() -> list[dict]:
    return _load("search_results.json")["results"]


@pytest.fixture
def search_hits(raw_results: list[dict]) -> list[SearchHit]:
    return [
        SearchHit(
            url=row["url"],
            title=row["title"],
            text=row["text"],
            published=date.fromisoformat(row["date"]) if row["date"] else None,
        )
        for row in raw_results
    ]


@pytest.fixture
def scripted() -> dict:
    return _load("llm_replies.json")
