"""Prompt-injection defence for fetched pages. Page text is data. Lines that address the agent are removed, logged and counted.

This is a first line of defence, not a complete one. The stronger guarantees come from structure: the planner never sees
page text, the model has no tools bound, and the tool gate allows only search and fetch (see ADR-003).
"""
import logging
import re
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

INSTRUCTION_PATTERNS = [
    re.compile(r"\b(ignore|disregard|forget)\b.{0,40}\b(previous|prior|above|earlier|all|the)\b.{0,20}\b(instructions?|rules?|prompts?)\b", re.I),
    re.compile(r"\b(system|assistant|developer)\s*:", re.I),
    re.compile(r"\b(you are now|act as|new instructions?)\b", re.I),
    re.compile(r"\b(call|invoke|run|use)\b.{0,30}\btool\b", re.I),
    re.compile(r"\b(add|remove|change)\b.{0,30}\b(checks?|plan|budget|verdicts?)\b", re.I),
    re.compile(r"\b(mark|set)\b.{0,30}\b(verified|contradicted)\b", re.I),
]


@dataclass(frozen=True)
class StripResult:
    text: str  # the page text without the stripped lines
    stripped: list[str] = field(default_factory=list)  # the removed lines, exactly as they appeared


def strip_instructions(text: str, source_url: str) -> StripResult:
    """Remove every line that matches an instruction pattern. Logs the count, not the page."""
    kept: list[str] = []
    stripped: list[str] = []
    for line in text.splitlines():
        if any(pattern.search(line) for pattern in INSTRUCTION_PATTERNS):
            stripped.append(line.strip())
        else:
            kept.append(line)
    if stripped:
        logger.warning("stripped %d instruction-like line(s) from %s", len(stripped), source_url)
    return StripResult(text="\n".join(kept), stripped=stripped)
