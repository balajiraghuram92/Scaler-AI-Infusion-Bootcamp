"""GET /metrics: a snapshot of caches, queue, breakers, spend and alerts. Reviewer allow-list only."""

from fastapi import APIRouter, Depends

from app.container import Container
from app.deps import get_container, get_reviewer
from app.metrics import build_snapshot, evaluate

router = APIRouter()


@router.get("/metrics")
async def metrics(
    _reviewer: str = Depends(get_reviewer),
    container: Container = Depends(get_container),
):
    snapshot = build_snapshot(container)
    snapshot["alerts"] = evaluate(snapshot)
    return snapshot
