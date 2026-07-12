from dataclasses import replace
from time import monotonic, sleep

import pytest
from fastapi.testclient import TestClient
from tests.fixtures import FakeProvider

from prospectsift.config import AppSettings, SettingsResolver
from prospectsift.models import DiscoveredCompany
from prospectsift.providers.llm.noop import NoopLLMProvider
from prospectsift.web import app as web_app
from prospectsift.web.auth import LocalAuthStore

client = TestClient(web_app.app)


def wait_for_run(response, timeout=3):
    run_id = response.headers["location"].rsplit("/", 1)[-1]
    deadline = monotonic() + timeout
    while monotonic() < deadline:
        payload = client.get(f"/api/runs/{run_id}").json()
        if payload["status"] in {"Completed", "Partial", "Failed"}:
            return payload
        sleep(0.01)
    raise AssertionError(f"run {run_id} did not finish")


@pytest.fixture(autouse=True)
def clear_web_state(monkeypatch, tmp_path):
    client.cookies.clear()
    web_app.memory_results.clear()
    web_app.run_store.clear()
    web_app.chat_store.clear_all()
    store = LocalAuthStore(tmp_path / "auth.db")
    owner, _ = store.create_owner("Test Workspace", "Test Owner", "owner@example.com", "test-password")
    monkeypatch.setattr(web_app, "auth_store", store)
    client.cookies.set(web_app.SESSION_COOKIE, store.create_session(owner.id))
    monkeypatch.setattr(web_app, "LOCAL_STATE", tmp_path / "ui-settings.json")
    monkeypatch.setattr(web_app, "_settings", lambda: AppSettings())


def test_root_always_renders_application_navigation():
    response = client.get("/")
    assert response.status_code == 200
    assert "Prospects" in response.text
    assert "Analyze" in response.text
    assert "Settings" in response.text
    assert 'id="app-sidebar"' in response.text
    assert 'static/logo.svg' in response.text
    assert 'class="sidebar-modebar"' in response.text
    assert "New analysis" in response.text
    assert 'class="nav-icon nav-icon--violet"' in response.text
    assert 'class="nav-icon nav-icon--green"' not in response.text
    assert 'class="nav-icon nav-icon--amber"' not in response.text
    assert 'class="nav-icon nav-icon--blue"' not in response.text
    assert response.text.count('class="nav-icon nav-icon--neutral"') >= 4
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["cache-control"] == "no-store"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]


def test_cross_origin_form_submissions_are_blocked():
    response = client.post(
        "/logout",
        headers={"Origin": "https://malicious.example"},
        follow_redirects=False,
    )

    assert response.status_code == 403
    assert response.headers["x-frame-options"] == "DENY"


def test_workspace_routes_keep_main_navigation_visible():
    for path in ("/prospects", "/analyze", "/runs", "/chat", "/onboarding?step=3"):
        response = client.get(path)
        assert response.status_code == 200, path
        assert 'id="app-sidebar"' in response.text
        assert 'href="/prospects"' in response.text
        assert 'href="/settings"' in response.text


def test_templates_do_not_require_inline_scripts_or_event_handlers():
    prospects = client.get("/prospects")
    runs = client.get("/runs")

    assert "onchange=" not in prospects.text
    assert "onchange=" not in runs.text
    assert "data-auto-submit" in prospects.text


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
        assert ">Data</span>" in response.text


def test_analyze_and_settings_prioritize_simple_defaults():
    analyze = client.get("/analyze")
    assert "Run configuration" not in analyze.text
    assert "analysis-mode-discover" in analyze.text

    general = client.get("/settings")
    assert "Network limits" in general.text
    providers = client.get("/settings/providers")
    assert "No AI" not in providers.text
    assert "OpenAI, Anthropic Claude, Google Gemini" in providers.text


def test_analyze_mode_switch_has_isolated_accessible_panels():
    response = client.get("/analyze")
    styles = client.get("/static/css/app.css")

    assert response.status_code == 200
    assert 'type="radio" name="analysis-mode" id="analysis-mode-discover" checked' in response.text
    assert 'id="analysis-mode-domains"' in response.text
    assert 'id="analysis-mode-file"' in response.text
    assert 'for="analysis-mode-discover"' in response.text
    assert 'for="analysis-mode-domains"' in response.text
    assert 'for="analysis-mode-file"' in response.text
    assert 'action="/analyze/discover"' in response.text
    assert 'action="/analyze/multiple"' in response.text
    assert 'action="/analyze/file"' in response.text
    assert "#analysis-mode-discover:checked ~ .analysis-panel--discover" in styles.text
    assert "#analysis-mode-domains:checked ~ .analysis-panel--domains" in styles.text
    assert "#analysis-mode-file:checked ~ .analysis-panel--file" in styles.text
    assert "analysis-panel-in 160ms" in styles.text


