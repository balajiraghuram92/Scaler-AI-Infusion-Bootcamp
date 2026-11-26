"""FastAPI app. POST /ask needs an X-Tenant-Id header. The tenant never comes from the body or the LLM."""

from fastapi import Depends, FastAPI, Header, HTTPException

from app.answer.service import RagService
from app.schemas import AnswerResult, AskRequest
from app.tenant import check_tenant_id


def require_tenant(x_tenant_id: str | None = Header(default=None)) -> str:
    try:
        return check_tenant_id(x_tenant_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="X-Tenant-Id header is missing or invalid") from exc


def create_app(service: RagService) -> FastAPI:
    app = FastAPI(title="Pinecrest Outfitters Q&A (fictional demo store)")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/ask", response_model=AnswerResult)
    def ask(body: AskRequest, tenant_id: str = Depends(require_tenant)) -> AnswerResult:
        return service.ask(tenant_id, body.question, top_k=body.top_k)

    return app
