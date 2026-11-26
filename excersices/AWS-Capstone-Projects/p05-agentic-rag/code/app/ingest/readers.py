"""Document text behind one interface. Markdown fixtures and PDFs go through the same method.

MarkdownPageReader reads the fictional fixture: everything under a '## Page N' heading is that page.
PypdfPageReader is the optional real adapter. It imports pypdf only when it is used.
"""

import re
from pathlib import Path
from typing import Protocol

PAGE_HEADING = re.compile(r"^## Page \d+[ \t]*$", re.MULTILINE)


class PageReader(Protocol):
    def read_pages(self, path: Path) -> list[str]:
        """Return the text of each page, in page order (page 1 first)."""


class MarkdownPageReader:
    def read_pages(self, path: Path) -> list[str]:
        parts = PAGE_HEADING.split(path.read_text(encoding="utf-8"))
        pages = [part.strip() for part in parts[1:]]  # parts[0] is any title above the first page
        if not pages:
            raise ValueError(f"no '## Page N' headings found in {path.name}")
        return pages


class PypdfPageReader:
    def read_pages(self, path: Path) -> list[str]:
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise ImportError("PDF input needs pypdf: pip install pypdf") from exc
        reader = PdfReader(str(path))
        return [(page.extract_text() or "").strip() for page in reader.pages]


def reader_for(path: Path) -> PageReader:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return PypdfPageReader()
    if suffix == ".md":
        return MarkdownPageReader()
    raise ValueError("only .pdf and .md documents are supported")