def test_brand_uses_configured_primary_color():
    tokens = client.get("/static/css/tokens.css")
    logo = client.get("/static/logo.svg")

    assert "--color-primary: #4a38f5" in tokens.text
    assert '#4a38f5' in logo.text
    assert '"SF Pro Display", "SF Pro Text"' in tokens.text


def test_navigation_and_controls_use_compact_primary_styles():
    app_styles = client.get("/static/css/app.css").text
    component_styles = client.get("/static/css/components.css").text

    assert ".sidebar-modebar .sidebar-primary-action" in app_styles
    assert ".button--primary { color: var(--color-surface); background: var(--color-primary)" in component_styles
    assert ".nav-icon--green" not in app_styles
    assert ".button { min-height: 32px" in component_styles
    assert "gap: 6px; padding: 0 10px" in component_styles
    assert ".icon-button { width: 32px; height: 32px; flex: 0 0 32px" in component_styles


def test_motion_system_has_feedback_and_reduced_motion_support():
    tokens = client.get("/static/css/tokens.css").text
    reset = client.get("/static/css/reset.css").text
    components = client.get("/static/css/components.css").text
    app_styles = client.get("/static/css/app.css").text
    scripts = client.get("/static/js/app.js").text

    assert "--motion-fast: 160ms" in tokens
    assert "prefers-reduced-motion: reduce" in reset
    assert "@keyframes control-spin" in components
    assert "@keyframes modal-in" in components
    assert "@keyframes message-in" in app_styles
    assert 'document.querySelectorAll("[data-chat-form]")' in scripts
    assert "reducedMotion.matches" in scripts


def test_dashboard_renders_only_functional_table_controls():
    prospects = client.get("/prospects")

    assert "Columns" not in prospects.text
    assert "Select all shown prospects" in prospects.text
    assert 'data-action-drawer-open' in prospects.text
    assert 'href="/prospects/export.csv?' in prospects.text
    assert 'action="/prospects/delete"' in prospects.text
    assert "Page 1" not in prospects.text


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
    payload = wait_for_run(response)
    assert payload["status"] == "Completed"

    prospects = client.get("/prospects")
    assert "Example SaaS" in prospects.text
    detail = client.get("/prospects/example.com")
    assert detail.status_code == 200
    assert "Score breakdown" in detail.text
    assert "Products and services" in detail.text
    assert 'data-record-tab="overview"' in detail.text
    assert 'data-record-panel="research" hidden' in detail.text
    assert 'href="/analyze?mode=domains&domain=example.com"' in detail.text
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
    analysis = client.post("/analyze", data={"domain": "example.com"}, follow_redirects=False)
    wait_for_run(analysis)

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
    assert "What is the strongest signal?" in response.text
    assert len(web_app.chat_store.list("example.com")) == 2


def test_chat_renders_disabled_and_empty_states(monkeypatch):
    disabled = client.get("/chat")
    assert "Connect an AI provider to use Chat" in disabled.text

    defaults = AppSettings()
    enabled = replace(
        defaults,
        providers=replace(
            defaults.providers,
            llm=replace(defaults.providers.llm, enabled=True, name="ollama"),
        ),
    )
    monkeypatch.setattr(web_app, "_settings", lambda: enabled)

    empty = client.get("/chat")
    assert "Start a conversation" in empty.text
    assert "Workspace chat" in empty.text
    assert 'action="/chat/workspace/new"' in empty.text
    assert "Workspace chat is still available" in empty.text


