"""FastAPI router for doc-rag: shared SSE chat/resume + POST /admin/ingest."""

from typing import Any

from fastapi import Body, Depends, Request
from pydantic import BaseModel

from bots.doc_rag.ingest import DATA_DIR, index_documents, load_directory
from bots.doc_rag.pgvector_store import EMBED_DIM, PgVectorChunkStore, create_schema
from bots.doc_rag.reranker import LLMReranker
from bots.doc_rag.service import RagService, SemanticCache
from core.bot_router import build_bot_router
from core.llminfo import get_embeddings, get_llm
from core.users import SessionLocal, User, engine, require_admin


class IngestRequest(BaseModel):
    tenant_id: str | None = None


def _embedding_model_name() -> str:
    from core import llminfo

    return llminfo.deployment or "azure-openai-embed"


def build_live_doc_rag_service() -> tuple[PgVectorChunkStore, RagService]:
    create_schema(engine)
    store = PgVectorChunkStore(SessionLocal, dim=EMBED_DIM)
    embeddings = get_embeddings(dimensions=EMBED_DIM)
    llm = get_llm(max_tokens=700)
    reranker = LLMReranker(get_llm(max_tokens=200))
    service = RagService(
        store=store,
        embeddings=embeddings,
        embedding_model=_embedding_model_name(),
        reranker=reranker,
        llm=llm,
        cache=SemanticCache(),
    )
    return store, service


def _get_doc_rag_graph(request: Request) -> Any:
    existing = getattr(request.app.state, "doc_rag_graph", None)
    if existing is not None:
        return existing

    from bots.doc_rag.graph import build_doc_rag_graph

    _, service = build_live_doc_rag_service()
    graph = build_doc_rag_graph(service)
    request.app.state.doc_rag_graph = graph
    return graph


router = build_bot_router(_get_doc_rag_graph)


@router.post("/admin/ingest", dependencies=[Depends(require_admin)])
def admin_ingest(
    request: Request,
    payload: IngestRequest | None = Body(default=None),
) -> dict[str, Any]:
    """Ingest bundled policy documents into PgVectorChunkStore for the target tenant(s)."""
    store = getattr(request.app.state, "doc_rag_store", None)
    embeddings = getattr(request.app.state, "doc_rag_embeddings", None)
    if store is None:
        create_schema(engine)
        store = PgVectorChunkStore(SessionLocal, dim=EMBED_DIM)
    if embeddings is None:
        embeddings = get_embeddings(dimensions=EMBED_DIM)

    tenant_ids: list[str]
    if payload and payload.tenant_id:
        tenant_ids = [payload.tenant_id]
    else:
        with SessionLocal() as db:
            users = db.query(User).all()
            tenant_ids = [str(u.user_id).lower() for u in users] or ["default"]

    model_name = _embedding_model_name()
    total_chunks = 0
    total_docs = 0
    for tid in tenant_ids:
        docs = load_directory(DATA_DIR, tenant_id=tid)
        report = index_documents(store, embeddings, docs, model_name)
        total_chunks += report.chunks
        total_docs += report.docs

    return {
        "status": "ok",
        "indexed": total_chunks,
        "docs": total_docs,
        "tenants": len(tenant_ids),
        "batches": len(tenant_ids),
    }
