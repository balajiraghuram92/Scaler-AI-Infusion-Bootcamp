"""Typed graph state, policy limits and the fixed refusal reply.

LangGraph rejects a node whose name equals a state key, so the grade result is 'verdict',
not 'grade'.
"""

from typing import Any, TypedDict

MAX_SEARCHES = 2          # searches per question, including the first
MIN_COVERAGE = 0.5        # best hit coverage needed for a strong grade
MAX_REGENERATIONS = 1     # extra answer attempts after a failed citation check
HISTORY_TURNS = 3         # earlier turns shown to the model
REFUSAL_REPLY = "I do not know. The lessons I can search do not answer this, so I will not guess."


class TutorState(TypedDict, total=False):
    question: str            # set by the caller each turn
    query: str               # current search query; rewritten on retry
    search_count: int        # 0 to MAX_SEARCHES, reset each turn
    regen_count: int         # failed citation checks so far, reset each turn
    hits: list[dict[str, Any]]  # serialised Hit rows from the last search
    verdict: str             # "strong" or "weak"
    cited: bool              # did the last answer pass the citation check
    reply: str
    citations: list[dict[str, str]]  # verified [{"source", "section"}]
    history: list[dict[str, str]]    # [{"q", "a"}], kept across turns in the checkpoint
