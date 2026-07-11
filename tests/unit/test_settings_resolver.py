from prospectsift.config import SettingsResolver


def test_settings_resolver_applies_documented_precedence(tmp_path):
    config_file = tmp_path / "prospectsift.toml"
    config_file.write_text("[analysis]\nmax_pages = 2\n", encoding="utf-8")
    resolver = SettingsResolver.load(
        config_file,
        environment={"PROSPECTSIFT_MAX_PAGES": "3"},
        ui_settings={"analysis": {"max_pages": 4}},
        runtime_settings={"analysis": {"max_pages": 5}},
        overrides={"analysis": {"max_pages": 6}},
    )
    assert resolver.settings.analysis.max_pages == 6
    assert resolver.source_for("analysis.max_pages") == "explicit"


def test_settings_resolver_loads_toml_and_tracks_environment(tmp_path):
    config_file = tmp_path / "prospectsift.toml"
    config_file.write_text(
        '[providers.extraction]\norder = ["commoncrawl", "requests"]\n',
        encoding="utf-8",
    )
    resolver = SettingsResolver.load(
        config_file,
        environment={"PROSPECTSIFT_LLM_PROVIDER": "ollama"},
    )
    assert resolver.settings.providers.extraction.order == ("commoncrawl", "requests")
    assert resolver.settings.providers.llm.name == "ollama"
    assert resolver.source_for("providers.llm.name") == "environment"
    assert resolver.source_for("firecrawl.api_key") == "secret"


def test_settings_resolver_marks_legacy_environment_names_deprecated():
    resolver = SettingsResolver.load(environment={"LLM_PROVIDER": "ollama"})
    assert resolver.settings.providers.llm.name == "ollama"
    assert resolver.deprecations


def test_toml_provider_sections_and_secrets_are_supported_but_masked(tmp_path):
    config_file = tmp_path / "prospectsift.toml"
    secret = "synthetic-config-secret"
    config_file.write_text(
        "[providers.firecrawl]\n"
        "enabled = true\n"
        'base_url = "https://firecrawl.example"\n'
        f'api_key = "{secret}"\n',
        encoding="utf-8",
    )
    resolver = SettingsResolver.load(config_file, environment={})
    assert resolver.settings.providers.extraction.firecrawl_enabled is True
    assert resolver.secret_for("firecrawl.api_key") == secret
    assert secret not in str(resolver.masked_dict())
    assert any("TOML" in warning for warning in resolver.deprecations)
