"""Text cleaning and HTML-to-Markdown conversion before chunking."""

import re
import unicodedata
from collections import Counter
from html.parser import HTMLParser

_HYPHEN_BREAK = re.compile(r"(?<=[a-z])-\n(?=[a-z])")
_RUPEE = re.compile(r"(?:Rs\.?|INR|₹)\s?(\d[\d,]*(?:\.\d+)?)")
_PAGE_FOOTER = re.compile(r"(?m)^Page \d+ of \d+[ \t]*\n?")
_PAGE_COUNTER = re.compile(r"\bPage \d+ of \d+\b")


def normalise_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = _HYPHEN_BREAK.sub("", text)
    text = _RUPEE.sub(lambda m: "₹" + m.group(1).replace(",", ""), text)
    return _PAGE_FOOTER.sub("", text)


def _shape(line: str) -> str:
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


_SKIP = {"script", "style", "head"}
_HEADINGS = {"h1": "#", "h2": "##", "h3": "###", "h4": "####", "h5": "#####", "h6": "######"}
_BLOCK = {"p", "li", "div", "br", "tr", "section", "article"}


class _Collector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._text: list[str] = []
        self._skip_depth = 0
        self._prefix: str | None = None

    def _flush(self) -> None:
        text = " ".join("".join(self._text).split())
        self._text = []
        if not text:
            return
        self.parts.append(f"{self._prefix} {text}\n\n" if self._prefix else f"{text}\n\n")

    def finish(self) -> str:
        self._flush()
        return "".join(self.parts)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _SKIP:
            self._skip_depth += 1
        elif tag in _HEADINGS:
            self._flush()
            self._prefix = _HEADINGS[tag]
        elif tag in _BLOCK:
            self._flush()

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP:
            self._skip_depth = max(0, self._skip_depth - 1)
        elif tag in _HEADINGS:
            self._flush()
            self._prefix = None
        elif tag in _BLOCK:
            self._flush()

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            self._text.append(data)


def html_to_markdown(raw: str) -> str:
    collector = _Collector()
    collector.feed(raw)
    collector.close()
    return collector.finish()
