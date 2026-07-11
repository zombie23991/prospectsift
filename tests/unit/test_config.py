from dataclasses import replace

import pytest

from prospectsift import AnalysisConfig
from prospectsift.config import (
    AppSettings,
    ResearchFieldDefinition,
    ResearchSettings,
    SettingsResolver,
)


def test_config_rejects_invalid_max_pages():
    with pytest.raises(ValueError, match="max_pages"):
        AnalysisConfig(max_pages=0)


def test_settings_filter_disabled_extraction_and_ai_providers():
    defaults = AppSettings()
    settings = replace(
        defaults,
        providers=replace(
            defaults.providers,
            extraction=replace(
                defaults.providers.extraction,
                requests_enabled=False,
                commoncrawl_enabled=True,
            ),
            llm=replace(defaults.providers.llm, enabled=False, name="ollama"),
        ),
    )

    config = AnalysisConfig.from_settings(settings)

    assert config.extraction_providers == ("commoncrawl",)
    assert config.llm_provider == "noop"


def test_settings_reject_when_every_extraction_provider_is_disabled():
    defaults = AppSettings()
    settings = replace(
        defaults,
        providers=replace(
            defaults.providers,
            extraction=replace(
                defaults.providers.extraction,
                requests_enabled=False,
                commoncrawl_enabled=False,
            ),
        ),
    )

    with pytest.raises(ValueError, match="extraction provider"):
        AnalysisConfig.from_settings(settings)


def test_research_field_schema_is_configurable_and_validated():
    settings = replace(
        AppSettings(),
        research=ResearchSettings(
            fields=(ResearchFieldDefinition("funding_stage", "Funding", "Find funding rounds."),)
        ),
    )
    config = AnalysisConfig.from_settings(settings)

    assert config.research_fields[0].key == "funding_stage"

    with pytest.raises(ValueError, match="keys"):
        SettingsResolver.load(
            ui_settings={
                "research": {
                    "fields": [
                        {"key": "bad key", "label": "Bad", "instructions": "Invalid key."}
                    ]
                }
            }
        )
