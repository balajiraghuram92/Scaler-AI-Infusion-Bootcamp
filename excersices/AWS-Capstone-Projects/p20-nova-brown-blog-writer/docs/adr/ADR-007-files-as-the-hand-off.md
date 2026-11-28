# ADR-007: Files on disk as the hand-off between Nova, Brown and the human

**Status:** Accepted (27 Nov 2026, fix pass). Not run.

## Context
The site requires that the agents talk only through files and MCP, with no shared database for the local version. A human must be able to read and edit the research before the writer uses it, and every draft must be kept so the review loop can be judged.

## Decision
- `research.md` is written by `nova_compile` (`app/nodes.py`) and rendered by `render_research` (`app/tools/research_file.py`). Each Nova query is one collapsible block; each source shows its id, URL and text.
- `article_000.md`, `article_001.md`, ... are written by Brown's write and edit nodes (`app/nodes_brown.py`). `article.md` is written by `citation_check` (`app/nodes_check.py`) when there is a draft and at least one source.
- Every path goes through `safe_child` (`app/tools/files.py`), which refuses absolute paths and `..` escapes. Nothing is written when there are no sources.

## Alternatives
- Pass the research in memory only: rejected, because a person cannot review it and a crash loses it.
- A database table per run: rejected by the site, and it adds infrastructure the local version does not need.
- Keep the design's earlier "tools write nothing to disk" rule: rejected, because the site makes files the contract. The rule now is "tools write only inside the article folder".

## Consequences
- A person can stop after research, edit `research.md`, and start Brown again.
- The LangGraph state keeps the same text, so tests can check it without disk.
- `.nova/` (hidden intermediate folder from the site) is not created yet: Nova's intermediate files are not written in this version. Open item in `code/README.md`.

## Evidence
Offline: `test_files.py` (paths and version names), `test_article_files.py` (the three files, and no files without sources). Not run on a real folder.
