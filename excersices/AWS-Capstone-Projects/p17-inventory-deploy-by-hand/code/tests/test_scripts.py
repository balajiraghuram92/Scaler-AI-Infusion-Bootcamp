"""Offline checks on the deploy scripts. These tests read files only. They never run az, docker or bash."""

from pathlib import Path

DEPLOY = Path(__file__).resolve().parents[1] / "deploy"


def test_eight_numbered_scripts_exist() -> None:
    scripts = sorted(DEPLOY.glob("[0-9][0-9]-*.sh"))
    assert [s.name for s in scripts] == [
        "01-env.sh",
        "02-resource-group-and-registry.sh",
        "03-postgres.sh",
        "04-container-apps-env.sh",
        "05-build-and-push.sh",
        "06-deploy-apps.sh",
        "07-restart-test.sh",
        "99-teardown.sh",
    ]


def test_every_script_has_a_shebang_and_strict_mode() -> None:
    for path in DEPLOY.glob("[0-9][0-9]-*.sh"):
        text = path.read_text(encoding="utf-8")
        assert text.startswith("#!/usr/bin/env bash"), path.name
        assert "set -euo pipefail" in text, path.name


def test_dockerfiles_exist() -> None:
    assert (DEPLOY / "docker" / "Dockerfile.api").is_file()
    assert (DEPLOY / "docker" / "Dockerfile.web").is_file()


def test_no_script_writes_a_secret_value_inline() -> None:
    # Secrets come from Key Vault references. A literal password-style assignment is a defect.
    for path in DEPLOY.glob("[0-9][0-9]-*.sh"):
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip().lower()
            if stripped.startswith("#"):
                continue
            assert "password=" not in stripped.replace(" ", ""), f"{path.name}: {line.strip()}"
