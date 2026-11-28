"""Dependencies injected into the graph nodes. Tests pass a fake model; production passes get_llm()."""

from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel

from app.domain.policy import PolicyStore
from app.domain.readers import DocumentReader
from app.store import ClaimRepository


@dataclass(frozen=True)
class Deps:
    llm: BaseChatModel
    repo: ClaimRepository
    policies: PolicyStore
    reader: DocumentReader | None = None  # None until a reader is configured; motor claims then fail fast
