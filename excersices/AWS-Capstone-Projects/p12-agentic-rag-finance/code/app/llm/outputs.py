"""JSON contracts for every model output that code acts on. Each one is validated before use."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class RouteDecision(BaseModel):
    domains: list[str] = Field(default_factory=list)
    reason: str = ""


class QueryList(BaseModel):
    queries: list[str] = Field(default_factory=list)


class ChunkGrade(BaseModel):
    relevant: bool


class EvidenceGrade(BaseModel):
    sufficient: bool
    reason: str = ""


class Check(BaseModel):
    approved: bool
    issues: str = ""


class JudgeVerdict(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    reason: str = ""


class RelevanceScore(BaseModel):
    chunk_id: str
    relevance: int = Field(ge=1, le=10)  # the site's LLMRerank scale: 1 irrelevant, 10 answers the question


class RerankScores(BaseModel):
    scores: list[RelevanceScore] = Field(default_factory=list)


class AgentAction(BaseModel):
    """One step of the tool-using agent. The code, not the model, runs the tool and checks the domain."""

    action: Literal["search", "calculate", "answer"]
    domain: str = ""  # search: one domain name from the corpus
    query: str = ""  # search: the question to search for inside that domain
    name: str = ""  # calculate: quick_ratio or current_ratio
    current_assets: Decimal | None = None
    inventories: Decimal | None = None
    current_liabilities: Decimal | None = None


class ClaimCheck(BaseModel):
    text: str
    supported: bool


class ClaimList(BaseModel):
    claims: list[ClaimCheck] = Field(default_factory=list)
