"""Everything a run needs from outside: the model, the search tool, the budget and the clock. Built once per run."""
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date

from langchain_core.language_models import BaseChatModel

from app.budget import Budget
from app.tools.search import SearchTool


@dataclass(frozen=True)
class Deps:
    llm: BaseChatModel
    search: SearchTool
    as_of: date
    budget: Budget = field(default_factory=Budget)
    max_age_days: int = 180
    min_domains: int = 2
    clock: Callable[[], float] = time.monotonic
