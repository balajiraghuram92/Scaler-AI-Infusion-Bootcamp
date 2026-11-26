import hmac, json, math, hashlib, uuid
from typing import Any 

from sqlalchemy import ForeignKey, select, text
from sqlalchemy.orm import Mapped, mapped_column

from core.users import Base,SessionLocal


class Booking(Base):
    __tablename__ = "bookings"

    booking_id:Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"),)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.user_id"))
    place_id:Mapped[str] = mapped_column(ForeignKey("places.place_id"), nullable=False)
    stay_id:Mapped[int] = mapped_column(ForeignKey("stays.stay_id"), nullable=False)
    stay_name:Mapped[str] = mapped_column(nullable=False)
    nights:Mapped[int] = mapped_column(nullable=False)
    people:Mapped[int] = mapped_column(nullable=False)
    total_per_person:Mapped[int] = mapped_column(nullable=False)
    payload_hash:Mapped[str] = mapped_column(nullable=False)
    status:Mapped[str] = mapped_column(nullable=False,server_default=text(" 'confirmed' "))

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

def find_place_in_message(message:str) -> str:
    msg_upper = message.upper()
    with SessionLocal() as db:
        places = db.scalars(select(Place)).all()
        for p in places:
            if p.place_id.upper() in msg_upper or p.name.upper() in msg_upper:
                return p.place_id
    return "GOA"

def build_plan_from_db(
        place_id: str,
        cheaper: bool = False,
        nights: int = 2,
        people: int = 2,
)->dict[str,Any]:
    with SessionLocal() as db:
        place = db.get(Place, place_id) or db.get(Place, "GOA")
        cost = db.get(Cost, place.place_id)

        order_col = (
            Stay.room_price_per_night.asc()
            if cheaper
            else Stay.room_price_per_night.desc()
        )
        stay = db.scalars(select(Stay).where(Stay.place_id == place.place_id).order_by(order_col)).first()

        rooms = math.ceil(people / 2)
        stay_share = (rooms * stay.room_price_per_night * nights)//people
        food_total = cost.daily_spend_per_person * nights
        per_person = cost.travel_cost_per_person + stay_share + food_total
        payload: dict[str, Any] = {
                "place_id": place.place_id,
                "stay_id": stay.stay_id,
                "stay_name": stay.stay_name,
                "nights": nights,
                "people": people,
                "total_per_person": per_person,
            }
        payload["payload_hash"] = computer_payload_hash(payload)

        interrupt = {
            "id" : f"int-{uuid.uuid4().hex[:8]}",
            "kind" : "approval",
            "title" : f"Book this {place.name} trip",
            "summary" : (
                f"{nights + 1} days / {nights} nights in {place.name} ({place.trip_type}, "
                f"{place.state}). Best months: {place.best_months}."
            ),
            "details": [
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
            ],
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

def save_booking(user_id:uuid.UUID, payload:dict[str, Any]) -> str:
    provided_hash = str(payload.get("payload_hash") or "")
    expected_hash = computer_payload_hash(payload)
    if not provided_hash or not hmac.compare_digest(provided_hash, expected_hash):
        raise ValueError("Invalid or missing payload_hash in approved booking pyaload")


    with SessionLocal() as db:
        booking = Booking(
            user_id=user_id,
            place_id=payload["place_id"],
            stay_id=payload["stay_id"],
            stay_name=payload["stay_name"],
            nights=payload["nights"],
            people=payload["people"],
            total_per_person=payload["total_per_person"],
            payload_hash= expected_hash,
            status="confirmed",
        )
        db.add(booking)
        db.commit()
        db.refresh(booking)
        return f"TB-{str(booking.booking_id)[:8].upper()}"