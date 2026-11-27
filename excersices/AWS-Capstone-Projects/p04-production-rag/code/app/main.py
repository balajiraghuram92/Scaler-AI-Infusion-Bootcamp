"""Composition root: builds the real service from environment variables. Never imported by tests.

Run the API:   uvicorn app.main:get_app --factory --app-dir code
Create tables: python -m app.main init-db
Ingest a dir:  python -m app.main ingest pinecrest path/to/markdown_or_html_dir

Jobs are durable (ingest_jobs table), but the queue is in memory, so the worker thread runs in the same process
as the API (ADR-005). On start-up, requeue_unfinished puts the saved jobs back on the queue.
"""

import sys
import threading
import time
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

from app.answer.cache import SemanticCache
from app.answer.service import RagService
from app.api import create_app
from app.config import blob_root, database_url, embed_dim, embed_model_name, load_pricing
from app.core.llminfo import get_embeddings, get_llm
from app.ingest.blobs import LocalBlobStore
from app.ingest.indexer import index_documents
from app.ingest.intake import DocumentIntake
from app.ingest.loader import load_document
from app.ingest.pg_jobs import PgJobStore, apply_job_migration
from app.ingest.queue import JobQueue
from app.ingest.worker import IngestWorker, requeue_unfinished
from app.retrieval.pgvector_schema import create_schema
from app.retrieval.pgvector_store import PgVectorChunkStore
from app.retrieval.reranker import LLMReranker

# Images need an OcrProvider. Without one, the ingest stops with OcrNotConfiguredError instead of skipping them.
SUPPORTED_SUFFIXES = {".md", ".markdown", ".html", ".htm", ".pdf", ".png", ".jpg", ".jpeg"}


def _store_and_embeddings() -> tuple[PgVectorChunkStore, Embeddings, Engine]:
    dim = embed_dim()
    engine = create_engine(database_url())
    store = PgVectorChunkStore(sessionmaker(engine), dim=dim)
    return store, get_embeddings(dim), engine


def build_service_from_env(store: PgVectorChunkStore, embeddings: Embeddings) -> RagService:
    return RagService(
        store=store,
        embeddings=embeddings,
        embedding_model=embed_model_name(),
        reranker=LLMReranker(get_llm(max_tokens=300)),
        llm=get_llm(),
        pricing=load_pricing(),
        cache=SemanticCache(),  # scoped by tenant, groups and index version; threshold 0.92
    )


def _start_worker(worker: IngestWorker) -> None:
    def loop() -> None:
        while True:
            if not worker.run_next():
                time.sleep(0.5)

    threading.Thread(target=loop, name="ingest-worker", daemon=True).start()


def get_app() -> FastAPI:
    store, embeddings, engine = _store_and_embeddings()
    service = build_service_from_env(store, embeddings)
    jobs = PgJobStore(sessionmaker(engine))  # durable: queued jobs survive a restart
    queue = JobQueue(clock=time.monotonic)
    requeue_unfinished(jobs, queue)
    worker = IngestWorker(jobs, queue, store, embeddings, embed_model_name())
    _start_worker(worker)
    intake = DocumentIntake(jobs, queue, LocalBlobStore(blob_root()), store)
    return create_app(service, intake)


def _cli(argv: list[str]) -> None:
    if argv == ["init-db"]:
        _, _, engine = _store_and_embeddings()
        create_schema(engine)
        apply_job_migration(engine)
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
        print(index_documents(store, embeddings, docs, embed_model_name()).model_dump_json())
        return
    sys.exit("usage: python -m app.main init-db | ingest <tenant_id> <folder>")


if __name__ == "__main__":
    _cli(sys.argv[1:])
