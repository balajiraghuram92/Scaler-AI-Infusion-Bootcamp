"""Offline checks on the deploy scripts. These tests read files only. They never run az, docker, psql or bash."""

import re
from pathlib import Path

DEPLOY = Path(__file__).resolve().parents[1] / "deploy"


def read(name: str) -> str:
    return (DEPLOY / name).read_text(encoding="utf-8")


def numbered_scripts() -> list[Path]:
    return sorted(DEPLOY.glob("[0-9][0-9]-*.sh"))


def test_ten_numbered_scripts_exist() -> None:
    # 09-least-privilege.sh is the phase 9 script (after the seed). 10-rotate-secret.sh is phase 10. 99 is teardown.
    assert [s.name for s in numbered_scripts()] == [
        "01-env.sh",
        "02-resource-group-and-registry.sh",
        "03-postgres.sh",
        "04-container-apps-env.sh",
        "05-build-and-push.sh",
        "06-deploy-apps.sh",
        "07-restart-test.sh",
        "09-least-privilege.sh",
        "10-rotate-secret.sh",
        "99-teardown.sh",
    ]


def test_every_script_has_a_shebang_and_strict_mode() -> None:
    for path in numbered_scripts():
        text = path.read_text(encoding="utf-8")
        assert text.startswith("#!/usr/bin/env bash"), path.name
        assert "set -euo pipefail" in text, path.name


def test_dockerfiles_exist() -> None:
    assert (DEPLOY / "docker" / "Dockerfile.api").is_file()
    assert (DEPLOY / "docker" / "Dockerfile.web").is_file()


def test_no_script_writes_a_literal_password_value() -> None:
    # A literal assignment such as password=hunter2 is a defect. An assignment from a variable or a
    # command substitution (PG_PASSWORD="$(az ...)", PGPASSWORD="$PG_PASSWORD") is fine.
    literal = re.compile(r"password=['\"]?[^$'\"\s(]", re.IGNORECASE)
    for path in numbered_scripts():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("#"):
                continue
            assert not literal.search(line), f"{path.name}: {line.strip()}"


def test_admin_password_flag_appears_only_in_the_server_create() -> None:
    # The Azure CLI takes the PostgreSQL admin password only as a command-line flag on create.
    # That single documented residual is the only allowed use of --admin-password.
    hits = [
        path.name
        for path in numbered_scripts()
        for line in path.read_text(encoding="utf-8").splitlines()
        if "--admin-password" in line and not line.strip().startswith("#")
    ]
    assert hits == ["03-postgres.sh"], hits


def test_kv_set_passes_values_through_a_file_and_shows_errors() -> None:
    text = read("03-postgres.sh")
    assert "--file" in text
    assert "--value" not in text
    assert "2>/dev/null" not in text


def test_restart_test_reads_the_password_from_the_environment() -> None:
    text = read("07-restart-test.sh")
    assert "PGPASSWORD=" in text
    assert "--admin-password" not in text
    assert "az postgres flexible-server execute" not in text


def test_restart_test_restores_min_replicas_on_exit() -> None:
    text = read("07-restart-test.sh")
    assert "trap" in text and "EXIT" in text
    assert "--min-replicas 0" in text


def test_api_has_internal_ingress_and_web_stays_public() -> None:
    text = read("06-deploy-apps.sh")
    assert "--ingress internal --target-port 8000" in text
    assert "--ingress external --target-port 7860" in text
    assert "--ingress external --target-port 8000" not in text


def test_api_update_branch_applies_model_settings() -> None:
    assert "--set-env-vars" in read("06-deploy-apps.sh")


def test_updates_force_a_new_revision_even_with_the_same_tag() -> None:
    # Same image tag (v1 again) is not a template change, so both update branches pass a revision suffix.
    text = read("06-deploy-apps.sh")
    assert text.count("--revision-suffix") == 2


def test_pre_fix_api_with_external_ingress_stops_with_a_fix_command() -> None:
    text = read("06-deploy-apps.sh")
    assert "ingress.external" in text
    assert "ingress enable" in text and "--type internal" in text


def test_restart_test_checks_replicas_and_both_states() -> None:
    text = read("07-restart-test.sh")
    assert "replica list" in text
    assert "runningState" in text and "healthState" in text
    assert "properties.configuration.ingress.external" in text


def test_restart_test_asserts_exactly_one_marker_row() -> None:
    assert 'COUNT" != "1"' in read("07-restart-test.sh")


def test_rotation_script_never_takes_a_key_from_the_command_line() -> None:
    text = read("10-rotate-secret.sh")
    assert "--file" in text
    assert "--value" not in text
    assert "openssl rand -hex 32" in text
    assert "AZURE_API_KEY_NEW:?export" in text


def test_rotation_restarts_both_apps_for_the_inventory_key() -> None:
    text = read("10-rotate-secret.sh")
    assert 'APPS=("$API_APP" "$WEB_APP")' in text
    assert "set-attributes" in text and "--enabled false" in text


def test_app_code_dir_can_be_overridden_and_is_checked() -> None:
    env = read("01-env.sh")
    assert 'APP_CODE_DIR:-' in env
    assert "p15-inventory-start-here" in env
    assert '"${APP_CODE_DIR:-}/app"' in read("05-build-and-push.sh")

