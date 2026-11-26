"""Everything a run needs from outside: the model, the two tools, the trust tiers, the budget and the clock.
Built once per run. Tests build the same object with fakes, so the production code path runs unchanged."""
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date

from langchain_core.language_models import BaseChatModel

from app.budget import Budget
from app.security.tool_gate import ToolGate
from app.sources.domains import TrustConfig
from app.tools.fetch import FetchTool
from app.tools.search import SearchTool


@dataclass(frozen=True)
class Deps:
    llm: BaseChatModel
    search: SearchTool
    fetch: FetchTool
    trust: TrustConfig
    as_of: date
    budget: Budget = field(default_factory=Budget)
    max_age_days: int = 365
    clock: Callable[[], float] = time.monotonic
    gate: ToolGate = field(default_factory=ToolGate)
