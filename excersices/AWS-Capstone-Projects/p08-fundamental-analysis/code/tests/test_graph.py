"""Graph-level tests: fan-out call counts, fan-in, rating, missing input and failure isolation. Offline, scripted fake.

P9 added the news lens (five analysts). P10 added the rating, so the PM now sees it.
"""

import asyncio
import copy
from collections import Counter

from app.graph import build_graph
from tests.fakes import ScriptedFakeChatModel

LENSES = ("ratio_analyst", "growth_analyst", "valuation_analyst", "risk_quality_analyst", "news_sentiment_analyst")
ONE_EACH = Counter({role: 1 for role in LENSES} | {"portfolio_manager": 1})


def run(fake: ScriptedFakeChatModel, company: dict) -> dict:
    return asyncio.run(build_graph(fake).ainvoke({"company": company}))


def by_role(view) -> dict:
    return {report.role: report for report in view.reports}


def test_fan_out_runs_each_analyst_once_then_the_pm_once(company_payload, scripted_replies):
    fake = ScriptedFakeChatModel(script=scripted_replies)
    view = run(fake, company_payload)["portfolio"]
    assert Counter(fake.calls) == ONE_EACH
    assert view.complete is True
    assert view.score == 3  # ratio +1, growth +1, valuation 0, risk +1, news 0
    assert view.verdict == "constructive"
    assert view.rating == "HOLD"  # SLIGHTLY OVERVALUED (combined) x LOW risk


def test_pm_receives_all_five_reports_and_the_rating(company_payload, scripted_replies):
    fake = ScriptedFakeChatModel(script=scripted_replies)
    view = run(fake, company_payload)["portfolio"]
    pm_prompt = fake.prompts["portfolio_manager"]
    for role in LENSES:
        assert f"[{role}]" in pm_prompt
    for marker in ("RATIO-NARRATIVE", "GROWTH-NARRATIVE", "VALUATION-NARRATIVE", "RISK-NARRATIVE", "NEWS-NARRATIVE"):
        assert marker in pm_prompt
    assert "Rating (set by the rating table): HOLD" in pm_prompt
    assert len(view.reports) == 5
    assert view.thesis is not None


def test_each_lens_prompt_shows_only_its_own_metrics(company_payload, scripted_replies):
    """Site bug 3: sections must use only their own data. The ratio prompt must not carry DCF numbers."""
    fake = ScriptedFakeChatModel(script=scripted_replies)
    run(fake, company_payload)
    assert "- dcf_base_per_share:" in fake.prompts["valuation_analyst"]
    assert "- dcf_base_per_share:" not in fake.prompts["ratio_analyst"]
    assert "- avg_score:" in fake.prompts["news_sentiment_analyst"]
    assert "- avg_score:" not in fake.prompts["risk_quality_analyst"]


def test_missing_input_gives_five_error_reports_and_no_llm_calls(scripted_replies):
    fake = ScriptedFakeChatModel(script=scripted_replies)
    view = run(fake, {"ticker": "KCMP"})["portfolio"]  # partial payload
    assert fake.calls == []
    assert [r.status for r in view.reports] == ["error"] * 5
    assert view.verdict == "incomplete"
    assert view.rating is None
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
    assert reports["news_sentiment_analyst"].status == "ok"
    assert "valuation_analyst" not in fake.calls  # no LLM call for a lens that cannot compute
    assert view.verdict == "incomplete"
    assert view.rating is None  # no rating for an incomplete view


def test_missing_peers_fails_only_the_valuation_analyst(company_payload, scripted_replies):
    payload = copy.deepcopy(company_payload)
    del payload["peers"]
    fake = ScriptedFakeChatModel(script=scripted_replies)
    view = run(fake, payload)["portfolio"]
    assert by_role(view)["valuation_analyst"].status == "error"
    assert "peer multiples" in str(by_role(view)["valuation_analyst"].error)


def test_no_news_fails_only_the_news_analyst(company_payload, scripted_replies):
    payload = copy.deepcopy(company_payload)
    payload["news"] = []
    fake = ScriptedFakeChatModel(script=scripted_replies)
    view = run(fake, payload)["portfolio"]
    assert by_role(view)["news_sentiment_analyst"].status == "error"
    assert by_role(view)["valuation_analyst"].status == "ok"
    assert view.rating is None


def test_bad_json_from_one_analyst_is_an_error_report(company_payload, scripted_replies):
    scripted_replies["growth_analyst"] = "Sure! Growth looks great."
    fake = ScriptedFakeChatModel(script=scripted_replies)
    view = run(fake, company_payload)["portfolio"]
    reports = by_role(view)
    assert reports["growth_analyst"].status == "error"
    assert str(reports["growth_analyst"].error).startswith("narrative failed")
    assert reports["ratio_analyst"].status == "ok"
    assert view.verdict == "incomplete"
    assert view.thesis is not None  # the PM still ran on the four ok reports


def test_provider_exception_in_one_analyst_is_isolated(company_payload, scripted_replies):
    fake = ScriptedFakeChatModel(script=scripted_replies, raise_for={"ratio_analyst"})
    view = run(fake, company_payload)["portfolio"]
    reports = by_role(view)
    assert reports["ratio_analyst"].status == "error"
    assert reports["risk_quality_analyst"].status == "ok"
    assert fake.calls.count("ratio_analyst") == 2  # first call plus one retry (27 Nov: analysts.MAX_ATTEMPTS)


def test_pm_provider_failure_keeps_the_rule_based_view(company_payload, scripted_replies):
    fake = ScriptedFakeChatModel(script=scripted_replies, raise_for={"portfolio_manager"})
    view = run(fake, company_payload)["portfolio"]
    assert view.thesis is None
    assert view.pm_error is not None
    assert [r.status for r in view.reports] == ["ok"] * 5
    assert view.verdict == "constructive"
    assert view.rating == "HOLD"  # the rating is rule-based, so it survives a failed thesis call
