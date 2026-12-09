"""Pass 1: machine translation via Azure AI Translator v3 (plain REST over httpx, HTML mode), plus an offline fake."""

import os
from collections.abc import Mapping
from typing import Any, Protocol

import httpx

from bots.localizer.syntax import icu_depth

API_VERSION = "3.0"
ENV_KEYS = ("AZURE_TRANSLATOR_KEY", "AZURE_TRANSLATOR_REGION", "AZURE_TRANSLATOR_ENDPOINT")
# Translator uses its own codes; everything else passes through unchanged.
TRANSLATOR_CODES = {"ja-JP": "ja", "zh-CN": "zh-Hans"}


class Translator(Protocol):
    """Anything that turns masked HTML into translated masked HTML for one locale."""

    engine: str

    def translate_html(self, masked_html: str, locale: str) -> str: ...


def translator_code(locale: str) -> str:
    """Map a locale such as ja-JP to the Translator language code (ja)."""
    return TRANSLATOR_CODES.get(locale, locale)


class AzureTranslatorClient:
    """Calls POST {endpoint}/translate with textType=html. Fails fast when configuration is missing."""

    engine = "azure-translator-v3"

    def __init__(self, endpoint: str, key: str, region: str, http: httpx.Client | None = None) -> None:
        if not (endpoint and key and region):
            raise ValueError("AzureTranslatorClient needs endpoint, key and region")
        self._endpoint = endpoint.rstrip("/")
        self._headers = {
            "Ocp-Apim-Subscription-Key": key,
            "Ocp-Apim-Subscription-Region": region,
            "Content-Type": "application/json",
        }
        self._http = http or httpx.Client(timeout=30.0)

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None, http: httpx.Client | None = None) -> "AzureTranslatorClient":
        """Build from AZURE_TRANSLATOR_* variables; raises ValueError naming any that are missing."""
        source: Mapping[str, str] = os.environ if env is None else env
        missing = [name for name in ENV_KEYS if not source.get(name)]
        if missing:
            raise ValueError(f"missing environment variables: {', '.join(missing)}")
        return cls(
            endpoint=source["AZURE_TRANSLATOR_ENDPOINT"],
            key=source["AZURE_TRANSLATOR_KEY"],
            region=source["AZURE_TRANSLATOR_REGION"],
            http=http,
        )

    def build_request(self, masked_html: str, locale: str) -> httpx.Request:
        """Build (without sending) the translate request, so tests can inspect it."""
        return self._http.build_request(
            "POST",
            f"{self._endpoint}/translate",
            params={"api-version": API_VERSION, "to": translator_code(locale), "textType": "html"},
            headers=self._headers,
            json=[{"Text": masked_html}],
        )

    def translate_html(self, masked_html: str, locale: str) -> str:
        """Send one masked HTML string and return the translated HTML."""
        response = self._http.send(self.build_request(masked_html, locale))
        response.raise_for_status()
        body: list[dict[str, Any]] = response.json()
        return body[0]["translations"][0]["text"]


class FakeTranslator:
    """Deterministic offline translator: prefixes [<lang>] and leaves the masked spans untouched."""

    engine = "fake-translator"

    def translate_html(self, masked_html: str, locale: str) -> str:
        return f"[{locale.split('-')[0]}] {masked_html}"


def needs_human_skip(source: str) -> bool:
    """True for nested ICU (a plural or select inside another select/plural). Those skip MT and go to a human."""
    return icu_depth(source) >= 2
