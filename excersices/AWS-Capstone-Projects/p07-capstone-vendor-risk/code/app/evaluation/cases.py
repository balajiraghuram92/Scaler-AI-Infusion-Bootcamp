"""Loads the FICTIONAL vendor cases from code/tests/fixtures/vendors/. Offline: no network, no keys.

Each case is two files: <slug>.json (the vendor, the expected risk level and the expected check verdicts)
and <slug>.hits.json (the search hits, keyed by check_id). The loader turns the hits into a StubSearchClient.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.research.catalog import check_query, load_checks
from app.research.search import StubSearchClient
from app.schemas import SearchHit, Vendor

DEFAULT_DIR = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "vendors"
CheckVerdict = Literal["verified", "contradicted", "unknown"]


class VendorFixture(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fictional: Literal[True]
    vendor: Vendor
    expected_risk_level: Literal["low", "medium", "high"]
    expected_check_verdicts: dict[str, CheckVerdict]
    hits_file: str


class HitsFixture(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fictional: Literal[True]
    hits: dict[str, list[SearchHit]]


@dataclass(frozen=True)
class Case:
    case_id: str
    vendor: Vendor
    expected_risk_level: str
    expected_check_verdicts: dict[str, str]
    hits_by_check: dict[str, list[SearchHit]]

    def search_client(self) -> StubSearchClient:
        """A stub keyed by the exact query each check will send for this vendor."""
        return StubSearchClient(
            {check_query(self.vendor, spec): self.hits_by_check.get(spec.check_id, []) for spec in load_checks()}
        )


def load_case(path: Path) -> Case:
    fixture = VendorFixture.model_validate_json(path.read_text(encoding="utf-8"))
    hits_path = path.parent / fixture.hits_file
    hits = HitsFixture.model_validate_json(hits_path.read_text(encoding="utf-8"))
    known = {spec.check_id for spec in load_checks()}
    unknown = sorted(set(hits.hits) - known)
    if unknown:
        raise ValueError(f"{hits_path.name}: unknown check ids {', '.join(unknown)}")
    if set(fixture.expected_check_verdicts) != known:
        raise ValueError(f"{path.name}: expected_check_verdicts must name every check exactly once")
    return Case(
        case_id=path.stem,
        vendor=fixture.vendor,
        expected_risk_level=fixture.expected_risk_level,
        expected_check_verdicts=dict(fixture.expected_check_verdicts),
        hits_by_check=hits.hits,
    )


def load_cases(directory: Path = DEFAULT_DIR) -> list[Case]:
    """Every vendor case in the folder, in filename order. Hits files are read through their vendor file."""
    paths = sorted(p for p in directory.glob("*.json") if not p.name.endswith(".hits.json"))
    return [load_case(path) for path in paths]
