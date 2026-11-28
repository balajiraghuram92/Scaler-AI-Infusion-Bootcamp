"""AAPL thesis (site 6.2): the code check catches a figure the critic accepted, so a refine round runs. The slip is the
site's: net cash written as $62B, where $62B is cash and net cash is $52B."""

import json
from decimal import Decimal

from app.thesis.facts import SOURCE
from app.thesis.self_refine import run_thesis
from tests.fakes import scripted

ACCEPT = json.dumps({"verdict": "accept", "problems": ""})


def _reply(net_cash: float, thesis: str = "Services mix supports margins.") -> str:
    claims = {key: float(value) for key, value in SOURCE.items()}
    claims["net_cash_bn"] = net_cash
    return json.dumps({"thesis": thesis, "claims": claims})


def test_the_code_check_forces_a_revise_when_the_critic_accepts_a_wrong_figure() -> None:
    replies = [_reply(62.0), ACCEPT, _reply(52.0), ACCEPT]  # draft, critique 1 (accept), refine 1, critique 2
    run = run_thesis(scripted(replies))
    assert run.llm_calls == 4  # without the code check the first critique would end the run after 2 calls
    assert "critique 1: revise" in run.steps
    assert "critique 2: accept" in run.steps
    assert run.claims["net_cash_bn"] == Decimal("52")
    assert run.issues == []


def test_a_clean_draft_is_accepted_in_two_calls() -> None:
    run = run_thesis(scripted([_reply(52.0), ACCEPT]))
    assert run.llm_calls == 2
    assert "critique 1: accept" in run.steps
    assert run.issues == []


def test_a_figure_that_never_matches_stops_after_two_rounds_and_says_so() -> None:
    replies = [_reply(62.0), ACCEPT, _reply(62.0), ACCEPT, _reply(62.0)]
    run = run_thesis(scripted(replies))
    assert run.llm_calls == 5  # draft, then critique and refine in each of the two rounds
    assert run.issues and "net_cash_bn" in run.issues[0]
    assert "error: figures still differ from the source" in run.steps
