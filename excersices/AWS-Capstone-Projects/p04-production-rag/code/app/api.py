"""FastAPI app. Every call needs an X-Tenant-Id header; X-Groups sets the access groups (public if absent).

The tenant and the groups never come from the request body or from the LLM (ADR-003).
"""

from fastapi import Depends, FastAPI, Header, HTTPException

from app.access import parse_groups
from app.answer.service import RagService
from app.ingest.intake import DocumentIntake
from app.schemas import AnswerResult, AskRequest
from app.tenant import check_tenant_id


def require_tenant(x_tenant_id: str | None = Header(default=None)) -> str:
    try:
        return check_tenant_id(x_tenant_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="X-Tenant-Id header is missing or invalid") from exc


def require_groups(x_groups: str | None = Header(default=None)) -> frozenset[str]:
    try:
        return parse_groups(x_groups)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="X-Groups header is invalid") from exc


def create_app(service: RagService, intake: DocumentIntake | None = None) -> FastAPI:
    app = FastAPI(title="Pinecrest Outfitters Q&A (fictional demo store)")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/ask", response_model=AnswerResult)
    def ask(
        body: AskRequest,
        tenant_id: str = Depends(require_tenant),
        groups: frozenset[str] = Depends(require_groups),
    ) -> AnswerResult:
        return service.ask(tenant_id, body.question, top_k=body.top_k, groups=groups)

    if intake is not None:
        from app.api_documents import register_document_routes

        register_document_routes(app, intake)
    return app
