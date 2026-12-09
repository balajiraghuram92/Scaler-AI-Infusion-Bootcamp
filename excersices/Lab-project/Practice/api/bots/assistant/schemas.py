"""Intent classification schemas for the assistant supervisor."""

from typing import Literal

from pydantic import BaseModel, Field

BotId = Literal[
    "trip-buddy",
    "nps-analyst",
    "doc-rag",
    "agentic-rag",
    "investment-committee",
    "claimsense",
    "clarify",
]

BOT_TO_NODE: dict[str, str] = {
    "trip-buddy": "trip_buddy",
    "nps-analyst": "nps_analyst",
    "doc-rag": "doc_rag",
    "agentic-rag": "agentic_rag",
    "investment-committee": "investment_committee",
    "claimsense": "claimsense",
}


# PATCH-POINT SA3-a (schema): Structured output schema for supervisor intent routing.
# Fields: `bot_id` (target specialist or "clarify"), `confidence` (0..1), and concise `reason`.
class IntentDecision(BaseModel):
    bot_id: BotId
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str = Field(min_length=1, max_length=300)
