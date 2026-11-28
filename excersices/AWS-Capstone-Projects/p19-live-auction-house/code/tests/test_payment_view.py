"""Role-based payment view: the winner sees status and amount, the seller sees only the status,
anyone else sees nothing (site Part 7: least information to each role)."""

from __future__ import annotations

from datetime import timedelta

from app.services.bidding import place_bid
from app.services.closing import close_auction
from app.services.orders import mark_order_paid, reserve_order
from app.services.payment_view import payment_view

SELLER = "seller-fictional-ada"  # make_auction's default seller
MEERA = "bidder-fictional-meera"
KOFI = "bidder-fictional-kofi"


def _closed_auction(session_factory, tracer, make_auction, now) -> int:
    auction_id = make_auction(duration_minutes=60)
    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
              amount_minor=110_000, expected_version=0, clock=lambda: now)
    close_auction(session_factory, tracer, auction_id, now + timedelta(minutes=61))
    return auction_id


def test_winner_sees_status_amount_and_can_pay(session_factory, tracer, make_auction, now):
    auction_id = _closed_auction(session_factory, tracer, make_auction, now)
    assert payment_view(session_factory, auction_id, MEERA) == {
        "role": "winner", "status": "not_started", "amount_minor": 110_000, "can_pay": True,
    }

    order = reserve_order(session_factory, auction_id, MEERA, "INR", now)
    assert payment_view(session_factory, auction_id, MEERA)["status"] == "pending"

    mark_order_paid(session_factory, order.order_id, "ch_fake_1", now)
    assert payment_view(session_factory, auction_id, MEERA) == {
        "role": "winner", "status": "paid", "amount_minor": 110_000, "can_pay": False,
    }


def test_seller_sees_only_the_status_never_the_amount(session_factory, tracer, make_auction, now):
    auction_id = _closed_auction(session_factory, tracer, make_auction, now)
    assert payment_view(session_factory, auction_id, SELLER) == {
        "role": "seller", "status": "awaiting_payment",
    }

    order = reserve_order(session_factory, auction_id, MEERA, "INR", now)
    mark_order_paid(session_factory, order.order_id, "ch_fake_1", now)
    assert payment_view(session_factory, auction_id, SELLER) == {"role": "seller", "status": "paid"}


def test_other_users_see_nothing(session_factory, tracer, make_auction, now):
    auction_id = _closed_auction(session_factory, tracer, make_auction, now)
    assert payment_view(session_factory, auction_id, KOFI) == {"role": "none"}
