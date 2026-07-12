from dataclasses import replace

from prospectsift.config import AnalysisConfig, AppSettings
from prospectsift.providers.factory import build_llm_provider
from prospectsift.providers.llm.ai_api import AIAPIProvider
from prospectsift.secrets import EnvironmentSecretStore


def test_ai_factory_uses_the_selected_vendor_environment_key():
    defaults = AppSettings()
    settings = replace(
        defaults,
        providers=replace(
            defaults.providers,
            llm=replace(
                defaults.providers.llm,
                enabled=True,
                name="ai_api",
                ai_api_enabled=True,
                ai_api_vendor="anthropic",
                ai_api_model="claude-test",
            ),
        ),
    )
    secrets = EnvironmentSecretStore(
        {
            "OPENAI_API_KEY": "synthetic-openai-key",
            "ANTHROPIC_API_KEY": "synthetic-anthropic-key",
        }
    )

    provider = build_llm_provider(
        AnalysisConfig(llm_provider="ai_api"),
        settings,
        secrets,
    )

    assert isinstance(provider, AIAPIProvider)
    assert provider.vendor == "anthropic"
    assert provider.api_key == "synthetic-anthropic-key"
