"""Fakes for the document reader. Offline: no PDF, no LLM. The production reader would call the model on the PDF."""

from typing import Any


class FakeDocumentReader:
    """Returns the scripted fields for each document id. Unknown ids raise KeyError, so a typo fails loudly."""

    def __init__(self, scripted: dict[str, dict[str, Any]]) -> None:
        self._scripted = scripted

    def read(self, doc: dict[str, Any]) -> dict[str, Any]:
        return dict(self._scripted[doc["doc_id"]])
