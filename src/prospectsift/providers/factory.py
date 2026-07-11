from prospectsift.config import AnalysisConfig, AppSettings, SettingsResolver
from prospectsift.exceptions import ProviderConfigurationError
from prospectsift.providers.base import BaseExtractionProvider, BaseLLMProvider
from prospectsift.providers.extraction.commoncrawl import CommonCrawlProvider
from prospectsift.providers.extraction.firecrawl import FirecrawlProvider
from prospectsift.providers.extraction.requests import RequestsProvider
from prospectsift.providers.llm.ai_api import AIAPIProvider
from prospectsift.providers.llm.noop import NoopLLMProvider
from prospectsift.providers.llm.ollama import OllamaProvider
from prospectsift.secrets import (
    ChainedSecretStore,
    EnvironmentSecretStore,
    MappingSecretStore,
    SecretStore,
)


def build_extraction_providers(
    config: AnalysisConfig,
    settings: AppSettings | None = None,
    secrets: SecretStore | None = None,
) -> list[BaseExtractionProvider]:
    resolver = SettingsResolver.load()
    settings = settings or resolver.settings
    resolved_secrets: SecretStore = secrets or ChainedSecretStore(
        EnvironmentSecretStore(), MappingSecretStore(resolver.config_secrets)
    )
    registry: dict[str, BaseExtractionProvider] = {
        "requests": RequestsProvider(),
        "firecrawl": FirecrawlProvider(
            api_key=resolved_secrets.get("firecrawl.api_key"),
            base_url=settings.providers.extraction.firecrawl_base_url,
        ),
        "commoncrawl": CommonCrawlProvider(),
    }
    providers: list[BaseExtractionProvider] = []
    for name in config.extraction_providers:
        if name not in registry:
            raise ProviderConfigurationError(f"Unknown extraction provider: {name}")
        providers.append(registry[name])
    return providers


def build_llm_provider(
    config: AnalysisConfig,
    settings: AppSettings | None = None,
    secrets: SecretStore | None = None,
) -> BaseLLMProvider:
    resolver = SettingsResolver.load()
    settings = settings or resolver.settings
    resolved_secrets: SecretStore = secrets or ChainedSecretStore(
        EnvironmentSecretStore(), MappingSecretStore(resolver.config_secrets)
    )
    if config.llm_provider == "noop":
        return NoopLLMProvider()
    if config.llm_provider == "ollama":
        llm = settings.providers.llm
        return OllamaProvider(llm.ollama_base_url, llm.ollama_model, llm.ollama_timeout_seconds)
    if config.llm_provider in {"ai_api", "openai_compatible"}:
        llm = settings.providers.llm
        use_legacy = config.llm_provider == "openai_compatible"
        return AIAPIProvider(
            "custom" if use_legacy else llm.ai_api_vendor,
            llm.openai_compatible_base_url if use_legacy else llm.ai_api_base_url,
            resolved_secrets.get("openai_compatible.api_key" if use_legacy else "ai_api.api_key"),
            llm.openai_compatible_model if use_legacy else llm.ai_api_model,
            llm.openai_compatible_timeout_seconds if use_legacy else llm.ai_api_timeout_seconds,
        )
    raise ProviderConfigurationError(f"Unknown LLM provider: {config.llm_provider}")
