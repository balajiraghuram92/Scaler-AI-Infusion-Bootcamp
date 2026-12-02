from datetime import datetime
import hashlib
import hmac
import json
import math
from typing import Any
import uuid

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Mapped, mapped_column

from core.users import Base, SessionLocal


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        UniqueConstraint("user_id", "payload_hash", name="ux_bookings_user_payload"),
    )

    booking_id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.user_id"))
    place_id: Mapped[str] = mapped_column(ForeignKey("places.place_id"), nullable=False)
    stay_id: Mapped[int] = mapped_column(ForeignKey("stays.stay_id"), nullable=False)
    stay_name: Mapped[str] = mapped_column(nullable=False)
    nights: Mapped[int] = mapped_column(nullable=False)
    people: Mapped[int] = mapped_column(nullable=False)
    total_per_person: Mapped[int] = mapped_column(nullable=False)
    payload_hash: Mapped[str] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(nullable=False, server_default=text(" 'confirmed' "))


class ThreadOwner(Base):
    __tablename__ = "thread_owners"

    thread_id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.user_id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )

class Place(Base):
    __tablename__ = "places"

    place_id : Mapped[str] = mapped_column(primary_key = True)
    name: Mapped[str] = mapped_column(nullable=False)
    trip_type: Mapped[str] = mapped_column(nullable=False)
    state: Mapped[str] = mapped_column(nullable=False)
    best_months: Mapped[str] = mapped_column(nullable=False)
    latitude: Mapped[float | None] = mapped_column(nullable=True)
    longitude:Mapped[float | None] = mapped_column(nullable=True)
    
class Stay(Base):
    __tablename__ = "stays"


    stay_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    place_id:Mapped[str] = mapped_column(ForeignKey("places.place_id"), nullable=False)
    stay_name:Mapped[str] = mapped_column(nullable=False)
    room_price_per_night: Mapped[int] = mapped_column(nullable=False)

class Cost(Base):
    __tablename__ = "costs"

    place_id:Mapped[str] = mapped_column(ForeignKey("places.place_id"), primary_key=True)
    travel_mode:Mapped[str] = mapped_column(nullable=False)
    travel_cost_per_person:Mapped[int] = mapped_column(nullable=False)
    daily_spend_per_person: Mapped[int] = mapped_column(nullable=False)

