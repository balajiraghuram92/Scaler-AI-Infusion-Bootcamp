"""Document reading as an interface. Production reader: an LLM call over the PDF (not written). Tests: a fake.

A reader turns one document into a partial dict of MotorFacts fields. read_motor_facts merges the partials. Two
documents that give different values for the same field raise ExtractionError (422 at the API), so a contradiction
is never silently overwritten. Fraud signals are not extraction errors: the FIR date is kept as its own field.
"""

from typing import Any, Protocol

from pydantic import ValidationError

from app.domain.extract import ExtractionError
from app.schemas_motor import MotorFacts


class DocumentReader(Protocol):
    def read(self, doc: dict[str, Any]) -> dict[str, Any]:
        """Return the MotorFacts fields found in this one document. Keys absent from the document are left out."""
        ...


def read_motor_facts(reader: DocumentReader, documents: list[dict[str, Any]]) -> MotorFacts:
    merged: dict[str, Any] = {}
    for doc in documents:
        for key, value in reader.read(doc).items():
            if key in merged and merged[key] != value:
                raise ExtractionError(f"documents disagree on {key}")
            merged[key] = value
    try:
        return MotorFacts.model_validate(merged)
    except ValidationError as exc:
        raise ExtractionError("motor facts are missing or malformed") from exc
