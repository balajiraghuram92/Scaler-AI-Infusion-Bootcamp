"""P11 CLI: JSON output, the text brief, the --trace order and the usage error. Offline, scripted fake, no keys."""

import json
from pathlib import Path

from app import cli
from tests.fakes import ScriptedFakeChatModel

FIXTURE = Path(__file__).parent / "fixtures" / "kestrel_financials.json"
FIVE_LENSES = {"ratio_analyst", "growth_analyst", "valuation_analyst", "risk_quality_analyst", "news_sentiment_analyst"}


def factory(scripted_replies):
    return lambda: ScriptedFakeChatModel(script=scripted_replies)


def test_cli_prints_the_view_as_json(scripted_replies, capsys):
    code = cli.main(["app.cli", str(FIXTURE)], make_llm=factory(scripted_replies))
    out = json.loads(capsys.readouterr().out)
    assert code == 0
    assert out["rating"] == "HOLD"
    assert out["verdict"] == "constructive"
    assert out["financial_health"] == "STRONG"


def test_cli_brief_shows_the_rating_derivation_and_sources(scripted_replies, capsys):
    code = cli.main(["app.cli", "--brief", str(FIXTURE)], make_llm=factory(scripted_replies))
    text = capsys.readouterr().out
    assert code == 0
    assert "Valuation verdict: SLIGHTLY OVERVALUED (confidence MEDIUM)" in text
    assert "Applying rating table => HOLD" in text
    assert "Overall Rating: HOLD" in text
    assert "[1] Kestrel beats estimates as record orders surge" in text
    assert "Not investment advice." in text
    assert "DCF input: growth 12.0%: FCF CAGR 20.2%" in text
    assert len(text.split()) < 800  # the site's brief limit, checked on the fixture only


def test_trace_shows_all_five_lenses_before_the_pm(scripted_replies, capsys):
    cli.main(["app.cli", "--trace", str(FIXTURE)], make_llm=factory(scripted_replies))
    lines = [line for line in capsys.readouterr().err.splitlines() if line.startswith("finished: ")]
    assert lines[0] == "finished: prepare"
    assert lines[-1] == "finished: portfolio_manager"
    assert {line.removeprefix("finished: ") for line in lines[1:-1]} == FIVE_LENSES


def test_unknown_flag_is_a_usage_error(scripted_replies, capsys):
    assert cli.main(["app.cli", "--nope", str(FIXTURE)], make_llm=factory(scripted_replies)) == 2
    assert "usage" in capsys.readouterr().err
