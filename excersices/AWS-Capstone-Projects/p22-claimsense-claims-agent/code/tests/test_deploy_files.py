"""Static checks on the Dockerfile: no secret values, the policy path matches the Bicep default. Nothing is built here."""

import re
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]


def test_dockerfile_has_no_api_key_and_matches_bicep_policy_path() -> None:
    text = (CODE / "deploy" / "Dockerfile").read_text(encoding="utf-8")
    assert "AZURE_API_KEY=" not in text
    assert "/app/policy.json" in text
    bicep = (CODE / "deploy" / "main.bicep").read_text(encoding="utf-8")
    assert "param policyPath string = '/app/policy.json'" in bicep


def test_dockerfile_runs_the_api_factory_on_port_8000() -> None:
    text = (CODE / "deploy" / "Dockerfile").read_text(encoding="utf-8")
    assert re.search(r"app\.main:create_app.*--factory", text)
    assert "8000" in text
