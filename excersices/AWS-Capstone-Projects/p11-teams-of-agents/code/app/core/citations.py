"""Citation check shared by both packages: a claim must name an id that exists in the source."""


class CitationError(ValueError):
    """A finding or argument has no citation, or cites an id that is not in the source."""


def check_cited(label: str, cited: str | None, known: set[str]) -> str:
    if cited is None or not str(cited).strip():
        raise CitationError(f"{label}: no citation")
    if cited not in known:
        raise CitationError(f"{label}: cites unknown id {cited!r}")
    return cited
