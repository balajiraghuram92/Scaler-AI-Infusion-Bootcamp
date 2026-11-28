"""P0. Config files: trust tiers reject bad input, half-lives reject bad values, the entity profile ignores note keys."""
import json

import pytest

from app.config import DEFAULT_ENTITY, DEFAULT_HALF_LIVES, DEFAULT_TRUST_CONFIG
from app.sources.domains import load_trust_config
from app.sources.freshness import load_half_lives


def test_bundled_trust_tiers_load():
    trust = load_trust_config(DEFAULT_TRUST_CONFIG)
    assert trust.tier_of("regulator.example") == 1
    assert trust.tier_of("nimbuspay.example") == 2
    assert trust.tier_of("forum-chatter.example") == 3


def test_config_rejects_a_domain_listed_in_two_tiers(tmp_path):
    path = tmp_path / "tiers.json"
    path.write_text(json.dumps({"tiers": {"1": ["a.example"], "2": ["a.example"]}}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_trust_config(path)


def test_config_rejects_an_unknown_tier(tmp_path):
    path = tmp_path / "tiers.json"
    path.write_text(json.dumps({"tiers": {"4": ["a.example"]}}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_trust_config(path)


def test_bundled_half_lives_load():
    table, default = load_half_lives(DEFAULT_HALF_LIVES)
    assert table["uptime"] == 90
    assert table["security_incident"] == 730
    assert default == 365


def test_half_life_must_be_a_positive_whole_number(tmp_path):
    path = tmp_path / "fields.json"
    path.write_text(json.dumps({"half_life_days": {"ceo": 0}}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_half_lives(path)


def test_entity_profile_loads_and_ignores_notes():
    from app.config import load_entity

    entity = load_entity(DEFAULT_ENTITY)
    assert entity.name == "NimbusPay"
    assert "nimbuspay-uk.example" in entity.lookalikes
