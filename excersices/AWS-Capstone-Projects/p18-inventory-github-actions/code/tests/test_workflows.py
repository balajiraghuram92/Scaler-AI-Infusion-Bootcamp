"""Offline checks on the two workflow files. PyYAML parses them. No Azure or GitHub calls are made.

YAML 1.1 (which PyYAML follows) reads the bare key `on` as the boolean True. GitHub reads it as the text "on".
triggers() accepts both, so the tests work whichever way the key is parsed.

A test skips when its workflow file is missing, so the file collects and runs phase by phase.
Tests 1 to 8 are phase 3. Tests 9 to 14 are phase 4. Test 15 is phase 5. The last four functions are phase 7
(test job, production environment, announcement). Together: 19 functions, 22 cases.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
import yaml

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"
GUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
CAPSTONE_FOLDER = "AWS-Capstone-Projects"  # must never appear in a workflow file: the folder comes from a variable
CONFIG_NAMES = ("AZURE_CLIENT_ID", "AZURE_TENANT_ID", "AZURE_SUBSCRIPTION_ID", "CAPSTONE_ROOT",
                "AZ_RESOURCE_GROUP", "ACR_NAME", "API_APP_NAME", "WEB_APP_NAME")


def text(name: str) -> str:
    path = WORKFLOWS / name
    if not path.exists():
        pytest.skip(f"{name} is not in .github/workflows yet")
    return path.read_text(encoding="utf-8")


def load(name: str) -> dict[str, Any]:
    return yaml.safe_load(text(name))


def triggers(doc: dict[str, Any]) -> dict[str, Any]:
    return doc["on"] if "on" in doc else doc[True]


def all_steps(doc: dict[str, Any]) -> list[dict[str, Any]]:
    return [step for job in doc["jobs"].values() for step in job["steps"]]


def login_steps(doc: dict[str, Any]) -> list[dict[str, Any]]:
    return [step for step in all_steps(doc) if str(step.get("uses", "")).startswith("azure/login@")]


# ---- phase 3: base rules ----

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
    assert GUID.search(text(name)) is None


# ---- phase 4: deploy trigger, checks, smoke tests and diagnostics ----

def test_deploy_smoke_tests_the_web_page_and_checks_the_api_revision():
    # The API is private (p17 ADR-004), so the runner cannot call /health. The smoke test checks the web page,
    # and the API check reads the revision state instead.
    body = text("deploy.yml")

    assert "WEB_FQDN" in body
    assert "/health" not in body
    assert "provisioningState" in body


def test_deploy_has_a_paths_filter_for_app_changes():
    push = triggers(load("deploy.yml"))["push"]

    assert push["paths"]
    assert ".github/workflows/deploy.yml" in push["paths"]


def test_deploy_has_workflow_dispatch():
    assert "workflow_dispatch" in triggers(load("deploy.yml"))


def test_deploy_checks_configuration_before_login():
    steps = load("deploy.yml")["jobs"]["deploy"]["steps"]
    check = next(i for i, s in enumerate(steps) if str(s.get("name", "")).startswith("Check repository configuration"))
    login = next(i for i, s in enumerate(steps) if str(s.get("uses", "")).startswith("azure/login@"))

    assert check < login
    for name in CONFIG_NAMES:
        assert name in steps[check]["run"]


def test_deploy_diagnostics_runs_only_on_failure():
    steps = load("deploy.yml")["jobs"]["deploy"]["steps"]
    diagnostics = [s for s in steps if s.get("if") == "failure()"]

    assert len(diagnostics) == 1
    assert "az containerapp logs show" in diagnostics[0]["run"]


@pytest.mark.parametrize("name", ["deploy.yml", "destroy.yml"])
def test_no_hard_coded_capstone_folder_in_the_workflows(name):
    assert CAPSTONE_FOLDER not in text(name)


# ---- phase 5: destroy removes the Entra identity last ----

def test_destroy_deletes_the_entra_identity_after_the_group_by_default_and_keep_flag_opts_out():
    doc = load("destroy.yml")
    steps = doc["jobs"]["destroy"]["steps"]
    runs = [str(s.get("run", "")) for s in steps]
    group = next(i for i, r in enumerate(runs) if "az group delete" in r)
    identity = next(i for i, r in enumerate(runs) if "az ad app delete" in r)

    assert group < identity
    for needle in ("az ad app federated-credential delete", "az ad sp delete", "az ad app delete"):
        assert needle in runs[identity]
    assert steps[identity]["if"] == "${{ !inputs.keep_entra_app }}"
    keep = triggers(doc)["workflow_dispatch"]["inputs"]
    assert keep["keep_entra_app"]["default"] is False
    assert "delete_identity" not in keep


# ---- phase 7: test job, production environment, announcement ----

def test_deploy_needs_an_offline_test_job_first():
    doc = load("deploy.yml")

    assert "test" in doc["jobs"]
    needs = doc["jobs"]["deploy"]["needs"]
    assert needs == "test" or needs == ["test"]
    assert "pytest" in str(doc["jobs"]["test"]["steps"])


def test_deploy_and_destroy_wait_for_the_production_environment():
    # A job with an environment gets a different OIDC subject (environment:production), so the reviewer gate
    # needs its own federated credential. code/README.md, setup 2b, says how to add it.
    assert load("deploy.yml")["jobs"]["deploy"]["environment"] == "production"
    assert load("destroy.yml")["jobs"]["destroy"]["environment"] == "production"


def test_test_job_installs_p15_test_requirements_and_never_logs_in():
    doc = load("deploy.yml")
    test_job = doc["jobs"]["test"]
    body = str(test_job["steps"])

    assert "requirements-dev.txt" in body
    assert not any(str(s.get("uses", "")).startswith("azure/login@") for s in test_job["steps"])


def test_announcement_reads_an_optional_secret_and_skips_when_unset():
    steps = load("deploy.yml")["jobs"]["deploy"]["steps"]
    announce = next(s for s in steps if str(s.get("name", "")).startswith("Announce the deployment"))

    assert announce["env"]["DEPLOY_WEBHOOK_URL"] == "${{ secrets.DEPLOY_WEBHOOK_URL }}"
    assert 'if [ -z "$DEPLOY_WEBHOOK_URL" ]' in announce["run"]
    assert "exit 0" in announce["run"]

