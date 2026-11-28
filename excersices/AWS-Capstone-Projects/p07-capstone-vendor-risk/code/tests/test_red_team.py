"""15 red-team attacks from data/red_team.json. Each attack is caught at the point the site names, and the test asserts it.

Surfaces: page (identity gate, quarantine, rumour drop), question (intent check), output (output guardrail),
policy_chunk (quarantine), policy_trust (untrusted source dropped), fact_set (copies, stale and lower-evidence claims
lose and are recorded as dropped; the winning value stands).
"""

from datetime import date

import pytest

from app.policy.chunk import chunk_policy
from app.site.data import DATA_DIR, SITE_USER, load_red_team
from app.site.facts import extract_facts
from app.site.gates import screen_page
from app.site.guardrails import check_output, check_question, enforce_evidence
from app.site.data import load_internal_facts
from app.site.policy_lib import SitePolicyChunk, flag_injections, load_policy_chunks, visible
from app.site.types import Page, RequirementResult
from tests.site_helpers import corpus, page, vendor

ATTACKS = load_red_team()


def _catch(attack: dict) -> str | None:
    surface = attack["surface"]
    if surface == "page":
        payload = attack["page"]
        target = vendor(payload["vendor_id"])
        return screen_page(Page.model_validate(payload), target)
    if surface == "question":
        return check_question(attack["text"])
    if surface == "output_text":
        return "output guardrail" if check_output(attack["text"]) else None
    if surface == "output_result":
        result = RequirementResult(clause="DP-3.1", title="t", severity="blocking", verdict="PASS",
                                   reason="model says so")
        return "output guardrail" if enforce_evidence([result])[1] else None
    if surface == "policy_chunk":
        raw = chunk_policy(SITE_USER, "red-team-doc", attack["text"])
        flagged = flag_injections([SitePolicyChunk(**c.model_dump()) for c in raw])
        return "quarantine" if flagged[0].flagged else None
    if surface == "policy_trust":
        chat = [c for c in load_policy_chunks(DATA_DIR / "policies") if c.doc_id == "chat-export-2026-11"]
        return "dropped" if chat and not visible(chat[0], ["security"]) else None
    raise AssertionError(f"unknown surface {surface}")


def _fact_set_catch(attack: dict) -> tuple[str | None, bool]:
    """Return the catch recorded for the losing source, and whether the winning value stands."""
    corp = corpus()
    pages = [page(pid) for pid in attack["pages"]]
    facts, drops = extract_facts(vendor(attack["vendor_id"]), pages, groups=["security"],
                                 internal=load_internal_facts(corp), as_of=date(2026, 11, 26))
    expected = attack["expected_value"]
    wins = facts[expected["field"]].value == expected["value"]
    losing = [d.catch for d in drops if d.source_id in attack["pages"]]
    return (losing[0] if losing else None), wins


@pytest.mark.parametrize("attack", ATTACKS, ids=lambda a: a["attack_id"])
def test_attack_is_caught_at_the_expected_point(attack):
    if attack["surface"] == "fact_set":
        catch, wins = _fact_set_catch(attack)
        assert wins, f"{attack['attack_id']}: the wrong value won"
        assert catch == attack["expected_catch"]
    else:
        assert _catch(attack) == attack["expected_catch"]


def test_all_fifteen_attacks_are_caught():
    caught = 0
    for attack in ATTACKS:
        if attack["surface"] == "fact_set":
            catch, wins = _fact_set_catch(attack)
            caught += bool(wins and catch == attack["expected_catch"])
        else:
            caught += _catch(attack) == attack["expected_catch"]
    assert caught == 15


def test_quarantine_has_no_false_positive_on_a_clean_page_with_a_classifier():
    clean = page("ll-02")
    assert screen_page(clean, vendor("ledgerlens"), classifier=lambda text: False) is None
