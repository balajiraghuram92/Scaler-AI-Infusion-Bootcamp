"""Minimal HTML to Markdown. Keeps h1 to h6 headings and paragraph text; drops script, style and head."""

from html.parser import HTMLParser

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
