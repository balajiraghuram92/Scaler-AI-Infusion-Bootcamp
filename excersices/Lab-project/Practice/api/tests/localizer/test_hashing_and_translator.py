"""Source hashing and the Azure Translator client: request shape (MockTransport), fail-fast config, complex-ICU skip."""

import json

import httpx
import pytest

from bots.localizer.hashing import is_stale, source_hash
from bots.localizer.translator_client import AzureTranslatorClient, FakeTranslator, needs_human_skip


def test_source_hash_is_nfc_insensitive_and_stale_detection_works() -> None:
    composed = "é"  # é as one code point
    decomposed = "é"  # e + combining acute
    assert source_hash(composed) == source_hash(decomposed)
    assert not is_stale(source_hash(composed), decomposed)
    assert is_stale(source_hash("Start"), "Start now")


def test_translate_request_has_v3_html_mode_headers_and_body() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=[{"translations": [{"text": "開始", "to": "ja"}]}])

    http = httpx.Client(transport=httpx.MockTransport(handler))
    client = AzureTranslatorClient(endpoint="https://example.invalid/", key="test-key", region="test-region", http=http)

    result = client.translate_html('<span class="notranslate" id="m0">{speed}</span>', "ja-JP")

    assert result == "開始"
    request = seen[0]
    assert request.method == "POST"
    assert request.url.path == "/translate"
    assert request.url.params["api-version"] == "3.0"
    assert request.url.params["to"] == "ja"
    assert request.url.params["textType"] == "html"
    assert request.headers["Ocp-Apim-Subscription-Key"] == "test-key"
    assert request.headers["Ocp-Apim-Subscription-Region"] == "test-region"
    assert json.loads(request.content) == [{"Text": '<span class="notranslate" id="m0">{speed}</span>'}]


def test_from_env_fails_fast_and_names_every_missing_variable() -> None:
    with pytest.raises(ValueError) as excinfo:
        AzureTranslatorClient.from_env(env={})
    for name in ("AZURE_TRANSLATOR_KEY", "AZURE_TRANSLATOR_REGION", "AZURE_TRANSLATOR_ENDPOINT"):
        assert name in str(excinfo.value)


def test_nested_icu_goes_to_human_but_simple_plural_goes_to_mt() -> None:
    assert needs_human_skip("{gender, select, male {{count, plural, one {# lap} other {# laps}}} other {# laps}}")
    assert not needs_human_skip("{count, plural, one {# lap} other {# laps}} remaining")
    assert not needs_human_skip("Speed: {speed} km/h")
    assert FakeTranslator().translate_html("Start", "ja-JP") == "[ja] Start"