def test_workspace_chat_starts_without_a_prospect_and_uses_all_workspace_context(monkeypatch):
    monkeypatch.setattr(web_app, "build_extraction_providers", lambda *args: [FakeProvider()])
    first_run = client.post("/analyze", data={"domain": "first.example"}, follow_redirects=False)
    second_run = client.post("/analyze", data={"domain": "second.example"}, follow_redirects=False)
    wait_for_run(first_run)
    wait_for_run(second_run)
    defaults = AppSettings()
    enabled = replace(
        defaults,
        providers=replace(
            defaults.providers,
            llm=replace(defaults.providers.llm, enabled=True, name="ollama"),
        ),
    )
    prompts = []

    class CapturingProvider:
        def complete_text(self, prompt):
            prompts.append(prompt)
            return "Prioritize the first company."

    monkeypatch.setattr(web_app, "_settings", lambda: enabled)
    monkeypatch.setattr(web_app, "build_llm_provider", lambda *args: CapturingProvider())

    started = client.post("/chat/workspace/new", follow_redirects=False)
    thread_id = started.headers["location"].split("thread=", 1)[1]
    empty_thread = client.get(started.headers["location"])
    response = client.post(
        "/chat",
        data={"thread": thread_id, "message": "Which company should we prioritize?"},
    )

    assert started.status_code == 303
    assert "Ask your workspace" in empty_thread.text
    assert response.status_code == 200
    assert "Prioritize the first company" in response.text
    assert "first.example" in prompts[0]
    assert "second.example" in prompts[0]
    assert "No single prospect is selected" in prompts[0]
    assert len(web_app.chat_store.list(thread_id)) == 2


def test_chat_includes_only_the_last_eight_messages_as_context(monkeypatch):
    monkeypatch.setattr(web_app, "build_extraction_providers", lambda *args: [FakeProvider()])
    analysis = client.post("/analyze", data={"domain": "example.com"}, follow_redirects=False)
    wait_for_run(analysis)
    for index in range(10):
        role = "user" if index % 2 == 0 else "assistant"
        web_app.chat_store.append("example.com", role, f"history-{index}")

    defaults = AppSettings()
    enabled = replace(
        defaults,
        providers=replace(
            defaults.providers,
            llm=replace(defaults.providers.llm, enabled=True, name="ollama"),
        ),
    )
    prompts = []

    class CapturingProvider:
        def complete_text(self, prompt):
            prompts.append(prompt)
            return "Current answer"

    monkeypatch.setattr(web_app, "_settings", lambda: enabled)
    monkeypatch.setattr(web_app, "build_llm_provider", lambda *args: CapturingProvider())

    response = client.post(
        "/chat",
        data={"prospect": "example.com", "message": "current-question"},
    )

    assert response.status_code == 200
    assert "history-0" not in prompts[0]
    assert "history-1" not in prompts[0]
    for index in range(2, 10):
        assert f"history-{index}" in prompts[0]
    assert prompts[0].count("current-question") == 1


def test_chat_keeps_conversations_independent_and_can_clear(monkeypatch):
    monkeypatch.setattr(web_app, "build_extraction_providers", lambda *args: [FakeProvider()])
    first_run = client.post("/analyze", data={"domain": "first.example"}, follow_redirects=False)
    second_run = client.post("/analyze", data={"domain": "second.example"}, follow_redirects=False)
    wait_for_run(first_run)
    wait_for_run(second_run)
    defaults = AppSettings()
    enabled = replace(
        defaults,
        providers=replace(
            defaults.providers,
            llm=replace(defaults.providers.llm, enabled=True, name="ollama"),
        ),
    )
    monkeypatch.setattr(web_app, "_settings", lambda: enabled)
    web_app.chat_store.append("first.example", "user", "First private thread")
    web_app.chat_store.append("second.example", "user", "Second private thread")

    first = client.get("/chat?prospect=first.example")
    assert "First private thread" in first.text
    assert first.text.count("First private thread") == 2
    assert first.text.count("Second private thread") == 1

    cleared = client.post("/chat/first.example/clear", follow_redirects=False)
    assert cleared.status_code == 303
    assert cleared.headers["location"] == "/chat?prospect=first.example"
    assert web_app.chat_store.list("first.example") == []
    assert len(web_app.chat_store.list("second.example")) == 1


def test_chat_provider_error_preserves_existing_messages(monkeypatch):
    monkeypatch.setattr(web_app, "build_extraction_providers", lambda *args: [FakeProvider()])
    analysis = client.post("/analyze", data={"domain": "example.com"}, follow_redirects=False)
    wait_for_run(analysis)
    web_app.chat_store.append("example.com", "assistant", "Earlier answer")

    defaults = AppSettings()
    enabled = replace(
        defaults,
        providers=replace(
            defaults.providers,
            llm=replace(defaults.providers.llm, enabled=True, name="ollama"),
        ),
    )

    class BrokenProvider:
        def complete_text(self, prompt):
            raise RuntimeError("provider unavailable")

    monkeypatch.setattr(web_app, "_settings", lambda: enabled)
    monkeypatch.setattr(web_app, "build_llm_provider", lambda *args: BrokenProvider())

    response = client.post(
        "/chat",
        data={"prospect": "example.com", "message": "Keep this question"},
    )

    assert response.status_code == 200
    assert "Earlier answer" in response.text
    assert "Keep this question" in response.text
    assert "could not answer" in response.text
    assert [item.role for item in web_app.chat_store.list("example.com")] == [
        "assistant",
        "user",
    ]


