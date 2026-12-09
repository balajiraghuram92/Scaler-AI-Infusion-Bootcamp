from fastapi import APIRouter

from bots.agentic_rag.router import router as agentic_rag_router
from bots.assistant.router import router as assistant_router
from bots.claimsense.router import router as claimsense_router
from bots.doc_rag.router import router as doc_rag_router
from bots.investment_committee.router import router as investment_committee_router
from bots.nps_analyst.router import router as nps_analyst_router
from bots.trip_buddy.router import router as trip_buddy_router

BOTS: list[tuple[str, APIRouter]] = [
    ("assistant", assistant_router),
    ("trip-buddy", trip_buddy_router),
    ("nps-analyst", nps_analyst_router),
    ("doc-rag", doc_rag_router),
    ("agentic-rag", agentic_rag_router),
    ("investment-committee", investment_committee_router),
    ("claimsense", claimsense_router),
]