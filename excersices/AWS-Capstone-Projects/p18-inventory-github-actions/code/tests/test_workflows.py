"""Offline checks on the two workflow files. PyYAML parses them. No Azure or GitHub calls are made.

YAML 1.1 (which PyYAML follows) reads the bare key `on` as the boolean True. GitHub reads it as the text "on".
triggers() accepts both, so the tests work whichever way the key is parsed.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
import yaml

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"
GUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")


def load(name: str) -> dict[str, Any]:
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


def triggers(doc: dict[str, Any]) -> dict[str, Any]:
    return doc["on"] if "on" in doc else doc[True]


def all_steps(doc: dict[str, Any]) -> list[dict[str, Any]]:
    return [step for job in doc["jobs"].values() for step in job["steps"]]


def login_steps(doc: dict[str, Any]) -> list[dict[str, Any]]:
    return [step for step in all_steps(doc) if str(step.get("uses", "")).startswith("azure/login@")]


@pytest.mark.parametrize("name", ["deploy.yml", "destroy.yml"])
def test_file_parses_and_has_a_name_and_jobs(name):
    doc = load(name)

    assert doc["name"]
    assert doc["jobs"]


def test_deploy_runs_on_push_to_main():
    assert triggers(load("deploy.yml"))["push"]["branches"] == ["main"]


def test_deploy_requests_an_oidc_token():
    assert load("deploy.yml")["permissions"]["id-token"] == "write"


def test_deploy_logs_in_with_azure_login_using_secret_names_only():
    steps = login_steps(load("deploy.yml"))

    assert len(steps) == 1
    with_block = steps[0]["with"]
    assert with_block["client-id"] == "${{ secrets.AZURE_CLIENT_ID }}"
    assert with_block["tenant-id"] == "${{ secrets.AZURE_TENANT_ID }}"
    assert with_block["subscription-id"] == "${{ secrets.AZURE_SUBSCRIPTION_ID }}"


def test_deploy_smoke_tests_the_health_endpoint():
    text = (WORKFLOWS / "deploy.yml").read_text(encoding="utf-8")

    assert "curl" in text
    assert "/health" in text


def test_destroy_is_manual_with_a_required_confirm_input():
    doc = load("destroy.yml")

    assert "workflow_dispatch" in triggers(doc)
    confirm = triggers(doc)["workflow_dispatch"]["inputs"]["confirm"]
    assert confirm["required"] is True


def test_destroy_requests_an_oidc_token():
    assert load("destroy.yml")["permissions"]["id-token"] == "write"


def test_destroy_checks_the_confirmation_before_login_and_delete():
    steps = load("destroy.yml")["jobs"]["destroy"]["steps"]

    assert "CONFIRM" in steps[0]["env"]
    assert "destroy" in steps[0]["run"]
    login_index = next(i for i, s in enumerate(steps) if str(s.get("uses", "")).startswith("azure/login@"))
    delete_index = next(i for i, s in enumerate(steps) if "az group delete" in str(s.get("run", "")))
    assert 0 < login_index < delete_index


@pytest.mark.parametrize("name", ["deploy.yml", "destroy.yml"])
def test_no_literal_azure_ids_appear_in_the_workflow_files(name):
    text = (WORKFLOWS / name).read_text(encoding="utf-8")

    assert GUID.search(text) is None
