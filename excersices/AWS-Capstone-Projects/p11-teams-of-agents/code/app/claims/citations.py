"""Policy-matcher citation rule: every finding names an existing clause and an existing invoice item."""

from typing import Any

from app.core.citations import check_cited


def validate_citations(findings: list[dict[str, Any]], clause_ids: set[str], item_ids: set[str]) -> None:
    for finding in findings:
        item = str(finding.get("item_id", ""))
        check_cited(f"finding on item {item!r}", finding.get("clause_id"), clause_ids)
        check_cited("finding item", item, item_ids)
