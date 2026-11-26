"""Static checks on deploy/main.bicep: no secret values, Key Vault by name only. The file is not compiled here."""

import re
from pathlib import Path

BICEP = Path(__file__).resolve().parents[1] / "deploy" / "main.bicep"


def test_bicep_file_exists_and_declares_the_api_app() -> None:
    text = BICEP.read_text(encoding="utf-8")
    assert "Microsoft.App/containerApps" in text
    assert "Microsoft.ContainerRegistry/registries" in text


def test_key_vault_is_referenced_by_name_not_by_url_or_value() -> None:
    text = BICEP.read_text(encoding="utf-8")
    assert "param keyVaultName string" in text
    assert "vault.azure.net" not in text  # the host comes from environment().suffixes
    assert "keyVaultUrl: 'https://${keyVaultName}" in text


def test_api_key_is_read_through_a_secret_reference() -> None:
    text = BICEP.read_text(encoding="utf-8")
    assert "name: 'AZURE_API_KEY'" in text
    assert "secretRef: 'llm-api-key'" in text


def test_no_secret_values_or_key_like_literals() -> None:
    text = BICEP.read_text(encoding="utf-8")
    assert "AccountKey" not in text
    assert "password" not in text.lower()
    assert re.search(r"value:\s*'[A-Za-z0-9+/=]{32,}'", text) is None
