"""JSON contracts for every model output that code acts on. Each one is validated before use."""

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
