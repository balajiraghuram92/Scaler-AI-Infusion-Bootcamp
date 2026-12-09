"""Self-consistency (site 2.5): ask one chain-of-thought question several times and take the majority.

Each reply must end with one line `FINAL: <label>`. Python reads the labels and counts them. A tie for first
place returns None, so the caller decides. Every path is one full model call, so the cost is paths times one.
"""

from collections import Counter

from langchain_core.runnables import Runnable

from bots.finance_agent.core.llm_calls import ask_text

FINAL_PREFIX = "FINAL:"
DEFAULT_PATHS = 5  # the site's count


def parse_final(reply: str) -> str:
    """Return the label on the last line, which must start with FINAL:. Raises ValueError otherwise."""
    lines = reply.strip().splitlines()
    last = lines[-1].strip() if lines else ""
    if not last.startswith(FINAL_PREFIX):
        raise ValueError("the reply must end with one line that starts with FINAL:")
    label = last[len(FINAL_PREFIX):].strip()
    if not label:
        raise ValueError("the FINAL: line has no label")
    return label


def majority(labels: list[str]) -> str | None:
    """The label with strictly more votes than any other, or None when the top two tie."""
    if not labels:
        raise ValueError("there are no labels to vote on")
    ranked = Counter(labels).most_common()
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        return None
    return ranked[0][0]


def self_consistency(llm: Runnable, prompt: str, paths: int = DEFAULT_PATHS) -> tuple[str | None, list[str]]:
    """Run `paths` independent calls and return (majority label or None, every label in call order)."""
    if paths < 1:
        raise ValueError("paths must be at least 1")
    labels = [parse_final(ask_text(llm, prompt)) for _ in range(paths)]
    return majority(labels), labels
