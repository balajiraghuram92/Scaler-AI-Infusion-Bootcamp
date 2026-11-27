"""Wire the docs tutor together once, for the API (site_api.py) and the terminal client (ask.py).

build_site_state takes its parts as arguments, so tests pass fakes. load_site_from_env reads
the environment and fails fast: a missing variable raises ValueError that names it, never a value.
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy import create_engine

from app.agent.agent import build_agent
from app.agent.tools import make_tools
from app.core.llminfo import get_embeddings, get_llm
from app.docs_config import CHAT_MAX_TOKENS, DOCUMENTS_FILE, EMBED_DIM, KB_DIR, SOURCES
from app.pipeline.corpus import count_pages
from app.search.pg_docs import PgDocIndex
from app.search.retrieve import DocRetriever

MODEL_LABEL = "Claude Haiku on Azure AI Foundry"  # shown in /api/tools; no deployment name


@dataclass
class SiteState:
    agent: object
    model_name: str
    tools: list
    pages: dict[str, int]
    sources: dict = field(default_factory=lambda: SOURCES)


def build_site_state(
    model,
    index,
    embedder,
    kb_root: Path = KB_DIR,
    pages: dict[str, int] | None = None,
    model_name: str = "",
) -> SiteState:
    """One retriever (BM25 over every chunk, plus the vector index) and one agent."""
    retriever = DocRetriever(index, embedder)
    return SiteState(
        agent=build_agent(model, retriever, kb_root),
        model_name=model_name,
        tools=make_tools(retriever, kb_root),
        pages=pages if pages is not None else count_pages(DOCUMENTS_FILE),
    )


def load_site_from_env(env: Mapping[str, str] | None = None) -> SiteState:
    """Production wiring: Azure chat and embeddings, pgvector index, the KB on disk."""
    source = os.environ if env is None else env
    database_url = (source.get("DATABASE_URL") or "").strip()
    if not database_url:
        raise ValueError("DATABASE_URL is missing: set it in .env")
    embedder = get_embeddings(EMBED_DIM)
    index = PgDocIndex(create_engine(database_url), EMBED_DIM)
    index.ensure_schema()
    model = get_llm(max_tokens=CHAT_MAX_TOKENS)
    return build_site_state(model, index, embedder, model_name=MODEL_LABEL)
