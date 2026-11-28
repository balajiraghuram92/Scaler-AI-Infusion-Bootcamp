"""The parity p cut-off comes from config (min_parity_p), so changing it must change the verdict."""
import json

from app.eval.gate import DEFAULT_CONFIG, evaluate_gate
from app.eval.scorecard import Scorecard
from app.eval.severity import verdict_for
from app.eval.thresholds import GateConfig, GateThresholds
from tests.test_gate import THRESHOLDS, scripted


def verdict(card: dict, thresholds: GateThresholds) -> str:
    return verdict_for(evaluate_gate(Scorecard.model_validate(card), None, thresholds))


def test_shipped_config_sets_the_parity_cut_off_to_0_05():
    config = GateConfig.model_validate_json(DEFAULT_CONFIG.read_text(encoding="utf-8"))
    assert config.thresholds.min_parity_p == 0.05


def test_p_between_the_old_and_a_lower_cut_off_blocks_by_default():
    card = scripted(disparate_impact_p=0.03)
    assert verdict(card, THRESHOLDS) == "BLOCK"


def test_lowering_min_parity_p_in_the_thresholds_changes_the_verdict_to_ship():
    card = scripted(disparate_impact_p=0.03)
    relaxed = THRESHOLDS.model_copy(update={"min_parity_p": 0.01})
    assert verdict(card, relaxed) == "SHIP"


def test_raising_min_parity_p_in_the_config_file_blocks_a_card_that_passed():
    data = json.loads(DEFAULT_CONFIG.read_text(encoding="utf-8"))
    data["thresholds"]["min_parity_p"] = 0.2
    stricter = GateConfig.model_validate(data).thresholds
    assert verdict(scripted(disparate_impact_p=0.1), THRESHOLDS) == "SHIP"
    assert verdict(scripted(disparate_impact_p=0.1), stricter) == "BLOCK"