def computer_payload_hash(payload: dict[str, Any])-> str:
    canonical = {k: v for  k,v in payload.items() if k != "payload_hash"}
    raw = json.dumps(canonical, sort_keys=True, separators=(",",":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def claim_thread(thread_id: str, user_id: uuid.UUID) -> bool:
    """Atomically claim thread_id for user_id if unclaimed, returning True iff user_id owns it."""
    with SessionLocal() as db:
        stmt = (
            pg_insert(ThreadOwner)
            .values(thread_id=thread_id, user_id=user_id)
            .on_conflict_do_nothing(index_elements=["thread_id"])
        )
        db.execute(stmt)
        db.commit()
        owner = db.get(ThreadOwner, thread_id)
        return bool(owner is not None and owner.user_id == user_id)


def thread_owner(thread_id: str) -> uuid.UUID | None:
    """Return the owning user_id for thread_id, or None if the thread has not been claimed."""
    with SessionLocal() as db:
        owner = db.get(ThreadOwner, thread_id)
        return owner.user_id if owner is not None else None


def trip_cost(
    travel_cost_per_person: int,
    room_price_per_night: int,
    daily_spend_per_person: int,
    people: int = 2,
    nights: int = 2,
) -> dict[str, int]:
    """Single deterministic cost formula shared by build_plan_from_db, tools, and booking_agent."""
    if people < 1 or nights < 1:
        raise ValueError("people and nights must be at least 1")
    rooms = math.ceil(people / 2)
    stay_share = (rooms * room_price_per_night * nights) // people
    food_total = daily_spend_per_person * nights
    total_per_person = travel_cost_per_person + stay_share + food_total
    return {
        "rooms": rooms,
        "nights": nights,
        "people": people,
        "stay_share_per_person": stay_share,
        "food_total_per_person": food_total,
        "total_per_person": total_per_person,
        "group_total": total_per_person * people,
    }


def build_plan_from_db(
    place_id: str,
    nights: int = 2,
    people: int = 2,
    stay_id: int | None = None,
    max_room_price: int | None = None,
    max_budget: int | None = None,
) -> dict[str, Any]:
    """Validate place/cost/stay from PostgreSQL and build the approval interrupt payload."""
    with SessionLocal() as db:
        place = db.get(Place, place_id)
        cost = db.get(Cost, place_id)
        if place is None or cost is None:
            raise ValueError(f"No place/cost row for {place_id}")

        stmt = select(Stay).where(Stay.place_id == place.place_id)
        if max_room_price is not None:
            stmt = stmt.where(Stay.room_price_per_night <= max_room_price)
        stays = db.scalars(stmt.order_by(Stay.room_price_per_night.asc())).all()
        if not stays:
            raise ValueError("No stays under the price cap")

        stay = next((s for s in stays if s.stay_id == stay_id), stays[0])

        calc = trip_cost(
            travel_cost_per_person=cost.travel_cost_per_person,
            room_price_per_night=stay.room_price_per_night,
            daily_spend_per_person=cost.daily_spend_per_person,
            people=people,
            nights=nights,
        )
        rooms = calc["rooms"]
        food_total = calc["food_total_per_person"]
        per_person = calc["total_per_person"]

        payload: dict[str, Any] = {
            "place_id": place.place_id,
            "stay_id": stay.stay_id,
            "stay_name": stay.stay_name,
            "nights": nights,
            "people": people,
            "total_per_person": per_person,
        }
        payload["payload_hash"] = computer_payload_hash(payload)

        details: list[dict[str, str]] = [
            {"label": "Destination", "value": f"{place.name} ({place.state})"},
            {
                "label": f"Travel ({cost.travel_mode})",
                "value": f"₹{cost.travel_cost_per_person} per person",
            },
            {
                "label": "Stay",
                "value": f"{stay.stay_name}, ₹{stay.room_price_per_night}/night x {nights} nights",
            },
            {
                "label": "Food & local spend",
                "value": f"₹{cost.daily_spend_per_person}/day × {nights} days = ₹{food_total}",
            },
        ]
        if max_budget is not None and per_person > max_budget:
            details.append(
                {
                    "label": "Budget",
                    "value": f"Over your ₹{max_budget:,} budget by ₹{per_person - max_budget:,}",
                }
            )

        interrupt = {
            "id": f"int-{uuid.uuid4().hex[:8]}",
            "kind": "approval",
            "title": f"Book this {place.name} trip",
            "summary": (
                f"{nights + 1} days / {nights} nights in {place.name} ({place.trip_type}, "
                f"{place.state}). Best months: {place.best_months}."
            ),
            "details": details,
            "total": f"₹{per_person:,} per person ({people} people sharing {rooms} room)",
            "payload": payload,
        }
        return {
            "place_name": place.name,
            "best_months": place.best_months,
            "stay_name": stay.stay_name,
            "room_price": stay.room_price_per_night,
            "interrupt": interrupt,
        }


def save_booking_idempotent(user_id: uuid.UUID, payload: dict[str, Any]) -> tuple[str, bool]:
    """Verify payload_hash and atomically insert or replay a confirmed booking."""
    provided_hash = str(payload.get("payload_hash") or "")
    expected_hash = computer_payload_hash(payload)
    if not provided_hash or not hmac.compare_digest(provided_hash, expected_hash):
        raise ValueError("Invalid or missing payload_hash in approved booking payload")

    with SessionLocal() as db:
        stmt = (
            pg_insert(Booking)
            .values(
                user_id=user_id,
                place_id=payload["place_id"],
                stay_id=payload["stay_id"],
                stay_name=payload["stay_name"],
                nights=payload["nights"],
                people=payload["people"],
                total_per_person=payload["total_per_person"],
                payload_hash=expected_hash,
                status="confirmed",
            )
            .on_conflict_do_nothing(index_elements=["user_id", "payload_hash"])
            .returning(Booking.booking_id)
        )
        booking_id = db.execute(stmt).scalar_one_or_none()
        db.commit()
        if booking_id is not None:
            return f"TB-{str(booking_id)[:8].upper()}", False

        existing_id = db.scalars(
            select(Booking.booking_id).where(
                Booking.user_id == user_id,
                Booking.payload_hash == expected_hash,
            )
        ).first()
        if existing_id is None:
            raise RuntimeError("Booking conflict detected but existing booking row was not found")
        return f"TB-{str(existing_id)[:8].upper()}", True


def save_booking(user_id: uuid.UUID, payload: dict[str, Any]) -> str:
    """Persist or replay a booking and return its confirmation code."""
    code, _ = save_booking_idempotent(user_id=user_id, payload=payload)
    return code