import math
import re
from typing import Any

import httpx
from langchain_core.tools import tool
from pydantic import BaseModel, Field
from sqlalchemy import select

from bots.trip_buddy.rag import search_travel_tips
from bots.trip_buddy.store import Cost, Place, Stay
from core.users import SessionLocal

class TripRequest(BaseModel):
    """Structured trip parameters extracted from a user's message."""
    destination: str | None = Field(
        default=None,
        description="Destination name or place_id mentioned by the user (e.g. 'Goa', 'Coorg'), or None if not named.",
    )
    nights: int = Field(
        default=2,
        ge=1,
        le=14,
        description="Number of nights (e.g., a 3-day weekend trip is 2 nights).",
    )
    people: int = Field(
        default=2,
        ge=1,
        le=20,
        description="Number of travelers in the group.",
    )
    max_budget_per_person: int | None = Field(
        default=None,
        ge=500,
        description="Optional maximum budget per person in INR.",
    )
    travel_month: str | None = Field(
        default=None,
        description="Optional travel month or dates mentioned by the user.",
    )


def _matches_word(term: str, text: str) -> bool:
    return re.search(rf"\b{re.escape(term)}\b", text, flags=re.IGNORECASE) is not None


@tool
def get_weather(place_id: str, days: int = 3) -> dict[str, Any]:
    """Fetch live daily weather forecast (max/min temp C and rain mm) from Open-Meteo for up to 14 days ahead.
    Reads coordinates from PostgreSQL. For trips more than 2 weeks in the future, use search_travel_tips_tool instead."""
    pid = place_id.strip().upper()
    with SessionLocal() as db:
        place = db.get(Place, pid)
        if place is None:
            return {
                "found": False,
                "place_id": pid,
                "note": "Destination not found in DB. Call lookup_destination first.",
            }
        lat, lon = place.latitude, place.longitude

    if lat is None or lon is None:   
          return {
            "found": True,
            "place_id": pid,
            "status": "unavailable",
            "note": "Coordinates not set in DB; use search_travel_tips_tool for seasonal climate guidance.",
        }


    forecast_days = max(1, min(days, 14))
    try:
        resp = httpx.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
                "timezone": "Asia/Kolkata",
                "forecast_days": forecast_days,
            },
            timeout=8.0,
        )
        resp.raise_for_status()
        data = resp.json()
        return {
            "found": True,
            "place_id": pid,
            "forecast_days": forecast_days,
            "daily": data.get("daily", {}),
        }
    except httpx.HTTPError as exc:
        return {
            "found": True,
            "place_id": pid,
            "status": "unavailable",
            "error": str(exc),
            "note": "Live forecast unavailable; use search_travel_tips_tool for seasonal climate guidance.",
        }


@tool
def lookup_destination(place: str) -> dict[str, Any]:
    """Look up a destination's place_id, state, trip_type, best_months, and base travel/daily food costs from PostgreSQL.
    Returns found=False with supported_places from the DB if the destination is not in the catalog."""
    with SessionLocal() as db:
        places = db.scalars(select(Place).order_by(Place.place_id)).all()
        matched =  next(
            (p for p in places if _matches_word(p.place_id, place) or _matches_word(p.name, place)),
            None,
        )
        if matched is None:
            return {
                "found": False,
                "query": place,
                "supported_places": [p.place_id for p in places],
            }
        cost = db.get(Cost, matched.place_id)
        if cost is None:
            return {"found": False, "query": place, "error": f"Missing cost row for {matched.place_id}"}
        return {
            "found": True,
            "place_id": matched.place_id,
            "name": matched.name,
            "trip_type": matched.trip_type,
            "state": matched.state,
            "best_months": matched.best_months,
            "travel_mode": cost.travel_mode,
            "travel_cost_per_person": cost.travel_cost_per_person,
            "daily_spend_per_person": cost.daily_spend_per_person,
        }


@tool
def search_stays(place_id: str, max_price: int | None = None) -> list[dict[str, Any]]:
    """List available stays for a place_id from PostgreSQL, ordered from cheapest to premium, optionally filtered by max_price per night."""
    pid = place_id.strip().upper()
    with SessionLocal() as db:
        stmt = select(Stay).where(Stay.place_id == pid)
        if max_price is not None:
            stmt = stmt.where(Stay.room_price_per_night <= max_price)
        rows = db.scalars(stmt.order_by(Stay.room_price_per_night.asc())).all()
        return [
            {
                "stay_id": s.stay_id,
                "place_id": s.place_id,
                "stay_name": s.stay_name,
                "room_price_per_night": s.room_price_per_night,
            }
            for s in rows
        ]


@tool
def compute_trip_cost(
    travel_cost_per_person: int,
    room_price_per_night: int,
    daily_spend_per_person: int,
    people: int = 2,
    nights: int = 2,
) -> dict[str, int]:
    """Deterministically compute rooms required (2 people/room), per-person stay share, food total, and total_per_person."""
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


@tool
def search_travel_tips_tool(
    query: str,
    place_id: str | None = None,
) -> list[dict[str, Any]]:
      """Run Hybrid RRF search (pgvector cosine + PostgreSQL FTS tsvector) over travel_tips. Always cite returned [doc_id] tags inline."""
      pid = place_id.strip().upper() if place_id else None
      return search_travel_tips(query=query, place_id=pid, k=3)


TOOLS = [
    get_weather,
    lookup_destination,
    search_stays,
    compute_trip_cost,
    search_travel_tips_tool,
]