def test_discovery_starts_a_run_and_analyzes_found_domains(monkeypatch):
    defaults = AppSettings()
    enabled = replace(
        defaults,
        providers=replace(defaults.providers, serpapi_enabled=True),
    )

    class FakeDiscovery:
        name = "serpapi"

        def discover(self, query, limit=10):
            assert query == "B2B booking software"
            return [
                DiscoveredCompany("First", "first.example"),
                DiscoveredCompany("Duplicate", "first.example"),
                DiscoveredCompany("Second", "second.example"),
            ][:limit]

    monkeypatch.setattr(web_app, "_settings", lambda: enabled)
    monkeypatch.setattr(web_app, "build_discovery_provider", lambda *args: FakeDiscovery())
    monkeypatch.setattr(web_app, "build_extraction_providers", lambda *args: [FakeProvider()])
    monkeypatch.setattr(web_app, "build_llm_provider", lambda *args: NoopLLMProvider())

    response = client.post(
        "/analyze/discover",
        data={"query": "B2B booking software", "limit": 10},
        follow_redirects=False,
    )
    payload = wait_for_run(response)

    assert response.status_code == 303
    assert payload["source"] == "discovery"
    assert payload["query"] == "B2B booking software"
    assert payload["domains"] == ["first.example", "second.example"]
    assert payload["status"] == "Completed"


