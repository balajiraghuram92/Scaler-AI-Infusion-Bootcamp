"""Fixture loaders. Pure file reading: imports only the schemas, so every phase's tests can use them."""
import json
from datetime import date
from pathlib import Path

from app.schemas import FetchedPage

AS_OF = date(2026, 11, 27)  # the fixture is written as of this day; the pages are FICTIONAL
FIXTURES = Path(__file__).parent / "fixtures"
PAGES_DIR = FIXTURES / "pages"


def _public(raw: dict) -> dict:
    return {key: value for key, value in raw.items() if not key.startswith("_")}


def parse_front_matter(text: str) -> tuple[dict[str, str], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("fixture page has no front matter")
    end = lines.index("---", 1)
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip()
    body = "\n".join(lines[end + 1 :]).strip() + "\n"
    return meta, body


def load_pages(directory: Path = PAGES_DIR) -> dict[str, FetchedPage]:
    pages: dict[str, FetchedPage] = {}
    for path in sorted(directory.glob("*.md")):
        meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
        page = FetchedPage(
            url=meta["url"],
            domain=meta["domain"],
            fetched=date.fromisoformat(meta["fetched"]),
            published=date.fromisoformat(meta["published"]),
            text=body,
        )
        pages[page.url] = page
    return pages


def load_search_index() -> dict[str, list[str]]:
    return _public(json.loads((FIXTURES / "search_index.json").read_text(encoding="utf-8")))


def load_replies() -> dict[str, str]:
    raw = _public(json.loads((FIXTURES / "llm_replies.json").read_text(encoding="utf-8")))
    return {key: json.dumps(value) if isinstance(value, dict) else str(value) for key, value in raw.items()}


def load_brief() -> str:
    return (FIXTURES / "brief.txt").read_text(encoding="utf-8").strip()


def load_expected() -> dict[str, str]:
    return _public(json.loads((FIXTURES / "expected_verdicts.json").read_text(encoding="utf-8")))


def load_gold() -> dict:
    return _public(json.loads((FIXTURES / "gold_set.json").read_text(encoding="utf-8")))
