"""HTTP routes for auctions, bids and checkout.

Seller and bidder ids come from the X-User-Id header only, never from the body.
Bid reason codes map to HTTP status codes as listed in DESIGN.md section 6.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import get_container, get_current_user
from app.api.schemas import AuctionOut, BidHistoryOut, BidIn, BidOut, CreateAuctionIn, OrderOut
from app.container import Container
from app.db.models import Auction
from app.services.auctions import create_auction, get_auction
from app.services.bidding import list_bids, place_bid
from app.services.checkout import checkout_winner
from app.services.errors import AuctionNotFound, BidRejected, CheckoutDenied, PaymentFailed

router = APIRouter(prefix="/api", tags=["auctions"])

BID_REASON_STATUS = {"not_found": 404, "own_auction": 403}
DEFAULT_BID_REJECTION_STATUS = 409


@router.get("/health")
def health(container: Container = Depends(get_container)) -> dict[str, str]:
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
    container: Container = Depends(get_container),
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
    return _auction_out(_load(container, auction_id))


@router.get("/auctions/{auction_id}", response_model=AuctionOut)
def read(auction_id: int, container: Container = Depends(get_container)) -> AuctionOut:
    return _auction_out(_load(container, auction_id))


@router.post("/auctions/{auction_id}/bids", status_code=201, response_model=BidOut)
def bid(
    auction_id: int,
    body: BidIn,
    user_id: str = Depends(get_current_user),
    container: Container = Depends(get_container),
) -> BidOut:
    try:
        result = place_bid(
            container.session_factory,
            container.tracer,
            auction_id=auction_id,
            bidder_id=user_id,
            amount_minor=body.amount_minor,
            expected_version=body.expected_version,
            clock=container.clock,  # read inside place_bid, after the row lock
        )
    except BidRejected as exc:
        status = BID_REASON_STATUS.get(exc.reason, DEFAULT_BID_REJECTION_STATUS)
        detail: dict[str, object] = {"reason": exc.reason}
        if exc.minimum_minor is not None:
            detail["minimum_minor"] = exc.minimum_minor  # the smallest amount that would be accepted
        raise HTTPException(status_code=status, detail=detail) from exc
    return BidOut(
        auction_id=result.auction_id,
        version=result.version,
        amount_minor=result.amount_minor,
    )


@router.get("/auctions/{auction_id}/bids", response_model=list[BidHistoryOut])
def bid_history(auction_id: int, container: Container = Depends(get_container)) -> list[BidHistoryOut]:
    _load(container, auction_id)  # 404 for an unknown auction
    return [
        BidHistoryOut(bidder_id=bid.bidder_id, amount_minor=bid.amount_minor, created_at=bid.created_at)
        for bid in list_bids(container.session_factory, auction_id)
    ]


@router.post("/auctions/{auction_id}/checkout", response_model=OrderOut)
def checkout(
    auction_id: int,
    user_id: str = Depends(get_current_user),
    container: Container = Depends(get_container),
) -> OrderOut:
    try:
        result = checkout_winner(
            container.session_factory,
            container.provider,
            container.tracer,
            auction_id=auction_id,
            user_id=user_id,
            currency=container.settings.currency,
            now=container.clock(),
        )
    except AuctionNotFound as exc:
        raise HTTPException(status_code=404, detail="auction not found") from exc
    except CheckoutDenied as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except PaymentFailed as exc:
        raise HTTPException(status_code=502, detail="payment provider failed; retry later") from exc
    return OrderOut(
        order_id=result.order_id,
        status=result.status,
        amount_minor=result.amount_minor,
        provider_charge_id=result.provider_charge_id,
        provider_called=result.provider_called,
    )


def _load(container: Container, auction_id: int) -> Auction:
    try:
        return get_auction(container.session_factory, auction_id)
    except AuctionNotFound as exc:
        raise HTTPException(status_code=404, detail="auction not found") from exc


def _auction_out(auction: Auction) -> AuctionOut:
    return AuctionOut.model_validate(auction, from_attributes=True)
