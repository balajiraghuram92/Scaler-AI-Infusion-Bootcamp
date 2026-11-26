"""Citation validator: the LLM may only cite clauses that were retrieved for this claim."""

from collections.abc import Iterable


class CitationError(ValueError):
    """The coverage verdict cites nothing usable."""


class UnknownClauseError(CitationError):
    """The verdict cites a clause id that was not in the retrieved set."""


def assert_cited(cited: Iterable[str], retrieved: set[str]) -> None:
    """Fail closed: any id outside the retrieved set raises, so the claim goes to review."""
    cited_list = list(cited)
    if not cited_list:
        raise CitationError("no clause cited")
    unknown = sorted({clause_id for clause_id in cited_list if clause_id not in retrieved})
    if unknown:
        raise UnknownClauseError(f"clause ids not retrieved: {unknown}")
