import hmac
import os
from pathlib import Path
import secrets
import sys
from typing import Any
import uuid

API_DIR = Path(__file__).resolve().parents[1]
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from dotenv import load_dotenv

load_dotenv(override=True)

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from bots.trip_buddy.store import (
    Booking,
    Cost,
    Stay,
    computer_payload_hash,
    save_booking,
)
from bots.trip_buddy.tools import compute_trip_cost
from core.users import SessionLocal

app = FastAPI(title="Trip Buddy Booking Agent (A2A)", version="1.0.0")


class BookingTaskRequest(BaseModel):
    task_id: str = Field(min_length=1, max_length=128)
    user_id: uuid.UUID
    payload: dict[str, Any]


def require_agent_auth(
    x_agent_secret: str | None = Header(default=None),
) -> None:
    """Authenticate caller service via shared secret (swap to Azure Managed Identity in Phase 6c)."""
    expected = (os.getenv("BOOKING_AGENT_SECRET") or "").strip()
    if not expected:
        raise HTTPException(status_code=503, detail="BOOKING_AGENT_SECRET is not configured")
    if not x_agent_secret or not secrets.compare_digest(x_agent_secret, expected):
        raise HTTPException(status_code=403, detail="Invalid agent credentials")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "booking-agent"}


@app.get("/.well-known/agent.json")
@app.get("/.well-known/agent-card.json")
def agent_card() -> dict[str, Any]:
    """A2A Agent Card for service discovery."""
    base_url = os.getenv("BOOKING_AGENT_PUBLIC_URL", "http://127.0.0.1:8001").rstrip("/")
    return {
        "name": "Trip Buddy Booking Agent",
        "description": (
            "Verifies approved trip payloads (SHA-256 payload_hash + live Postgres stay/cost "
            "integrity) and persists idempotent confirmed bookings."
        ),
        "url": base_url,
        "version": "1.0.0",
        "capabilities": {
            "streaming": False,
            "idempotentTasks": True,
        },
        "authentication": {
            "schemes": ["apiKey"],
            "header": "X-Agent-Secret",
        },
        "skills": [
            {
                "id": "confirm_booking",
                "name": "Confirm Approved Trip Booking",
                "description": "Validates payload_hash & DB price, then creates or replays a confirmed booking.",
                "inputModes": ["application/json"],
                "outputModes": ["application/json"],
            }
        ],
    }


@app.post("/tasks/send", dependencies=[Depends(require_agent_auth)])
def send_task(
    req: BookingTaskRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> dict[str, Any]:
    payload = req.payload
    provided_hash = str(payload.get("payload_hash") or "")
    expected_hash = computer_payload_hash(payload)

    # 1. Cryptographic payload integrity check
    if not provided_hash or not hmac.compare_digest(provided_hash, expected_hash):
        raise HTTPException(status_code=400, detail="Invalid or missing payload_hash")
    if idempotency_key and not hmac.compare_digest(idempotency_key, expected_hash):
        raise HTTPException(status_code=400, detail="Idempotency-Key does not match payload_hash")

    try:
        place_id = str(payload["place_id"]).strip().upper()
        stay_id = int(payload["stay_id"])
        nights = int(payload["nights"])
        people = int(payload["people"])
        claimed_total = int(payload["total_per_person"])
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=f"Malformed booking payload: {exc}") from exc

    # 2. Independent zero-trust price/stay verification + idempotency check in PostgreSQL
    with SessionLocal() as db:
        stay = db.get(Stay, stay_id)
        cost = db.get(Cost, place_id)
        if stay is None or stay.place_id != place_id or cost is None:
            raise HTTPException(status_code=409, detail="Stay or destination cost no longer valid")

        calc = compute_trip_cost.func(
            travel_cost_per_person=cost.travel_cost_per_person,
            room_price_per_night=stay.room_price_per_night,
            daily_spend_per_person=cost.daily_spend_per_person,
            people=people,
            nights=nights,
        )
        if calc["total_per_person"] != claimed_total:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Price mismatch: claimed ₹{claimed_total}, "
                    f"verified DB price is ₹{calc['total_per_person']}"
                ),
            )

        # 3. Idempotent replay check (prevents duplicate rows on network retries / double-clicks)
        existing = db.scalars(
            select(Booking).where(
                Booking.user_id == req.user_id,
                Booking.payload_hash == expected_hash,
            )
        ).first()
        if existing is not None:
            return {
                "task_id": req.task_id,
                "status": "completed",
                "confirmation_code": f"TB-{str(existing.booking_id)[:8].upper()}",
                "payload_hash": expected_hash,
                "idempotent_replay": True,
            }

    # 4. Persist confirmed booking
    code = save_booking(user_id=req.user_id, payload=payload)
    return {
        "task_id": req.task_id,
        "status": "completed",
        "confirmation_code": code,
        "payload_hash": expected_hash,
        "idempotent_replay": False,
    }