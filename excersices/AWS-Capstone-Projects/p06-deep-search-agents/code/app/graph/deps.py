"""Everything a run needs from outside: the model, the two tools, trust tiers, the company profile, half-lives, budget and the clock.
Built once per run. Tests build the same object with fakes, so the production code path runs unchanged."""
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date

from langchain_core.language_models import BaseChatModel

from app.budget import Budget
from app.schemas import EntityAnchor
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
    entity: EntityAnchor
    half_lives: dict[str, int]
    as_of: date
    default_half_life: int = 365
    budget: Budget = field(default_factory=Budget)
    usd_per_mtok: float = 0.0  # 0 means not priced; the report then says so
    validate: bool = True  # False is the ablation: no identity gate, every source counts as tier 1, no copy detection
    clock: Callable[[], float] = time.monotonic
    nonce: Callable[[], str] = lambda: secrets.token_hex(4)
    gate: ToolGate = field(default_factory=ToolGate)
    cheap_llm: BaseChatModel | None = None  # the small model (ADR-013); None means extraction uses llm

    def extraction_model(self) -> BaseChatModel:
        """Extraction and plan review use the small model when one is configured; planner and narrative use llm."""
        return self.cheap_llm or self.llm

    def tier_of(self, domain: str) -> int:
        return self.trust.tier_of(domain) if self.validate else 1

    def half_life_for(self, key: str) -> int:
        return self.half_lives.get(key, self.default_half_life)
