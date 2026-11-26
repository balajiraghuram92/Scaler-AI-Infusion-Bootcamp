"""HTTP routes for auctions, bids and checkout.

Seller and bidder ids come from the X-User-Id header only, never from the body.
Bid reason codes map to HTTP status codes as listed in DESIGN.md section 6.
"""

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_container, get_current_user
from app.api.schemas import AuctionOut, BidIn, BidOut, CreateAuctionIn, OrderOut
from app.container import Container
from app.db.models import Auction
from app.services.auctions import create_auction, get_auction
from app.services.bidding import place_bid
from app.services.checkout import checkout_winner
from app.services.errors import AuctionNotFound, BidRejected, CheckoutDenied, PaymentFailed

router = APIRouter(prefix="/api", tags=["auctions"])

BID_REASON_STATUS = {"not_found": 404, "own_auction": 403}
DEFAULT_BID_REJECTION_STATUS = 409


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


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
            now=container.clock(),
        )
    except BidRejected as exc:
        status = BID_REASON_STATUS.get(exc.reason, DEFAULT_BID_REJECTION_STATUS)
        raise HTTPException(status_code=status, detail={"reason": exc.reason}) from exc
    return BidOut(
        auction_id=result.auction_id,
        version=result.version,
        amount_minor=result.amount_minor,
    )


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
