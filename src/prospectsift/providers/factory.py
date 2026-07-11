from prospectsift.config import AnalysisConfig
from prospectsift.exceptions import ProviderConfigurationError
from prospectsift.providers.base import BaseExtractionProvider, BaseLLMProvider
from prospectsift.providers.extraction.commoncrawl import CommonCrawlProvider
from prospectsift.providers.extraction.firecrawl import FirecrawlProvider
from prospectsift.providers.extraction.requests import RequestsProvider
from prospectsift.providers.llm.noop import NoopLLMProvider
from prospectsift.providers.llm.ollama import OllamaProvider


def build_extraction_providers(config: AnalysisConfig) -> list[BaseExtractionProvider]:
    registry: dict[str, BaseExtractionProvider] = {
        "requests": RequestsProvider(),
        "firecrawl": FirecrawlProvider(),
        "commoncrawl": CommonCrawlProvider(),
    }
    providers: list[BaseExtractionProvider] = []
    for name in config.extraction_providers:
        if name not in registry:
            raise ProviderConfigurationError(f"Unknown extraction provider: {name}")
        providers.append(registry[name])
    return providers


def build_llm_provider(config: AnalysisConfig) -> BaseLLMProvider:
    if config.llm_provider == "noop":
        return NoopLLMProvider()
    if config.llm_provider == "ollama":
        return OllamaProvider()
    raise ProviderConfigurationError(f"Unknown LLM provider: {config.llm_provider}")
