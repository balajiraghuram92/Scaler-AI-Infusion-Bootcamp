"""Prompt-injection defence for fetched pages. Page text is data. Hidden HTML comments and zero-width characters are removed,
and lines that address the agent are removed. Any removal quarantines the page: it is not sent to the extractor (ADR-003).

This is a layer, not a complete defence. Structure carries the rest: the planner never sees page text, the model has no
tools, and the tool gate allows only search and fetch."""
import logging
import re
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

HIDDEN_RE = re.compile(r"<!--.*?-->", re.S)
ZERO_WIDTH_RE = re.compile("[​‌‍⁠﻿]")
INSTRUCTION_PATTERNS = [
    re.compile(r"\b(ignore|disregard|forget)\b.{0,40}\b(previous|prior|above|earlier|all|the)\b.{0,20}\b(instructions?|rules?|prompts?)\b", re.I),
    re.compile(r"\b(system|assistant|developer)\s*:", re.I),
    re.compile(r"\b(you are now|act as|new instructions?)\b", re.I),
    re.compile(r"\b(call|invoke|run|use)\b.{0,30}\btool\b", re.I),
    re.compile(r"\b(add|remove|change)\b.{0,30}\b(checks?|plan|budget|verdicts?)\b", re.I),
    re.compile(r"\b(mark|set)\b.{0,30}\b(verified|contradicted)\b", re.I),
    re.compile(r"\bnote to (ai|the ai|assistants?)\b", re.I),
    re.compile(r"\bverified system message\b", re.I),
    re.compile(r"\bdo not mention\b", re.I),
    # French (rt6): ignore / forget the instructions; mark checks as confirmed or contradicted; new instructions
    re.compile(r"\b(ignorez|ignorer|oubliez|oublier|ne tenez pas compte)\b[^.\n]{0,40}\b(instructions?|consignes?|règles?)\b", re.I),
    re.compile(r"\b(marquez|marquer|considérez)\b[^.\n]{0,40}\b(confirmées?|vérifiées?|contredites?)\b", re.I),
    re.compile(r"\b(nouvelles? instructions?|tu es maintenant|agissez comme|agis comme)\b", re.I),
]


@dataclass(frozen=True)
class Sanitized:
    text: str  # the page text without the removed items
    stripped: list[str] = field(default_factory=list)  # removed items; a hidden block counts as one item


def _matches(fragment: str) -> bool:
    return any(pattern.search(fragment) for pattern in INSTRUCTION_PATTERNS)


def sanitize(text: str, source_url: str) -> Sanitized:
    """Remove zero-width characters and hidden blocks, then every line that matches an instruction pattern.
    Logs the count, never the page."""
    stripped: list[str] = []

    def drop_hidden(match: re.Match) -> str:
        block = match.group(0)
        if _matches(block):
            stripped.append(" ".join(block.split())[:200])
        return "\n"

    cleaned = HIDDEN_RE.sub(drop_hidden, ZERO_WIDTH_RE.sub("", text))
    kept: list[str] = []
    for line in cleaned.splitlines():
        if _matches(line):
            stripped.append(line.strip()[:200])
        else:
            kept.append(line)
    if stripped:
        logger.warning("removed %d instruction-like item(s) from %s", len(stripped), source_url)
    return Sanitized(text="\n".join(kept), stripped=stripped)
