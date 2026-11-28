"""Phase 1 HTTP routes: health, create an auction, read an auction.

Seller ids come from the X-User-Id header only, never from the body. This module imports only Phase 0-1
code and the request dependencies, so tests/test_api_phase1.py runs it with nothing later. The bid and
checkout routes live in bid_routes.py and checkout_routes.py (see docs/PHASES.md build-order note).
"""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import get_container, get_current_user
from app.api.schemas import AuctionOut, CreateAuctionIn
from app.db.models import Auction
from app.services.auctions import create_auction, get_auction
from app.services.errors import AuctionNotFound

router = APIRouter(prefix="/api", tags=["auctions"])


@router.get("/health")
def health(container: Any = Depends(get_container)) -> dict[str, str]:
    """SELECT 1 through the pool. A database that is down answers 503, so a load balancer stops routing."""
    try:
        with container.session_factory() as session:
            session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail={"status": "down", "db": "down"}) from exc
    return {"status": "ok", "db": "ok"}


@router.post("/auctions", status_code=201, response_model=AuctionOut)
def create(
    body: CreateAuctionIn,
    user_id: str = Depends(get_current_user),
    container: Any = Depends(get_container),
) -> AuctionOut:
    increment = body.increment_minor or container.settings.min_bid_increment_minor
    try:
        auction_id = create_auction(
            container.session_factory,
            seller_id=user_id,
            title=body.title,
            starting_price_minor=body.starting_price_minor,
            increment_minor=increment,
            ends_at=body.ends_at,
            now=container.clock(),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    container.scheduler.schedule_close(auction_id, body.ends_at)
    return _auction_out(load_or_404(container, auction_id))


@router.get("/auctions/{auction_id}", response_model=AuctionOut)
def read(auction_id: int, container: Any = Depends(get_container)) -> AuctionOut:
    return _auction_out(load_or_404(container, auction_id))


def load_or_404(container: Any, auction_id: int) -> Auction:
    try:
        return get_auction(container.session_factory, auction_id)
    except AuctionNotFound as exc:
        raise HTTPException(status_code=404, detail="auction not found") from exc


def _auction_out(auction: Auction) -> AuctionOut:
    return AuctionOut.model_validate(auction, from_attributes=True)
