"""Quote handling for the vendor checks.

A quote is cut from the hit text, so it is verbatim by construction. is_verbatim stays as the guard
for any quote that comes from somewhere else later, such as a model reply.
"""

from __future__ import annotations


def sentence_with(text: str, phrase: str) -> str | None:
    """The sentence that holds the phrase, cut from the text. None when the phrase is not there word for word."""
    at = text.find(phrase)
    if at < 0:
        return None
    after = at + len(phrase)
    start = max(text.rfind(".", 0, at), text.rfind("\n", 0, at)) + 1
    ends = [i for i in (text.find(".", after), text.find("\n", after)) if i != -1]
    end = min(ends) + 1 if ends else len(text)
    return text[start:end].strip()


def is_verbatim(quote: str, text: str) -> bool:
    return bool(quote) and quote in text