def test_discovery_requires_a_configured_provider():
    response = client.post(
        "/analyze/discover",
        data={"query": "B2B software", "limit": 10},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/analyze?error=discovery-configuration"


def test_prospect_export_and_delete_selected_clear_chat(monkeypatch):
    monkeypatch.setattr(web_app, "build_extraction_providers", lambda *args: [FakeProvider()])
    monkeypatch.setattr(web_app, "build_llm_provider", lambda *args: NoopLLMProvider())
    analysis = client.post("/analyze", data={"domain": "example.com"}, follow_redirects=False)
    wait_for_run(analysis)
    web_app.chat_store.append("example.com", "user", "Saved conversation")

    exported = client.get("/prospects/export.csv?domains=example.com")
    deleted = client.post(
        "/prospects/delete",
        data={"domains": "example.com"},
        follow_redirects=False,
    )

    assert exported.status_code == 200
    assert exported.headers["content-type"].startswith("text/csv")
    assert "example.com" in exported.text
    assert deleted.status_code == 303
    assert web_app.memory_results.get("example.com") is None
    assert web_app.chat_store.list("example.com") == []


def test_chat_sidebar_lists_threads_and_new_chat_picker(monkeypatch):
    monkeypatch.setattr(web_app, "build_extraction_providers", lambda *args: [FakeProvider()])
    monkeypatch.setattr(web_app, "build_llm_provider", lambda *args: NoopLLMProvider())
    analysis = client.post("/analyze", data={"domain": "example.com"}, follow_redirects=False)
    wait_for_run(analysis)
    web_app.chat_store.append("example.com", "user", "Recent question")
    defaults = AppSettings()
    enabled = replace(
        defaults,
        providers=replace(
            defaults.providers,
            llm=replace(defaults.providers.llm, enabled=True, name="ollama"),
        ),
    )
    monkeypatch.setattr(web_app, "_settings", lambda: enabled)

    response = client.get("/chat?new=true")

    assert "Recent question" in response.text
    assert 'class="sidebar-thread-list"' in response.text
    assert "Start a conversation" in response.text
    assert 'data-lead-picker-search' in response.text


def test_first_registration_enables_local_login_and_logout(monkeypatch, tmp_path):
    client.cookies.clear()
    monkeypatch.setattr(web_app, "auth_store", LocalAuthStore(tmp_path / "empty-auth.db"))
    setup_redirect = client.get("/prospects", follow_redirects=False)
    setup_api = client.get("/api/runs/missing")

    assert setup_redirect.headers["location"] == "/register"
    assert setup_api.status_code == 401

    register = client.post(
        "/register",
        data={
            "organization_name": "Acme Research",
            "name": "Ada Owner",
            "email": "ada@example.com",
            "password": "secure-password",
        },
        follow_redirects=False,
    )

    assert register.status_code == 303
    assert register.headers["location"] == "/prospects"
    assert "prospectsift_session" in register.headers["set-cookie"]
    assert client.get("/prospects").status_code == 200

    logout = client.post("/logout", follow_redirects=False)
    protected = client.get("/prospects", follow_redirects=False)
    unauthorized_api = client.get("/api/runs/missing")
    bad_login = client.post(
        "/login",
        data={"email": "ada@example.com", "password": "wrong-password"},
    )
    login = client.post(
        "/login",
        data={"email": "ada@example.com", "password": "secure-password"},
        follow_redirects=False,
    )

    assert logout.status_code == 303
    assert protected.headers["location"].startswith("/login?next=")
    assert protected.headers["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in protected.headers["content-security-policy"]
    assert unauthorized_api.status_code == 401
    assert bad_login.status_code == 400
    assert login.status_code == 303


def test_owner_manages_organization_members_and_uses_fixed_intake_widget(monkeypatch, tmp_path):
    client.cookies.clear()
    monkeypatch.setattr(web_app, "auth_store", LocalAuthStore(tmp_path / "owner-auth.db"))
    client.post(
        "/register",
        data={
            "organization_name": "Acme",
            "name": "Ada",
            "email": "ada@example.com",
            "password": "secure-password",
        },
    )
    general = client.get("/settings/general")
    assert "Organization" in general.text
    assert 'data-intake-support' in general.text
    assert 'action="/settings/intake"' not in general.text
    assert "Connection details" not in general.text
    initial_page = client.get("/prospects")
    assert "intake-widget.js" not in initial_page.text
    assert 'data-intake-support' in initial_page.text
    assert 'class="sidebar-account"' in initial_page.text
    assert 'class="account-menu"' not in initial_page.text
    assert "v0.1.0" in initial_page.text
    assert "pk_live_i3PL3VwnFx8TF-yIcm2pu4hzEfEcPgud" in initial_page.text

    organization = client.post(
        "/settings/organization",
        data={"name": "Acme Research"},
        follow_redirects=False,
    )
    member = client.post(
        "/settings/members",
        data={
            "name": "Grace Member",
            "email": "grace@example.com",
            "password": "another-password",
        },
        follow_redirects=False,
    )
    widget_settings = client.post(
        "/settings/intake",
        data={
            "workspace_key": "pk_live_test",
            "embed_slug": "main-chat-widget",
            "api_base_url": "https://api.intake.es/v1",
        },
        follow_redirects=False,
    )
    page = client.get("/prospects")

    assert organization.status_code == member.status_code == 303
    assert widget_settings.status_code == 404
    assert "intake-widget.js" not in page.text
    assert "window.IntakeWidget.open()" not in page.text
    assert "ada@example.com" in page.text
    assert "Acme Research" in page.text

    scripts = client.get("/static/js/app.js")
    assert 'window.IntakeWidget.open()' in scripts.text
    assert 'script.src = "https://app.intake.es/intake-widget.js"' in scripts.text
    assert 'data-intake-support' in scripts.text
    assert ".w-launcher-wrap { display: none !important; }" in scripts.text


def test_prospect_detail_tabs_and_dense_list_have_working_controls(monkeypatch):
    monkeypatch.setattr(web_app, "build_extraction_providers", lambda *args: [FakeProvider()])
    monkeypatch.setattr(web_app, "build_llm_provider", lambda *args: NoopLLMProvider())
    analysis = client.post("/analyze", data={"domain": "example.com"}, follow_redirects=False)
    wait_for_run(analysis)

    detail = client.get("/prospects/example.com")
    prospects = client.get("/prospects")
    scripts = client.get("/static/js/app.js")
    styles = client.get("/static/css/app.css")

    assert 'role="tablist"' in detail.text
    assert detail.text.count('role="tabpanel"') == 4
    assert "activateRecordTab" in scripts.text
    assert "ArrowRight" in scripts.text
    assert '<col class="column-company">' in prospects.text
    assert ".prospect-table { min-width: 900px; table-layout: fixed; }" in styles.text
    assert ".workspace-table-wrap { min-height:" not in styles.text
