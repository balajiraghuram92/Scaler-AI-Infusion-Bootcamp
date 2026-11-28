"""DESIGN row 43 (M1, prior claims in 12 months): the repeat-claimant count reads the user's own claims from the
repository and counts earlier claims on the same policy. Run through the motor fraud node after a real graph run."""

import json

from app.graph.deps import Deps
from app.graph.nodes_motor_route import make_motor_fraud
from app.domain.policy import load_policy
from app.store import ClaimRepository
from tests.fakes import FakeDocumentReader
from tests.helpers import FIXTURES, POLICY_PATH, config_for, fake_llm, make_graph, scripted_reply

OTHER_USER = "22222222-2222-4222-8222-222222222222"


def motor(claim_id: str) -> dict:
    claims = json.loads((FIXTURES / "motor_claims.json").read_text(encoding="utf-8"))["claims"]
    return next(claim for claim in claims if claim["claim_id"] == claim_id)


def motor_deps(fx: dict) -> Deps:
    return Deps(llm=fake_llm(scripted_reply(fx)), repo=ClaimRepository(":memory:"),
                policies=load_policy(POLICY_PATH), reader=FakeDocumentReader(fx["reader"]))


def start(graph, deps: Deps, fx: dict) -> None:
    deps.repo.create(claim_id=fx["claim_id"], user_id=fx["user_id"], claim=fx["claim"])
    graph.invoke({"claim_id": fx["claim_id"], "claim": fx["claim"]}, config_for(fx))


def state_of(graph, fx: dict) -> dict:
    return graph.get_state(config_for(fx)).values


def fraud_flags_with_priors(priors: list[tuple[str, str, str]]) -> list[str]:
    """priors: (claim_id, user_id, incident_date). Runs CLM-M1001 once, seeds the priors, then runs motor_fraud."""
    fx = motor("CLM-M1001")
    deps: Deps = motor_deps(fx)
    graph = make_graph(deps)
    start(graph, deps, fx)
    values = state_of(graph, fx)
    for claim_id, user_id, incident_date in priors:
        deps.repo.create(claim_id=claim_id, user_id=user_id, claim={"policy_id": fx["claim"]["policy_id"],
                                                                     "incident_date": incident_date})
    update = make_motor_fraud(deps)(values, config_for(fx))
    return update["fraud_flags"]


def test_two_earlier_claims_within_twelve_months_flag_a_repeat_claimant() -> None:
    flags = fraud_flags_with_priors([
        ("PRIOR-A", "11111111-1111-4111-8111-111111111111", "2025-12-01"),  # 324 days before the 2026-10-21 loss
        ("PRIOR-B", "11111111-1111-4111-8111-111111111111", "2026-03-01"),
    ])
    assert "REPEAT_CLAIMANT" in flags


def test_one_claim_outside_the_window_does_not_count() -> None:
    flags = fraud_flags_with_priors([
        ("PRIOR-A", "11111111-1111-4111-8111-111111111111", "2026-03-01"),
        ("PRIOR-OLD", "11111111-1111-4111-8111-111111111111", "2024-01-01"),  # more than 365 days before the loss
    ])
    assert "REPEAT_CLAIMANT" not in flags


def test_another_users_claims_on_the_same_policy_are_not_counted() -> None:
    flags = fraud_flags_with_priors([
        ("PRIOR-A", OTHER_USER, "2025-12-01"),
        ("PRIOR-B", OTHER_USER, "2026-03-01"),
    ])
    assert "REPEAT_CLAIMANT" not in flags
