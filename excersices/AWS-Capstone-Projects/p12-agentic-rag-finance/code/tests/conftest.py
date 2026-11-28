"""Shared fixtures: the fictional policy corpus, the question, a hybrid retriever, and the scripted model.
Imports of later-phase modules happen inside the fixtures, so a Phase 0 test collects before Phase 1 exists."""

from pathlib import Path

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

from app.ingest.loader import load_policies, load_question
from tests.fakes import DEFAULT_RESPONSES, FakeWebSearch, ScriptedChatModel

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def docs():
    return load_policies(FIXTURES / "policies")


@pytest.fixture
def case():
    return load_question(FIXTURES / "question.json")


@pytest.fixture
def retriever(docs):
    from app.retrieval.build import build_retriever  # Phase 1 module, imported here on purpose

    # DeterministicFakeEmbedding is for plumbing only; its vectors carry no meaning.
    return build_retriever(docs, DeterministicFakeEmbedding(size=32))


@pytest.fixture
def model():
    return ScriptedChatModel(responses=dict(DEFAULT_RESPONSES))


@pytest.fixture
def web():
    return FakeWebSearch()


@pytest.fixture
def acme_docs():
    """The site's fictional Acme corpus: 10-K excerpt, Q3 call transcript and the bank's risk policy."""
    return load_policies(FIXTURES / "acme")


@pytest.fixture
def acme_case():
    return load_question(FIXTURES / "acme" / "question.json")
