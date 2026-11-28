"""Validate-and-repair for structured model replies (course Module 4). Ask once. If the reply fails its parser, send the bad
reply and the parser's error back and ask for a corrected JSON object, up to MAX_REPAIRS times. The error message carries
counts only, never page text. Code still checks the final result: a repaired reply is not trusted more than a first one."""
from collections.abc import Callable
from typing import Any, Protocol, TypeVar

from app.usage import total_tokens

MAX_REPAIRS = 1
T = TypeVar("T")


class ChatLike(Protocol):
    async def ainvoke(self, prompt: str) -> Any: ...


def repair_prompt(prompt: str, raw: str, error: str) -> str:
    """The original prompt keeps its marker, so the scripted model can still answer it in tests."""
    return (
        f"{prompt}\n\nYour previous answer was:\n{raw}\n\n"
        f"It failed validation with this error:\n{error}\n"
        "Return a corrected JSON object only."
    )


async def ask_structured(
    llm: ChatLike,
    prompt: str,
    parse: Callable[[str], T],
    max_repairs: int = MAX_REPAIRS,
) -> tuple[T | None, list[int], str | None]:
    """Returns (parsed value or None, tokens per model call, last error or None). Provider errors are raised, not repaired."""
    tokens: list[int] = []
    current, error = prompt, None
    for _ in range(max_repairs + 1):
        reply = await llm.ainvoke(current)
        tokens.append(total_tokens(reply))
        raw = str(reply.content)
        try:
            return parse(raw), tokens, None
        except ValueError as exc:
            error = str(exc)
            current = repair_prompt(prompt, raw, error)
    return None, tokens, error
