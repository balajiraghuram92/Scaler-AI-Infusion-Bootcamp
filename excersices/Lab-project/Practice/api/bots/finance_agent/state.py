"""Working memory for one run: the LangGraph state. Plain data only, so it serialises cleanly."""

import operator
from typing import Annotated, Any, TypedDict


class CallState(TypedDict, total=False):
    ticker: str
    as_of: str  # YYYY-MM-DD, given by the caller; the news window and the memo's date come from it
    statements: dict[str, Any]
    ratios: dict[str, dict[str, str]]  # {year: {ratio name: Decimal as string}}
    lookups: list[str]  # ratio lookups the model asked for, each result as text (overwritten per run)
    price: dict[str, Any] | None
    transcript: str
    news: list[dict[str, Any]]
    recalled_notes: list[str]  # episodic memory for this user_id, context only
    summary: dict[str, Any]
    news_draft: dict[str, Any]  # {"bullets": [...]}
    news_feedback: str
    news_round: int
    news_passed: bool
    bull_case: str
    bear_case: str
    trade_call: dict[str, Any]
    journal: dict[str, Any]  # EpisodicNote as dict; {} when the journal reply was invalid
    warnings: Annotated[list[str], operator.add]  # nodes append; nothing is overwritten
