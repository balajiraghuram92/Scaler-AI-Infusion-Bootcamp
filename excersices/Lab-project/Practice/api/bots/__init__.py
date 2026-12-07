from fastapi import APIRouter

from bots.nps_analyst.router import router as nps_analyst_router
from bots.trip_buddy.router import router as trip_buddy_router

BOTS: list[tuple[str, APIRouter]] = [
    ("trip-buddy", trip_buddy_router),
    ("nps-analyst", nps_analyst_router),
]