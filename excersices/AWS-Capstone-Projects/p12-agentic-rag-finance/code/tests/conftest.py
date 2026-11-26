"""Shared fixtures: the fictional policy corpus, the question, a hybrid retriever, and the scripted model."""

from pathlib import Path

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

from app.ingest.loader import load_policies, load_question
from app.retrieval.build import build_retriever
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
    # DeterministicFakeEmbedding is for plumbing only; its vectors carry no meaning.
    return build_retriever(docs, DeterministicFakeEmbedding(size=32))


@pytest.fixture
def model():
    return ScriptedChatModel(responses=dict(DEFAULT_RESPONSES))


@pytest.fixture
def web():
    return FakeWebSearch()
