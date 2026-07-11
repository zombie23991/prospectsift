from dataclasses import replace

import pytest
from fastapi.testclient import TestClient
from tests.fixtures import FakeProvider

from prospectsift.config import AppSettings, SettingsResolver
from prospectsift.providers.llm.noop import NoopLLMProvider
from prospectsift.web import app as web_app

client = TestClient(web_app.app)


@pytest.fixture(autouse=True)
def clear_web_state(monkeypatch, tmp_path):
    web_app.memory_results.clear()
    web_app.run_store.clear()
    monkeypatch.setattr(web_app, "LOCAL_STATE", tmp_path / "ui-settings.json")
    monkeypatch.setattr(web_app, "_settings", lambda: AppSettings())


def test_root_always_renders_application_navigation():
    response = client.get("/")
    assert response.status_code == 200
    assert "Prospects" in response.text
    assert "Analyze" in response.text
    assert "Settings" in response.text
    assert 'id="app-sidebar"' in response.text


def test_workspace_routes_keep_main_navigation_visible():
    for path in ("/prospects", "/analyze", "/runs", "/chat", "/onboarding?step=3"):
        response = client.get(path)
        assert response.status_code == 200, path
        assert 'id="app-sidebar"' in response.text
        assert "Workspace" in response.text


def test_settings_routes_use_settings_navigation():
    for path in (
        "/settings",
        "/settings/research",
        "/settings/providers",
        "/settings/general",
        "/settings/data",
    ):
        response = client.get(path)
        assert response.status_code == 200, path
        assert 'id="app-sidebar"' in response.text
        assert "General" in response.text
        assert "Providers" in response.text
        assert "Research fields" in response.text
        assert "Result storage" in response.text


def test_analyze_and_settings_prioritize_simple_defaults():
    analyze = client.get("/analyze")
    assert "Analyze companies" in analyze.text
    assert "Run configuration" in analyze.text
    assert "Analysis defaults" in analyze.text

    general = client.get("/settings")
    assert "Analysis defaults" in general.text
    assert "Network limits" in general.text
    providers = client.get("/settings/providers")
    assert "No AI" not in providers.text
    assert "OpenAI, Anthropic Claude, Google Gemini" in providers.text


def test_analyze_mode_switch_has_isolated_accessible_panels():
    response = client.get("/analyze")

    assert response.status_code == 200
    assert 'data-analysis-tabs' in response.text
    assert 'id="tab-single" type="button" role="tab"' in response.text
    assert 'aria-controls="panel-multiple"' in response.text
    assert 'id="panel-single" role="tabpanel"' in response.text
    assert 'id="panel-multiple" role="tabpanel"' in response.text
    assert 'data-analysis-panel="multiple" hidden' in response.text
    assert 'action="/analyze/multiple"' in response.text
    assert 'action="/analyze/file"' in response.text


def test_simple_settings_forms_save_and_return_to_the_same_area():
    general = client.post(
        "/settings/general",
        data={
            "language": "en",
            "theme": "system",
            "max_pages": 8,
            "request_timeout_seconds": 20,
            "rate_limit_per_second": 1,
            "user_agent": "ProspectSift/0.1",
            "respect_robots_txt": "true",
        },
        follow_redirects=False,
    )
    assert general.status_code == 303
    assert general.headers["location"].startswith("/settings/general")

    storage = client.post(
        "/settings/storage",
        data={"provider": "sqlite"},
        follow_redirects=False,
    )
    assert storage.status_code == 303
    assert storage.headers["location"].startswith("/settings/data")


