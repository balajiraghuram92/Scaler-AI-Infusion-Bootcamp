"""Bid routes: place a bid and read the bid history (Phase 2, with the Phase 3 outbox row).

Reason codes map to HTTP status codes as listed in DESIGN.md section 6. The bidder comes from the
X-User-Id header only. A rejected bid is a 4xx business outcome, never a 500.
"""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_container, get_current_user
from app.api.routes import load_or_404
from app.api.schemas import BidHistoryOut, BidIn, BidOut
from app.services.bid_events import place_bid_with_outbox
from app.services.bidding import list_bids
from app.services.errors import BidRejected

router = APIRouter(prefix="/api", tags=["bids"])

BID_REASON_STATUS = {"not_found": 404, "own_auction": 403}
DEFAULT_BID_REJECTION_STATUS = 409


@router.post("/auctions/{auction_id}/bids", status_code=201, response_model=BidOut)
def bid(
    auction_id: int,
    body: BidIn,
    user_id: str = Depends(get_current_user),
    container: Any = Depends(get_container),
) -> BidOut:
    try:
        result = place_bid_with_outbox(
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
    return BidOut(auction_id=result.auction_id, version=result.version, amount_minor=result.amount_minor)


@router.get("/auctions/{auction_id}/bids", response_model=list[BidHistoryOut])
def bid_history(auction_id: int, container: Any = Depends(get_container)) -> list[BidHistoryOut]:
    load_or_404(container, auction_id)  # 404 for an unknown auction
    return [
        BidHistoryOut(bidder_id=bid.bidder_id, amount_minor=bid.amount_minor, created_at=bid.created_at)
        for bid in list_bids(container.session_factory, auction_id)
    ]
