"""Contracts the model returns as JSON text. Each one is parsed by parsing.py, never trusted raw."""

from typing import Literal

from pydantic import BaseModel, Field


class RouteDecision(BaseModel):
    route: Literal["pdf", "web", "direct"]
    reason: str = ""


class YesNoGrade(BaseModel):
    verdict: Literal["yes", "no"]
    reason: str = ""


class Claim(BaseModel):
    text: str = Field(min_length=1, max_length=400)
    cites: list[str] = Field(default_factory=list)


class DraftAnswer(BaseModel):
    claims: list[Claim] = Field(default_factory=list)
