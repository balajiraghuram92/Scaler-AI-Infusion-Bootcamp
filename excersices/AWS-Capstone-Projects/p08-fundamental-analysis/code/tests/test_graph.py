"""Graph-level tests: fan-out call counts, fan-in, missing input and failure isolation. Offline, scripted fake."""

import asyncio
import copy
from collections import Counter

from app.graph import build_graph
from tests.fakes import ScriptedFakeChatModel

ONE_EACH = Counter(
    {
        "ratio_analyst": 1,
        "growth_analyst": 1,
        "valuation_analyst": 1,
        "risk_quality_analyst": 1,
        "portfolio_manager": 1,
    }
)


def run(fake: ScriptedFakeChatModel, company: dict) -> dict:
    return asyncio.run(build_graph(fake).ainvoke({"company": company}))


def by_role(view) -> dict:
    return {report.role: report for report in view.reports}


def test_fan_out_runs_each_analyst_once_then_the_pm_once(company_payload, scripted_replies):
    fake = ScriptedFakeChatModel(script=scripted_replies)
    view = run(fake, company_payload)["portfolio"]
    assert Counter(fake.calls) == ONE_EACH
    assert view.complete is True
    assert view.score == 3  # ratio +1, growth +1, valuation 0, risk +1
    assert view.verdict == "constructive"


def test_pm_receives_all_four_analyst_reports(company_payload, scripted_replies):
    fake = ScriptedFakeChatModel(script=scripted_replies)
    view = run(fake, company_payload)["portfolio"]
    pm_prompt = fake.prompts["portfolio_manager"]
    for role in ("ratio_analyst", "growth_analyst", "valuation_analyst", "risk_quality_analyst"):
        assert f"[{role}]" in pm_prompt
    for marker in ("RATIO-NARRATIVE", "GROWTH-NARRATIVE", "VALUATION-NARRATIVE", "RISK-NARRATIVE"):
        assert marker in pm_prompt
    assert len(view.reports) == 4
    assert view.thesis is not None


def test_missing_input_gives_four_error_reports_and_no_llm_calls(scripted_replies):
    fake = ScriptedFakeChatModel(script=scripted_replies)
    view = run(fake, {"ticker": "KCMP"})["portfolio"]  # partial payload
    assert fake.calls == []
    assert [r.status for r in view.reports] == ["error"] * 4
    assert view.verdict == "incomplete"
    assert view.thesis is None


def test_missing_market_data_fails_only_the_valuation_analyst(company_payload, scripted_replies):
    payload = copy.deepcopy(company_payload)
    del payload["market"]
    fake = ScriptedFakeChatModel(script=scripted_replies)
    view = run(fake, payload)["portfolio"]
    reports = by_role(view)
    assert reports["valuation_analyst"].status == "error"
    assert "market data" in str(reports["valuation_analyst"].error)
    assert reports["ratio_analyst"].status == "ok"
    assert "valuation_analyst" not in fake.calls  # no LLM call for a lens that cannot compute
    assert view.verdict == "incomplete"


def test_bad_json_from_one_analyst_is_an_error_report(company_payload, scripted_replies):
    scripted_replies["growth_analyst"] = "Sure! Growth looks great."
    fake = ScriptedFakeChatModel(script=scripted_replies)
    view = run(fake, company_payload)["portfolio"]
    reports = by_role(view)
    assert reports["growth_analyst"].status == "error"
    assert str(reports["growth_analyst"].error).startswith("narrative failed")
    assert reports["ratio_analyst"].status == "ok"
    assert view.verdict == "incomplete"
    assert view.thesis is not None  # the PM still ran on the three ok reports


def test_provider_exception_in_one_analyst_is_isolated(company_payload, scripted_replies):
    fake = ScriptedFakeChatModel(script=scripted_replies, raise_for={"ratio_analyst"})
    view = run(fake, company_payload)["portfolio"]
    reports = by_role(view)
    assert reports["ratio_analyst"].status == "error"
    assert reports["risk_quality_analyst"].status == "ok"
    assert fake.calls.count("ratio_analyst") == 1


def test_pm_provider_failure_keeps_the_rule_based_view(company_payload, scripted_replies):
    fake = ScriptedFakeChatModel(script=scripted_replies, raise_for={"portfolio_manager"})
    view = run(fake, company_payload)["portfolio"]
    assert view.thesis is None
    assert view.pm_error is not None
    assert [r.status for r in view.reports] == ["ok"] * 4
    assert view.verdict == "constructive"
