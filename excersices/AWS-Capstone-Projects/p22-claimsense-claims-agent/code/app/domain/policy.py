"""Policy fixture loading and clause selection. Keyword scoring only, no embeddings (ADR-004)."""

import json
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

from app.domain.money import PolicyTerms

STOPWORDS = frozenset(
    "a an the to of and by on in at for with is was it that from after be as if any its this so up we our or".split()
)


def tokenize(text: str) -> set[str]:
    return {word for word in re.findall(r"[a-z]+", text.lower()) if word not in STOPWORDS}


@dataclass(frozen=True)
class Clause:
    clause_id: str
    text: str
    core: bool


@dataclass(frozen=True)
class PolicyStore:
    policies: dict[str, dict[str, str]]
    clauses: tuple[Clause, ...]
    class_medians: dict[str, Decimal]
    new_policy_days: int
    median_multiple: Decimal
    auto_approve_limit: Decimal
    depreciation: dict  # DEP-1 table: category -> percent, metal_by_age_months -> [[max_months, percent], ...]
    garage_watchlist: frozenset[str]

    def policy_row(self, policy_id: str) -> dict[str, str]:
        """The raw policy row (motor fields included). Public so the motor nodes read it without a private call."""
        return self._row(policy_id)

    def terms_for(self, policy_id: str) -> PolicyTerms:
        row = self._row(policy_id)
        return PolicyTerms(
            sum_insured=Decimal(row["sum_insured"]),
            deductible=Decimal(row["deductible"]),
            copay_percent=Decimal(row["copay_percent"]),
            depreciation_per_year_percent=Decimal(row["depreciation_per_year_percent"]),
            depreciation_cap_percent=Decimal(row["depreciation_cap_percent"]),
        )

    def start_for(self, policy_id: str) -> date:
        return date.fromisoformat(self._row(policy_id)["start_date"])

    def select_clauses(self, query: str, top_k: int = 3) -> list[Clause]:
        """All core clauses (the payable maths needs them), plus up to top_k keyword matches."""
        query_tokens = tokenize(query)
        core = sorted((c for c in self.clauses if c.core), key=lambda c: c.clause_id)
        scored = []
        for clause in self.clauses:
            if clause.core:
                continue
            score = len(query_tokens & tokenize(clause.text))
            if score > 0:
                scored.append((score, clause))
        scored.sort(key=lambda pair: (-pair[0], pair[1].clause_id))
        return core + [clause for _, clause in scored[:top_k]]

    def _row(self, policy_id: str) -> dict[str, str]:
        row = self.policies.get(policy_id)
        if row is None:
            raise ValueError(f"unknown policy: {policy_id}")
        return row


def load_policy(path: Path) -> PolicyStore:
    data = json.loads(path.read_text(encoding="utf-8"))
    rules = data["fraud_rules"]
    return PolicyStore(
        policies={row["policy_id"]: row for row in data["policies"]},
        clauses=tuple(Clause(c["clause_id"], c["text"], bool(c["core"])) for c in data["clauses"]),
        class_medians={name: Decimal(value) for name, value in data["class_medians"].items()},
        new_policy_days=int(rules["new_policy_days"]),
        median_multiple=Decimal(rules["median_multiple"]),
        auto_approve_limit=Decimal(data["auto_approve_limit"]),
        depreciation=data["depreciation"],
        garage_watchlist=frozenset(data["garage_watchlist"]),
    )
