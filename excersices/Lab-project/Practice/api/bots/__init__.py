from fastapi import APIRouter

from bots.trip_buddy.router import router as trip_buddy_router

BOTS: list[tuple[str, APIRouter]] =[
    ('trip-buddy', trip_buddy_router),
]