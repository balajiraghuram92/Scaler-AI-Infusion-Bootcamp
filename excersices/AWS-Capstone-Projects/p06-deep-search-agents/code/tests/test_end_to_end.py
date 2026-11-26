"""Whole run on the fictional fixture: status, report sections, and two runs with separate deps that agree."""
import asyncio

import pytest

from app.run import run_research
from tests.fakes import make_deps


def test_full_run_produces_every_report_section(brief):
    result = asyncio.run(run_research(brief, make_deps()))
    report = result.report_md
    assert result.status == "complete"
    assert result.stop_reasons == []
    for heading in (
        "## Verdicts (computed in code)",
        "## Narrative (written by the model",
        "## Conflicts kept",
        "## Sources",
        "## Budget and checks",
    ):
        assert heading in report
    assert "| c3 | 1.5% | **contradicted** |" in report
    assert "superseded by" in report
    assert "Two checks are verified" in report
    assert result.searches == 4
    assert result.pages == 6


def test_two_runs_with_separate_deps_agree(brief):
    first = asyncio.run(run_research(brief, make_deps()))
    second = asyncio.run(run_research(brief, make_deps()))
    assert [v.model_dump() for v in first.verdicts] == [v.model_dump() for v in second.verdicts]
    assert first.report_md == second.report_md


def test_an_empty_brief_is_rejected(deps):
    with pytest.raises(ValueError):
        asyncio.run(run_research("   ", deps))
