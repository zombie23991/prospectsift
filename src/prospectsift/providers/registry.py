from __future__ import annotations

import builtins
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

import requests

from prospectsift.config import AppSettings
from prospectsift.secrets import SecretStore, redact


class ProviderStatus(StrEnum):
    CONNECTED = "Connected"
    CONFIGURED = "Configured"
    NOT_CONFIGURED = "Not configured"
    UNAVAILABLE = "Unavailable"
    INVALID_CREDENTIALS = "Invalid credentials"
    MISCONFIGURED = "Misconfigured"


@dataclass(frozen=True)
class ProviderHealth:
    provider_id: str
    status: ProviderStatus
    message: str


@dataclass(frozen=True)
class ProviderDefinition:
    id: str
    label: str
    category: str
    description: str
    required_fields: tuple[str, ...] = ()
    optional_fields: tuple[str, ...] = ()
    documentation_url: str = ""
    health_check: Callable[[], ProviderHealth] | None = None

    def check_connection(self) -> ProviderHealth:
        if self.health_check is None:
            return ProviderHealth(self.id, ProviderStatus.CONFIGURED, "No connection is required.")
        return self.health_check()


class ProviderRegistry:
    def __init__(self, definitions: list[ProviderDefinition]) -> None:
        self._definitions = {item.id: item for item in definitions}

    def list(self, category: str | None = None) -> builtins.list[ProviderDefinition]:
        values = self._definitions.values()
        return [item for item in values if category is None or item.category == category]

    def get(self, provider_id: str) -> ProviderDefinition:
        try:
            return self._definitions[provider_id]
        except KeyError as exc:
            raise KeyError(f"Unknown provider: {provider_id}") from exc

    def check(self, provider_id: str | None = None) -> builtins.list[ProviderHealth]:
        definitions = [self.get(provider_id)] if provider_id else self.list()
        return [definition.check_connection() for definition in definitions]

    @classmethod
    def default(cls, settings: AppSettings, secrets: SecretStore) -> ProviderRegistry:
        extraction = settings.providers.extraction
        llm = settings.providers.llm
        return cls(
            [
                ProviderDefinition(
                    "requests",
                    "Requests",
                    "extraction",
                    "Direct extraction for public HTML websites.",
                    documentation_url="https://requests.readthedocs.io/",
                    health_check=lambda: ProviderHealth(
                        "requests", ProviderStatus.CONNECTED, "Ready for direct HTTP extraction."
                    ),
                ),
                ProviderDefinition(
                    "firecrawl",
                    "Firecrawl",
                    "extraction",
                    "Reliable extraction for JavaScript-heavy websites.",
                    required_fields=("api_key",),
                    optional_fields=("base_url",),
                    documentation_url="https://docs.firecrawl.dev/",
                    health_check=lambda: _check_authenticated_endpoint(
                        "firecrawl",
                        extraction.firecrawl_base_url,
                        secrets.get("firecrawl.api_key"),
                    ),
                ),
                ProviderDefinition(
                    "commoncrawl",
                    "Common Crawl",
                    "extraction",
                    "Open web archive fallback that does not require credentials.",
                    optional_fields=("index",),
                    documentation_url="https://commoncrawl.org/get-started",
                    health_check=lambda: _check_public_endpoint(
                        "commoncrawl",
                        f"https://index.commoncrawl.org/{extraction.commoncrawl_index}-index",
                    ),
                ),
                ProviderDefinition(
                    "manual",
                    "Manual domains",
                    "discovery",
                    "Analyze domains that you enter or import directly.",
                ),
                ProviderDefinition(
                    "serpapi",
                    "SerpAPI",
                    "discovery",
                    "Discover company domains using your own SerpAPI account.",
                    required_fields=("api_key",),
                    documentation_url="https://serpapi.com/search-api",
                    health_check=lambda: _check_serpapi(secrets.get("serpapi.api_key")),
                ),
                ProviderDefinition(
                    "ollama",
                    "Ollama",
                    "llm",
                    "Generate context locally with a model on your machine.",
                    required_fields=("base_url", "model"),
                    documentation_url="https://docs.ollama.com/api/introduction",
                    health_check=lambda: _check_ollama(llm.ollama_base_url, llm.ollama_model),
                ),
                ProviderDefinition(
                    "ai_api",
                    "AI API",
                    "llm",
                    "Connect OpenAI, Anthropic Claude, Google Gemini, or a compatible API.",
                    required_fields=("vendor", "model", "api_key"),
                    optional_fields=("base_url", "timeout_seconds"),
                    health_check=lambda: _check_ai_api(
                        llm.ai_api_vendor,
                        llm.ai_api_base_url,
                        secrets.get("ai_api.api_key"),
                    ),
                ),
            ]
        )


