"""Checkout routes (Phase 6 and the fix pass): winner checkout, the signed payment webhook, and the
role-based payment view.

The webhook is the only proof of payment (docs/adr/ADR-005). Its body is read as raw bytes and the
signature is checked over those bytes before any database work. A missing secret answers 503, so the
route fails closed instead of accepting unsigned events.
"""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from starlette.concurrency import run_in_threadpool

from app.api.deps import get_container, get_current_user
from app.api.schemas import OrderOut
from app.services.checkout import checkout_winner
from app.services.errors import AuctionNotFound, CheckoutDenied, PaymentFailed
from app.services.payment_view import payment_view
from app.services.webhooks import WebhookRejected, apply_paid_webhook

router = APIRouter(prefix="/api", tags=["checkout"])
SIGNATURE_HEADER = "x-payment-signature"


@router.post("/auctions/{auction_id}/checkout", response_model=OrderOut)
def checkout(
    auction_id: int,
    user_id: str = Depends(get_current_user),
    container: Any = Depends(get_container),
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


@router.post("/webhooks/payments")
async def payment_webhook(request: Request, container: Any = Depends(get_container)) -> dict[str, str]:
    secret = container.settings.payment_webhook_secret
    if not secret:
        raise HTTPException(status_code=503, detail="payment webhook secret is not configured")
    body = await request.body()  # the exact bytes the provider signed
    signature = request.headers.get(SIGNATURE_HEADER)
    try:
        outcome = await run_in_threadpool(
            apply_paid_webhook, container.session_factory, body, signature, secret, container.clock()
        )
    except WebhookRejected as exc:
        raise HTTPException(status_code=400, detail=exc.reason) from exc
    return {"outcome": outcome}  # "paid", "noop" or "duplicate"; all three answer 200


@router.get("/auctions/{auction_id}/payment")
def payment(
    auction_id: int,
    user_id: str = Depends(get_current_user),
    container: Any = Depends(get_container),
) -> dict[str, object]:
    try:
        return payment_view(container.session_factory, auction_id, user_id)
    except AuctionNotFound as exc:
        raise HTTPException(status_code=404, detail="auction not found") from exc
