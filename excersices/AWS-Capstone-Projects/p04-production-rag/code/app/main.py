"""Composition root: builds the real service from environment variables. Never imported by tests.

Run the API:   uvicorn app.main:get_app --factory --app-dir code
Create tables: python -m app.main init-db
Ingest a dir:  python -m app.main ingest pinecrest path/to/markdown_or_html_dir
"""

import sys
from pathlib import Path

from dotenv import load_dotenv

# Read code/.env before the app modules are imported: pgvector_store.py reads RAG_EMBED_DIM at import
# time, so a value set only in .env would otherwise be missed. The path is fixed, so no parent .env is
# picked up. Values are never printed.
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from fastapi import FastAPI
from langchain_core.embeddings import Embeddings
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import sessionmaker

from app.answer.service import RagService
from app.api import create_app
from app.config import database_url, embed_dim, load_pricing
from app.core.llminfo import get_embeddings, get_llm
from app.ingest.indexer import index_documents
from app.ingest.loader import load_document
from app.retrieval.pgvector_store import PgVectorChunkStore, create_schema
from app.retrieval.reranker import LLMReranker

# Images need an OcrProvider. Without one, the ingest stops with OcrNotConfiguredError instead of skipping them.
SUPPORTED_SUFFIXES = {".md", ".markdown", ".html", ".htm", ".pdf", ".png", ".jpg", ".jpeg"}


def _store_and_embeddings() -> tuple[PgVectorChunkStore, Embeddings, Engine]:
    dim = embed_dim()
    engine = create_engine(database_url())
    store = PgVectorChunkStore(sessionmaker(engine), dim=dim)
    return store, get_embeddings(dim), engine


def build_service_from_env() -> RagService:
    store, embeddings, _ = _store_and_embeddings()
    return RagService(
        store=store,
        embeddings=embeddings,
        reranker=LLMReranker(get_llm(max_tokens=300)),
        llm=get_llm(),
        pricing=load_pricing(),
    )


def get_app() -> FastAPI:
    return create_app(build_service_from_env())


def _cli(argv: list[str]) -> None:
    if argv == ["init-db"]:
        _, _, engine = _store_and_embeddings()
        create_schema(engine)
        print("schema ready")
        return
    if len(argv) == 3 and argv[0] == "ingest":
        tenant_id, folder = argv[1], Path(argv[2])
        store, embeddings, _ = _store_and_embeddings()
        docs = [
            load_document(path, tenant_id)
            for path in sorted(folder.iterdir())
            if path.suffix.lower() in SUPPORTED_SUFFIXES
        ]
        print(index_documents(store, embeddings, docs).model_dump_json())
        return
    sys.exit("usage: python -m app.main init-db | ingest <tenant_id> <folder>")


if __name__ == "__main__":
    _cli(sys.argv[1:])
