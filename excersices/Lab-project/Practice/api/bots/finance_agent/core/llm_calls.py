"""One code path for every model call: prompt in, text or validated Pydantic model out."""

import re
from typing import Any, TypeVar

from langchain_core.runnables import Runnable
from pydantic import BaseModel

ModelT = TypeVar("ModelT", bound=BaseModel)


class InvalidReply(ValueError):
    """The model reply did not parse into the requested schema, even after retries."""


def content_text(reply: Any) -> str:
    """Extract text from a chat reply while skipping thinking/non-text content blocks."""
    content = getattr(reply, "content", reply)
    if isinstance(content, str):
        return content
    return "".join(
        part.get("text", "")
        for part in content
        if isinstance(part, dict) and part.get("type") in (None, "text")
    )


def ask_text(llm: Runnable, prompt: str) -> str:
    """Send one prompt and return the reply text, stripped."""
    return content_text(llm.invoke(prompt)).strip()


def _json_span(text: str) -> str:
    """Keep the outermost {...} block so code fences and prose around it are ignored."""
    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    return match.group(0) if match else text


def ask_json(llm: Runnable, prompt: str, model: type[ModelT], retries: int = 1) -> ModelT:
    """Ask for JSON, validate into `model`, and retry once with the validation error on failure."""
    attempt_prompt = prompt
    last_error = ""
    for _ in range(retries + 1):
        text = ask_text(llm, attempt_prompt)
        try:
            return model.model_validate_json(_json_span(text))
        except ValueError as exc:
            last_error = str(exc)
            attempt_prompt = (
                f"{prompt}\n\nYour previous reply was not valid JSON for the schema. "
                f"Error: {last_error[:300]}\nReply with the JSON object only."
            )
    raise InvalidReply(
        f"{model.__name__}: no valid reply after {retries + 1} attempts ({last_error[:200]})"
    )
