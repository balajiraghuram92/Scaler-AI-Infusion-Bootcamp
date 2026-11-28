"""Shared run bookkeeping. Each pattern searches, asks and finishes through one Run, so every Result counts its own calls."""

import math
import re
from typing import TypeVar

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel

from app.config import ABSTAIN_TOKEN, RETRIEVAL_K, TOKEN_CHARS
from app.evaluation.figures import unsupported_figures
from app.llm.json_io import call_text, parse_json_output
from app.retrieval.base import Retriever
from app.schemas import Chunk, Result

T = TypeVar("T", bound=BaseModel)
_CITATION = re.compile(r"\[([A-Za-z0-9_.-]+#\d+|web:\d+|calc:\d+)\]")  # any id shape, so a misspelt id is still seen


def is_abstention(text: str) -> bool:
    return text.strip().upper().startswith(ABSTAIN_TOKEN)


def extract_citations(text: str) -> list[str]:
    found: list[str] = []
    for cid in _CITATION.findall(text):
        if cid not in found:
            found.append(cid)
    return found


def find_unknown_citations(cited: list[str], chunks: list[Chunk]) -> list[str]:
    """Cited ids that are not chunk ids in the retrieved context. Any entry here fails the answer."""
    allowed = {c.chunk_id for c in chunks}
    return [cid for cid in cited if cid not in allowed]


def dedupe(chunks: list[Chunk]) -> list[Chunk]:
    seen: set[str] = set()
    unique: list[Chunk] = []
    for chunk in chunks:
        if chunk.chunk_id not in seen:
            seen.add(chunk.chunk_id)
            unique.append(chunk)
    return unique


def usable_queries(raw: list[str], limit: int) -> list[str]:
    """Drop blank items and cap the list. The cap is the loop limit of the pattern that calls this."""
    return [q.strip() for q in raw if q.strip()][:limit]


def estimate_tokens(chars: int) -> int:
    """Estimate only: characters / TOKEN_CHARS, rounded up. The live run replaces this with provider usage."""
    return math.ceil(chars / TOKEN_CHARS)


class Run:
    def __init__(self, pattern: str, question: str, retriever: Retriever, model: BaseChatModel) -> None:
        self.pattern = pattern
        self.question = question
        self.retriever = retriever
        self.model = model
        self.steps: list[str] = []
        self.llm_calls = 0
        self.retrieval_calls = 0
        self.web_calls = 0
        self.in_chars = 0
        self.out_chars = 0

    def note(self, step: str) -> None:
        self.steps.append(step)

    def ask(self, prompt: str) -> str:
        self.llm_calls += 1
        self.in_chars += len(prompt)
        reply = call_text(self.model, prompt)
        self.out_chars += len(reply)
        return reply

    def ask_json(self, prompt: str, schema: type[T]) -> T | None:
        parsed = parse_json_output(self.ask(prompt), schema)
        if parsed is None:
            self.note(f"model output was not valid {schema.__name__} JSON")
        return parsed

    def search(
        self, query: str, k: int = RETRIEVAL_K, domains: set[str] | None = None
    ) -> list[Chunk]:
        self.retrieval_calls += 1
        hits = self.retriever.retrieve(query, k=k, domains=domains)
        scope = ",".join(sorted(domains)) if domains else "all"
        self.steps.append(f"search[{scope}] {query[:80]!r} -> {[h.chunk.chunk_id for h in hits]}")
        return [h.chunk for h in hits]

    def finish(self, answer: str, chunks: list[Chunk]) -> Result:
        cited = extract_citations(answer)
        abstained = is_abstention(answer)
        # An abstention may name its own numbers (for example "within 3 attempts"), so only real answers are checked.
        figures = [] if abstained else unsupported_figures(answer, [c.text for c in chunks])
        return Result(
            pattern=self.pattern,
            question=self.question,
            answer=answer,
            citations=cited,
            unknown_citations=find_unknown_citations(cited, chunks),
            unsupported_figures=figures,
            contexts=[c.text for c in chunks],
            steps=list(self.steps),
            llm_calls=self.llm_calls,
            retrieval_calls=self.retrieval_calls,
            web_calls=self.web_calls,
            est_input_tokens=estimate_tokens(self.in_chars),
            est_output_tokens=estimate_tokens(self.out_chars),
            abstained=abstained,
        )
