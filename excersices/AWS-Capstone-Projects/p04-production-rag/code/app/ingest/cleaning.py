"""Text cleaning after extraction. Each rule fixes one defect the course lists (Module 5).

- normalise_text: NFKC (ligatures, full-width digits), hyphen line breaks, one rupee form, page footers.
- strip_repeated_lines: a line that repeats on most pages (a header or footer) is removed.
- csv_row_to_text: a CSV row becomes "column: value" pairs, so an embedding model can read the columns.
"""

import re
import unicodedata
from collections import Counter

_HYPHEN_BREAK = re.compile(r"(?<=[a-z])-\n(?=[a-z])")
_RUPEE = re.compile(r"(?:Rs\.?|INR|₹)\s?(\d[\d,]*(?:\.\d+)?)")
_PAGE_FOOTER = re.compile(r"(?m)^Page \d+ of \d+[ \t]*\n?")


def normalise_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = _HYPHEN_BREAK.sub("", text)
    text = _RUPEE.sub(lambda m: "₹" + m.group(1).replace(",", ""), text)
    return _PAGE_FOOTER.sub("", text)


_PAGE_COUNTER = re.compile(r"\bPage \d+ of \d+\b")


def _shape(line: str) -> str:
    """Only page counters are blanked, so 'Page 2 of 7' and 'Page 3 of 7' compare equal. Other digits
    count: 'Rule 1' and 'Rule 2' are different lines, and must not be removed as one repeated footer."""
    return _PAGE_COUNTER.sub("Page # of #", line.strip())


def strip_repeated_lines(pages: list[str], min_share: float = 0.5, max_len: int = 80) -> list[str]:
    if len(pages) < 2:
        return list(pages)
    counts: Counter[str] = Counter()
    for page in pages:
        counts.update({_shape(line) for line in page.splitlines() if line.strip() and len(line.strip()) <= max_len})
    repeated = {shape for shape, n in counts.items() if n / len(pages) >= min_share}
    cleaned: list[str] = []
    for page in pages:
        kept = [line for line in page.splitlines() if _shape(line) not in repeated or not line.strip()]
        cleaned.append("\n".join(kept).strip())
    return cleaned


def csv_row_to_text(headers: list[str], row: list[str]) -> str:
    if len(headers) != len(row):
        raise ValueError(f"row has {len(row)} values but the header has {len(headers)} columns")
    return "; ".join(f"{name.strip()}: {value.strip()}" for name, value in zip(headers, row))
