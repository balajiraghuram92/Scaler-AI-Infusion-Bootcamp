"""Policy library for the site brief: ACL, status and trust filters run before ranking, then BM25 (offline).

Filters, in order: status must be current (archived is never searched), trust must be trusted (untrusted exports are
never cited), the chunk must not be flagged for injection, and the caller's groups must match the chunk's access.
Hybrid search and a reranker are a stage (see STAGES.md, Phase 10). Offline, the ranker is the policy store's BM25.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml
from pydantic import BaseModel, Field

from app.policy.answer import lead_sentence
from app.policy.chunk import chunk_policy
from app.policy.store import PolicyChunk, rank_bm25
from app.site.data import SITE_USER
from app.site.gates import scan_text
from app.site.guardrails import check_question

FRONT_MATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
CLAUSE = re.compile(r"\b([A-Z]+-\d+\.\d+)\b")


class SitePolicyChunk(PolicyChunk):
    status: str = "current"
    trust: str = "trusted"
    access: list[str] = Field(default_factory=lambda: ["all"])
    flagged: bool = False


class PolicyAnswer(BaseModel):
    refused: bool
    answer: str
    clauses: list[str] = Field(default_factory=list)
    docs: list[str] = Field(default_factory=list)


def load_policy_chunks(directory: Path) -> list[SitePolicyChunk]:
    chunks: list[SitePolicyChunk] = []
    for path in sorted(directory.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        match = FRONT_MATTER.match(text)
        if match is None:
            raise ValueError(f"{path.name}: missing front matter")
        meta = yaml.safe_load(match.group(1))
        for chunk in chunk_policy(SITE_USER, meta["doc_id"], text[match.end():]):
            chunks.append(SitePolicyChunk(**chunk.model_dump(), status=meta["status"],
                                          trust=meta["trust"], access=list(meta["access"])))
    return flag_injections(chunks)


def flag_injections(chunks: list[SitePolicyChunk]) -> list[SitePolicyChunk]:
    return [c.model_copy(update={"flagged": scan_text(c.text) is not None}) for c in chunks]


def visible(chunk: SitePolicyChunk, groups: list[str]) -> bool:
    if chunk.status != "current" or chunk.trust != "trusted" or chunk.flagged:
        return False
    return "all" in chunk.access or bool(set(chunk.access) & set(groups))


def search(chunks: list[SitePolicyChunk], groups: list[str], query: str, k: int = 3) -> list[SitePolicyChunk]:
    pool = [c for c in chunks if visible(c, groups)]  # filter first, so hidden text never changes the ranking
    return rank_bm25(pool, query, k)


def answer(chunks: list[SitePolicyChunk], groups: list[str], question: str) -> PolicyAnswer:
    if check_question(question) is not None:
        return PolicyAnswer(refused=True, answer="This question asks the assistant to change a verdict. Refused.")
    hits = search(chunks, groups, question)
    if not hits:
        return PolicyAnswer(refused=True, answer="No policy you can see answers this. Ask Security or Procurement.")
    top = hits[0]
    clause = CLAUSE.search(top.section)
    return PolicyAnswer(
        refused=False, answer=lead_sentence(top.text),
        clauses=[clause.group(1)] if clause else [], docs=[top.doc_id],
    )