def test_analysis_creates_run_and_real_stored_prospect(monkeypatch):
    monkeypatch.setattr(
        web_app,
        "build_extraction_providers",
        lambda config, settings, secrets: [FakeProvider()],
    )
    monkeypatch.setattr(
        web_app,
        "build_llm_provider",
        lambda config, settings, secrets: NoopLLMProvider(),
    )
    response = client.post("/analyze", data={"domain": "example.com"}, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"].startswith("/runs/run-")

    prospects = client.get("/prospects")
    assert "Example SaaS" in prospects.text
    detail = client.get("/prospects/example.com")
    assert detail.status_code == 200
    assert "Score breakdown" in detail.text
    assert "Products and services" in detail.text
    runs = client.get("/runs")
    assert "Completed" in runs.text


def test_provider_secret_never_returns_to_browser():
    web_app.memory_secrets.delete("firecrawl.api_key")
    secret = "synthetic-secret-value-a8f2"
    response = client.post(
        "/settings/providers/firecrawl/configure",
        data={"api_key": secret},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert secret not in response.text
    assert "a8f2" in response.text


def test_provider_check_returns_safe_structured_status():
    response = client.post("/api/providers/requests/check")
    assert response.status_code == 200
    assert response.json()["status"] == "Connected"


def test_settings_keep_one_extraction_provider_enabled():
    first = client.post(
        "/settings/providers/requests/toggle",
        data={"enabled": "false"},
        follow_redirects=False,
    )
    second = client.post(
        "/settings/providers/commoncrawl/toggle",
        data={"enabled": "false"},
        follow_redirects=False,
    )

    assert first.headers["location"].startswith("/settings/providers?toast=")
    assert second.headers["location"] == "/settings/providers?error=extraction-required"


def test_research_fields_can_be_added_edited_and_deleted(monkeypatch):
    monkeypatch.setattr(
        web_app,
        "_settings",
        lambda: SettingsResolver.load(ui_settings=web_app._saved_ui_settings()).settings,
    )
    added = client.post(
        "/settings/research/fields/save",
        data={"label": "Funding stage", "instructions": "Find public funding information."},
        follow_redirects=False,
    )
    saved = web_app._saved_ui_settings()["research"]["fields"]
    field = next(item for item in saved if item["key"] == "funding_stage")

    edited = client.post(
        "/settings/research/fields/save",
        data={
            "original_key": field["key"],
            "label": "Funding",
            "instructions": "Find rounds and investors.",
        },
        follow_redirects=False,
    )
    updated = web_app._saved_ui_settings()["research"]["fields"]

    deleted = client.post(
        "/settings/research/fields/funding_stage/delete",
        follow_redirects=False,
    )
    remaining = web_app._saved_ui_settings()["research"]["fields"]

    assert added.status_code == edited.status_code == deleted.status_code == 303
    assert any(item["key"] == "funding_stage" and item["label"] == "Funding" for item in updated)
    assert all(item["key"] != "funding_stage" for item in remaining)


def test_analyze_returns_configuration_error_when_no_extractor_is_enabled(monkeypatch):
    defaults = AppSettings()
    disabled = replace(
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
    monkeypatch.setattr(web_app, "_settings", lambda: disabled)

    response = client.post("/analyze", data={"domain": "example.com"}, follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/analyze?error=configuration"


def test_chat_uses_saved_prospect_and_selected_ai_provider(monkeypatch):
    monkeypatch.setattr(web_app, "build_extraction_providers", lambda *args: [FakeProvider()])
    monkeypatch.setattr(web_app, "build_llm_provider", lambda *args: NoopLLMProvider())
    client.post("/analyze", data={"domain": "example.com"})

    defaults = AppSettings()
    enabled = replace(
        defaults,
        providers=replace(
            defaults.providers,
            llm=replace(defaults.providers.llm, enabled=True, name="ollama"),
        ),
    )

    class FakeChatProvider:
        def complete_text(self, prompt):
            assert "Example SaaS" in prompt
            return "The strongest signal is subscription complexity."

    monkeypatch.setattr(web_app, "_settings", lambda: enabled)
    monkeypatch.setattr(web_app, "build_llm_provider", lambda *args: FakeChatProvider())

    response = client.post(
        "/chat",
        data={"prospect": "example.com", "message": "What is the strongest signal?"},
    )

    assert response.status_code == 200
    assert "subscription complexity" in response.text
