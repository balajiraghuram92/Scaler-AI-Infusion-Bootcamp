"""The agent's two tools. Each returns (text for the model, citations for the UI).

response_format="content_and_artifact": the model reads the text, and the citations travel on
the ToolMessage as the artifact, so the UI gets clean {title, url, source} dicts.
Do not add `from __future__ import annotations` here: LangChain reads the ToolRuntime
annotation at runtime, and the string form would break it.
"""

import json
from dataclasses import dataclass
from pathlib import Path

from langchain.tools import ToolRuntime, tool

from app.kbshell.run import execute_command


@dataclass(frozen=True)
class TutorContext:
    """Per-request data the tools read. The model never fills these in."""

    sources: tuple[str, ...]


def load_manifest(kb_root: Path) -> dict[str, dict]:
    """raw/ path -> {title, url, source}, used to turn the pages a command read into citations."""
    path = kb_root / "generated" / "corpus_manifest.jsonl"
    if not path.exists():
        return {}
    rows = [json.loads(line) for line in path.open(encoding="utf-8")]
    return {row["path"]: row for row in rows}


def make_tools(retriever, kb_root: Path) -> list:
    """Build the two tools over one retriever and one knowledge-base folder."""
    manifest = load_manifest(kb_root)

    @tool(response_format="content_and_artifact")
    def retrieve_tutor_context(query: str, runtime: ToolRuntime[TutorContext]) -> tuple[str, list[dict]]:
        """Search the documentation with hybrid vector and keyword search, limited to the
        sources the learner selected. Returns the most relevant passages with their title and
        URL. Pass exactly ONE focused query per call. For a comparison, make one call per topic."""
        passages = retriever.search(query, list(runtime.context.sources))
        if not passages:
            return "No passages found in the selected sources. Try other keywords or run_kb_command.", []
        content = json.dumps({"query": query, "passages": passages}, ensure_ascii=False, indent=1)
        citations = [{"title": p["title"], "url": p["url"], "source": p["source"]} for p in passages]
        return content, citations

    @tool(response_format="content_and_artifact")
    def run_kb_command(command: str) -> tuple[str, list[dict]]:
        """Run ONE read-only command inside the knowledge base folder: rg, grep, find, ls,
        `sed -n START,ENDp FILE`, head, cat or wc. Paths are relative to the knowledge base
        root (raw/, wiki/, generated/). No pipes, redirects or chaining. Searches over a
        folder need -m N."""
        result = execute_command(command, kb_root)
        citations = [
            {"title": manifest[p]["title"], "url": manifest[p]["url"], "source": manifest[p]["source"]}
            for p in result.read_paths
            if p in manifest
        ]
        return result.output, citations

    return [retrieve_tutor_context, run_kb_command]