def _request_health(
    provider_id: str,
    url: str,
    *,
    headers: dict[str, str] | None = None,
    params: dict[str, str] | None = None,
) -> ProviderHealth:
    secret_values = [value for key, value in (headers or {}).items() if "auth" in key.lower()]
    secret_values.extend(
        value for key, value in (params or {}).items() if any(term in key.lower() for term in ("key", "token", "secret"))
    )
    try:
        response = requests.get(url, timeout=5, headers=headers, params=params)
        if response.status_code in {401, 403}:
            return ProviderHealth(provider_id, ProviderStatus.INVALID_CREDENTIALS, "Credentials were rejected.")
        if response.status_code >= 400:
            return ProviderHealth(provider_id, ProviderStatus.UNAVAILABLE, f"Endpoint returned HTTP {response.status_code}.")
        return ProviderHealth(provider_id, ProviderStatus.CONNECTED, "Connection succeeded.")
    except requests.RequestException as exc:
        return ProviderHealth(provider_id, ProviderStatus.UNAVAILABLE, redact(str(exc), secret_values))


def _check_public_endpoint(provider_id: str, url: str) -> ProviderHealth:
    return _request_health(provider_id, url)


def _check_authenticated_endpoint(provider_id: str, base_url: str, key: str | None) -> ProviderHealth:
    if not key:
        return ProviderHealth(provider_id, ProviderStatus.NOT_CONFIGURED, "Add your API key to connect.")
    if not base_url.startswith(("http://", "https://")):
        return ProviderHealth(provider_id, ProviderStatus.MISCONFIGURED, "Base URL must use HTTP or HTTPS.")
    return _request_health(provider_id, base_url.rstrip("/"), headers={"Authorization": f"Bearer {key}"})


def _check_serpapi(key: str | None) -> ProviderHealth:
    if not key:
        return ProviderHealth("serpapi", ProviderStatus.NOT_CONFIGURED, "Add your SerpAPI key to connect.")
    return _request_health("serpapi", "https://serpapi.com/account.json", params={"api_key": key})


def _check_ollama(base_url: str, model: str) -> ProviderHealth:
    if not base_url or not model:
        return ProviderHealth("ollama", ProviderStatus.MISCONFIGURED, "Base URL and model are required.")
    return _request_health("ollama", f"{base_url.rstrip('/')}/api/tags")


def _check_ai_api(vendor: str, base_url: str, key: str | None) -> ProviderHealth:
    from prospectsift.providers.llm.ai_api import DEFAULT_BASE_URLS

    if not key and vendor != "custom":
        return ProviderHealth("ai_api", ProviderStatus.NOT_CONFIGURED, "Add an API key to connect.")
    resolved_url = (base_url or DEFAULT_BASE_URLS.get(vendor, "")).rstrip("/")
    if not resolved_url:
        return ProviderHealth("ai_api", ProviderStatus.NOT_CONFIGURED, "Add a base URL.")
    if vendor == "gemini":
        return _request_health(
            "ai_api", f"{resolved_url}/models", headers={"x-goog-api-key": key or ""}
        )
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    if vendor == "anthropic":
        headers = {"x-api-key": key or "", "anthropic-version": "2023-06-01"}
        resolved_url = f"{resolved_url}/v1"
    return _request_health("ai_api", f"{resolved_url}/models", headers=headers)
