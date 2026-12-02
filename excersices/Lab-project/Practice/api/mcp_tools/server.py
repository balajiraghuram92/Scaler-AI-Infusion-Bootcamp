import json
import logging
import os
from pathlib import Path
import secrets
import sys
from typing import Any

# Ensure Practice/api is importable when launched as a stdio subprocess
API_DIR = Path(__file__).resolve().parents[1]
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from bots.trip_buddy import tools as tb_tools
from bots.trip_buddy.store import Cost, Place, Stay
from core.observability import configure_logging, configure_tracing
from core.users import SessionLocal
from mcp.server.fastmcp import FastMCP
from sqlalchemy import select
import uvicorn

# CRITICAL for stdio MCP servers: never write logs or print() to stdout!
configure_logging(stream=sys.stderr)
configure_tracing("trip-buddy-mcp")

mcp = FastMCP(
    "Trip Buddy MCP",
    host=os.getenv("MCP_HOST", "127.0.0.1"),
    port=int(os.getenv("MCP_PORT", "8002")),
    log_level="WARNING",
)

ALLOWED_TOOL_NAMES: frozenset[str] = frozenset(
    {
        "get_weather",
        "lookup_destination",
        "search_stays",
        "compute_trip_cost",
        "search_travel_tips_tool",
    }
)


@mcp.tool()
def get_weather(place_id: str, days: int = 3) -> dict[str, Any]:
    """Fetch live daily weather forecast (max/min temp C and rain mm) from Open-Meteo for up to 14 days ahead.
    Reads coordinates from PostgreSQL. For trips more than 2 weeks ahead, use search_travel_tips_tool instead."""
    return tb_tools.get_weather.func(place_id=place_id, days=days)


@mcp.tool()
def lookup_destination(place: str) -> dict[str, Any]:
    """Look up a destination's place_id, state, trip_type, best_months, and base travel/daily food costs from PostgreSQL."""
    return tb_tools.lookup_destination.func(place=place)


@mcp.tool()
def search_stays(place_id: str, max_price: int | None = None) -> list[dict[str, Any]]:
    """List available stays for a place_id from PostgreSQL, ordered from cheapest to premium, optionally filtered by max_price."""
    return tb_tools.search_stays.func(place_id=place_id, max_price=max_price)


@mcp.tool()
def compute_trip_cost(
    travel_cost_per_person: int,
    room_price_per_night: int,
    daily_spend_per_person: int,
    people: int = 2,
    nights: int = 2,
) -> dict[str, int]:
    """Deterministically compute rooms required (2 people/room), per-person stay share, food total, and total_per_person."""
    return tb_tools.compute_trip_cost.func(
        travel_cost_per_person=travel_cost_per_person,
        room_price_per_night=room_price_per_night,
        daily_spend_per_person=daily_spend_per_person,
        people=people,
        nights=nights,
    )


@mcp.tool()
def search_travel_tips_tool(
    query: str,
    place_id: str | None = None,
) -> list[dict[str, Any]]:
    """Run Hybrid RRF search (pgvector cosine + PostgreSQL FTS tsvector) over travel_tips. Always cite returned [doc_id] tags inline."""
    return tb_tools.search_travel_tips_tool.func(query=query, place_id=place_id)


@mcp.resource("trips://destinations")
def list_destinations_resource() -> str:
    """Read-only catalog of all destinations in PostgreSQL."""
    with SessionLocal() as db:
        rows = db.scalars(select(Place).order_by(Place.place_id)).all()
        payload = [
            {
                "place_id": p.place_id,
                "name": p.name,
                "trip_type": p.trip_type,
                "state": p.state,
                "best_months": p.best_months,
            }
            for p in rows
        ]
    return json.dumps(payload, ensure_ascii=False)


@mcp.resource("trips://place/{place_id}")
def get_place_resource(place_id: str) -> str:
    """Read-only full record (place, cost, stays) for one place_id from PostgreSQL."""
    pid = place_id.strip().upper()
    with SessionLocal() as db:
        place = db.get(Place, pid)
        if place is None:
            return json.dumps({"found": False, "place_id": pid})
        cost = db.get(Cost, pid)
        stays = db.scalars(
            select(Stay).where(Stay.place_id == pid).order_by(Stay.room_price_per_night.asc())
        ).all()
        payload = {
            "found": True,
            "place_id": place.place_id,
            "name": place.name,
            "trip_type": place.trip_type,
            "state": place.state,
            "best_months": place.best_months,
            "latitude": place.latitude,
            "longitude": place.longitude,
            "cost": (
                {
                    "travel_mode": cost.travel_mode,
                    "travel_cost_per_person": cost.travel_cost_per_person,
                    "daily_spend_per_person": cost.daily_spend_per_person,
                }
                if cost
                else None
            ),
            "stays": [
                {
                    "stay_id": s.stay_id,
                    "stay_name": s.stay_name,
                    "room_price_per_night": s.room_price_per_night,
                }
                for s in stays
            ],
        }
    return json.dumps(payload, ensure_ascii=False)


class BearerAuthMiddleware:
    """Pure ASGI bearer authentication wrapper for streamable-http MCP transport."""

    def __init__(self, app: Any, expected_key: str) -> None:
        self.app = app
        self.expected_key = expected_key

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        if scope.get("method") == "GET" and scope.get("path") == "/healthz":
            body = b'{"status":"ok","service":"mcp-tools"}'
            await send(
                {
                    "type": "http.response.start",
                    "status": 200,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode("ascii")),
                    ],
                }
            )
            await send({"type": "http.response.body", "body": body})
            return

        auth_header = ""
        for key, value in scope.get("headers") or ():
            if key.lower() == b"authorization":
                auth_header = value.decode("latin-1").strip()
                break

        token = auth_header[7:].strip() if auth_header.lower().startswith("bearer ") else ""
        if not token or not secrets.compare_digest(token, self.expected_key):
            body = b'{"detail":"Unauthorized"}'
            await send(
                {
                    "type": "http.response.start",
                    "status": 401,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"www-authenticate", b"Bearer"),
                        (b"content-length", str(len(body)).encode("ascii")),
                    ],
                }
            )
            await send({"type": "http.response.body", "body": body})
            return

        await self.app(scope, receive, send)


def build_http_app(api_key: str) -> Any:
    """Build authenticated streamable-http ASGI app, failing fast if MCP_API_KEY is empty."""
    cleaned = api_key.strip()
    if not cleaned:
        raise RuntimeError("MCP_API_KEY must be set when MCP_TRANSPORT=streamable-http")
    return BearerAuthMiddleware(mcp.streamable_http_app(), expected_key=cleaned)


if __name__ == "__main__":
    transport = os.getenv("MCP_TRANSPORT", "stdio").strip().lower()
    if transport == "streamable-http":
        api_key = os.getenv("MCP_API_KEY", "")
        http_app = build_http_app(api_key)
        uvicorn.run(
            http_app,
            host=os.getenv("MCP_HOST", "127.0.0.1"),
            port=int(os.getenv("MCP_PORT", "8002")),
        )
    else:
        mcp.run(transport="stdio")