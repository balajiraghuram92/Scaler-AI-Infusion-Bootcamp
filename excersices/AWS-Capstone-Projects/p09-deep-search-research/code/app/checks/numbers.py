"""Number guard. Each figure in a memo sentence must appear in that sentence's cited sources, from at least
two independent sources (different domains, and not syndicated copies of one story). Plain regex and Decimal:
no model is asked to judge."""
import re
from decimal import Decimal
from typing import Literal

from app.checks.sources import independent_domains
from app.schemas import MemoCheck, Source, Withheld

NUMBER_RE = re.compile(r"(?<![\w.])\d+(?:,\d{3})*(?:\.\d+)?")  # 412, 1,200, 4.2; not Q3 or S1
CITATION_RE = re.compile(r"\[(S\d+)\]")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")


def normalize_number(raw: str) -> str:
    """'4.20' and '4.2' are the same figure, and so are '412,000' and '412000'."""
    return format(Decimal(raw.replace(",", "")).normalize(), "f")


def numbers_in(text: str) -> set[str]:
    return {normalize_number(match.group()) for match in NUMBER_RE.finditer(text)}


def split_sentences(body: str) -> list[str]:
    return [part.strip() for part in SENTENCE_SPLIT_RE.split(body) if part and part.strip()]


def check_memo(body: str, sources: list[Source], min_domains: int = 2) -> MemoCheck:
    by_id = {source.id: source for source in sources}
    source_numbers = {source.id: numbers_in(f"{source.title} {source.text}") for source in sources}
    kept: list[str] = []
    withheld: list[Withheld] = []
    unknown: set[str] = set()
    for sentence in split_sentences(body):
        cited = CITATION_RE.findall(sentence)
        unknown.update(cid for cid in cited if cid not in by_id)
        reason = _sentence_reason(
            sentence, [cid for cid in cited if cid in by_id], by_id, source_numbers, min_domains
        )
        if reason is None:
            kept.append(sentence)
        else:
            withheld.append(Withheld(sentence=sentence, reason=reason))
    return MemoCheck(kept=kept, withheld=withheld, unknown_citations=sorted(unknown))


def _sentence_reason(
    sentence: str,
    cited_ids: list[str],
    by_id: dict[str, Source],
    source_numbers: dict[str, set[str]],
    min_domains: int,
) -> Literal["not_in_sources", "needs_two_domains"] | None:
    for number in numbers_in(sentence):
        if not any(number in numbers for numbers in source_numbers.values()):
            return "not_in_sources"
        citing = [source for sid, source in by_id.items() if sid in cited_ids and number in source_numbers[sid]]
        if len(independent_domains(citing)) < min_domains:
            return "needs_two_domains"
    return None
