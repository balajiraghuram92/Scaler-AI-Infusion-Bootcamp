"""Step 2a: clean one markdown page, and read its title and public URL.

Removes licence comments, doc-builder tags ([[autodoc]], <Tip>) and mkdocs ':::' lines.
Everything inside a ``` code fence is kept as written, so a '<div>' in an example survives.
"""

import re
from pathlib import Path

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
NOISE_LINE_RE = re.compile(r"^\s*(</?[A-Za-z][^>]*>|\[\[[^\]]+\]\].*|:::\s.*)\s*$")


def is_fence(line: str) -> bool:
    """True for a line that opens or closes a ``` code fence."""
    return line.lstrip().startswith("```")


def clean_markdown(text: str) -> str:
    """Drop comment blocks and noise lines outside code fences; collapse blank runs."""
    out: list[str] = []
    in_fence = False
    in_comment = False
    for line in text.splitlines():
        if is_fence(line):
            in_fence = not in_fence
            out.append(line)
            continue
        if in_fence:
            out.append(line)
            continue
        if in_comment:
            in_comment = "-->" not in line
            continue
        if line.lstrip().startswith("<!--"):
            in_comment = "-->" not in line
            continue
        if NOISE_LINE_RE.match(line):
            continue
        out.append(line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()


def page_title(text: str, path: Path) -> str:
    """The first '# ' heading outside code fences, else a title made from the file name."""
    in_fence = False
    for line in text.splitlines():
        if is_fence(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = HEADING_RE.match(line)
        if match and len(match.group(1)) == 1:
            return match.group(2).strip()
    return path.stem.replace("_", " ").replace("-", " ").title()


def page_url(source: str, relative: str, url_base: str) -> str:
    """Public URL of a page. Hugging Face drops the extension; the mkdocs site ends folders in '/'."""
    slug = re.sub(r"\.mdx?$", "", relative)
    if source == "openai_agents":
        slug = re.sub(r"(^|/)index$", "", slug)
        return url_base + (slug + "/" if slug else "")
    if slug == "index":
        return url_base
    return url_base + slug
