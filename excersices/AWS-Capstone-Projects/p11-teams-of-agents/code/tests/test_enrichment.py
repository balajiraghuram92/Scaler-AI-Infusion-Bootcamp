"""Underwriting enrichment: checks run together, a slow check becomes a note, and credit follows the state rule."""

import asyncio

from app.claims.enrichment import enrich_application

APP_TX = {"applicant_id": "A-1", "license_number": "TX-55", "address": "1 Elm St, Austin", "state": "TX"}
APP_CA = {**APP_TX, "state": "CA"}


def provider(result, delay=0.0):
    async def check(application):
        await asyncio.sleep(delay)
        return result

    return check


def test_results_come_back_in_the_order_the_checks_were_given():
    providers = {
        "driving": provider({"violations_3y": 1}),
        "credit": provider({"insurance_score": 742}),
        "property": provider({"estimated_value": 615000}),
    }
    out = asyncio.run(enrich_application(APP_TX, providers, timeout_s=1.0))
    assert list(out) == ["driving", "credit", "property"]
    assert out["credit"] == {"insurance_score": 742}


def test_a_slow_check_becomes_a_manual_review_note_and_the_others_still_finish():
    providers = {"driving": provider({"ok": 1}), "property": provider({"estimated_value": 1}, delay=0.5)}
    out = asyncio.run(enrich_application(APP_TX, providers, timeout_s=0.05))
    assert out["driving"] == {"ok": 1}
    assert out["property"]["status"].startswith("unavailable")


def test_credit_is_skipped_where_the_state_rule_forbids_it():
    providers = {"driving": provider({"ok": 1}), "credit": provider({"insurance_score": 742})}
    out = asyncio.run(enrich_application(APP_CA, providers, timeout_s=1.0))
    assert out["credit"] == {"status": "skipped: not permitted in CA"}


def test_the_rule_is_config_not_code():
    providers = {"credit": provider({"insurance_score": 742})}
    out = asyncio.run(enrich_application(APP_CA, providers, timeout_s=1.0, allowed={"CA": True}))
    assert out["credit"] == {"insurance_score": 742}
