"""Load fictional policy markdown files (with a front matter block) and the question fixture."""

import json
from pathlib import Path

from app.schemas import Document, QuestionCase


def _split_front_matter(raw: str) -> tuple[dict[str, str], str]:
    """Read a '---' block of 'key: value' lines at the top of the file. Returns (metadata, body)."""
    lines = raw.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("policy file must start with a '---' front matter block")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise ValueError("front matter block is not closed with '---'") from exc
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip()
    return meta, "\n".join(lines[end + 1 :])


def load_policies(folder: Path) -> list[Document]:
    docs: list[Document] = []
    for path in sorted(folder.glob("*.md")):
        meta, body = _split_front_matter(path.read_text(encoding="utf-8"))
        domain = meta.get("domain", "")
        if not domain:
            raise ValueError(f"{path.name}: front matter needs a 'domain' line")
        title = next((ln[2:].strip() for ln in body.splitlines() if ln.startswith("# ")), path.stem)
        docs.append(Document(doc_id=path.stem, title=title, domain=domain, text=body.strip()))
    if not docs:
        raise ValueError(f"no .md policies found in {folder}")
    return docs


def load_question(path: Path) -> QuestionCase:
    return QuestionCase.model_validate(json.loads(path.read_text(encoding="utf-8")))
