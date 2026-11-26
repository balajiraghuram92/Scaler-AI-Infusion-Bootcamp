"""Parse LLM text into a Pydantic model. JSON text path, so offline fakes and live models share it."""
import json
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

ModelT = TypeVar("ModelT", bound=BaseModel)

_CODE_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def parse_json_model(text: str, model: type[ModelT]) -> ModelT | None:
    """Return the validated model, or None when the text is not valid JSON for it."""
    cleaned = _CODE_FENCE.sub("", (text or "").strip())
    try:
        return model.model_validate(json.loads(cleaned))
    except (json.JSONDecodeError, ValidationError, TypeError):
        return None
