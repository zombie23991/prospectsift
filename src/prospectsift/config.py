from __future__ import annotations

import os
import tomllib
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


def _as_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class ResearchFieldDefinition:
    key: str
    label: str
    instructions: str


DEFAULT_RESEARCH_FIELDS = (
    ResearchFieldDefinition("summary", "Company summary", "Summarize what the company does."),
    ResearchFieldDefinition("industry", "Industry", "Identify the primary industry or category."),
    ResearchFieldDefinition(
        "business_model", "Business model", "Describe how the company appears to make money."
    ),
    ResearchFieldDefinition(
        "products_services", "Products and services", "List the main products or services offered."
    ),
    ResearchFieldDefinition(
        "target_customers", "Target customers", "Describe the customers or users being served."
    ),
    ResearchFieldDefinition(
        "locations", "Locations", "Identify headquarters, countries, or operating locations."
    ),
    ResearchFieldDefinition(
        "technologies", "Technologies", "List technologies or platforms supported by public evidence."
    ),
)


@dataclass(frozen=True)
class AnalysisSettings:
    max_pages: int = 8
    request_timeout_seconds: int = 20
    rate_limit_per_second: float = 1.0
    user_agent: str = "ProspectSift/0.1"
    respect_robots_txt: bool = True
    save_html: bool = False


@dataclass(frozen=True)
class ResearchSettings:
    fields: tuple[ResearchFieldDefinition, ...] = DEFAULT_RESEARCH_FIELDS


@dataclass(frozen=True)
class ExtractionProviderSettings:
    order: tuple[str, ...] = ("requests", "commoncrawl")
    requests_enabled: bool = True
    commoncrawl_enabled: bool = True
    commoncrawl_index: str = "CC-MAIN-2026-25"
    firecrawl_enabled: bool = False
    firecrawl_base_url: str = "https://api.firecrawl.dev"


@dataclass(frozen=True)
class LLMProviderSettings:
    enabled: bool = False
    name: str = "noop"
    ollama_enabled: bool = False
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    ollama_timeout_seconds: int = 300
    openai_compatible_enabled: bool = False
    openai_compatible_label: str = "Custom OpenAI-compatible"
    openai_compatible_base_url: str = ""
    openai_compatible_model: str = ""
    openai_compatible_timeout_seconds: int = 60
    ai_api_enabled: bool = False
    ai_api_vendor: str = "openai"
    ai_api_base_url: str = ""
    ai_api_model: str = ""
    ai_api_timeout_seconds: int = 60


@dataclass(frozen=True)
class ProviderSettings:
    extraction: ExtractionProviderSettings = field(default_factory=ExtractionProviderSettings)
    llm: LLMProviderSettings = field(default_factory=LLMProviderSettings)
    serpapi_enabled: bool = False


@dataclass(frozen=True)
class StorageSettings:
    provider: str = "memory"
    sqlite_path: str = ".prospectsift/prospects.db"


@dataclass(frozen=True)
class SecuritySettings:
    retain_extracted_content: bool = False
    retention_days: int = 30
    allow_commoncrawl: bool = True
    telemetry_enabled: bool = False


@dataclass(frozen=True)
class UISettings:
    language: str = "en"
    theme: str = "system"
    onboarding_completed: bool = False


@dataclass(frozen=True)
class AppSettings:
    environment: str = "development"
    analysis: AnalysisSettings = field(default_factory=AnalysisSettings)
    research: ResearchSettings = field(default_factory=ResearchSettings)
    providers: ProviderSettings = field(default_factory=ProviderSettings)
    storage: StorageSettings = field(default_factory=StorageSettings)
    security: SecuritySettings = field(default_factory=SecuritySettings)
    ui: UISettings = field(default_factory=UISettings)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class AnalysisConfig:
    """Compatibility configuration for the analysis pipeline."""

    max_pages: int = 8
    request_timeout: int = 20
    user_agent: str = "ProspectSift/0.1"
    rate_limit_seconds: float = 0.0
    commoncrawl_index: str = "CC-MAIN-2026-25"
    save_html: bool = False
    use_storage: bool = False
    extraction_providers: tuple[str, ...] = ("requests", "commoncrawl")
    llm_provider: str = "noop"
    language: str = "en"
    research_fields: tuple[ResearchFieldDefinition, ...] = DEFAULT_RESEARCH_FIELDS
    scoring_thresholds: dict[str, int] = field(
        default_factory=lambda: {
            "top_prospect": 85,
            "strong_prospect": 70,
            "manual_review": 55,
        }
    )

    def __post_init__(self) -> None:
        if self.max_pages < 1:
            raise ValueError("max_pages must be at least 1")
        if self.request_timeout < 1:
            raise ValueError("request_timeout must be at least 1 second")
        if self.rate_limit_seconds < 0:
            raise ValueError("rate_limit_seconds cannot be negative")
        if not self.user_agent.strip():
            raise ValueError("user_agent cannot be empty")
        if not self.extraction_providers:
            raise ValueError("at least one extraction provider is required")

    @classmethod
    def from_settings(cls, settings: AppSettings) -> AnalysisConfig:
        rate = settings.analysis.rate_limit_per_second
        extraction = settings.providers.extraction
        enabled = {
            "requests": extraction.requests_enabled,
            "commoncrawl": extraction.commoncrawl_enabled,
            "firecrawl": extraction.firecrawl_enabled,
        }
        configured_order = (*extraction.order, "requests", "firecrawl", "commoncrawl")
        extraction_providers = tuple(
            dict.fromkeys(name for name in configured_order if enabled.get(name, False))
        )
        llm_provider = settings.providers.llm.name if settings.providers.llm.enabled else "noop"
        return cls(
            max_pages=settings.analysis.max_pages,
            request_timeout=settings.analysis.request_timeout_seconds,
            user_agent=settings.analysis.user_agent,
            rate_limit_seconds=0.0 if rate <= 0 else 1.0 / rate,
            commoncrawl_index=settings.providers.extraction.commoncrawl_index,
            save_html=settings.analysis.save_html,
            use_storage=settings.storage.provider != "memory",
            extraction_providers=extraction_providers,
            llm_provider=llm_provider,
            language=settings.ui.language,
            research_fields=settings.research.fields,
        )


class SettingsResolver:
    """Resolve settings once using documented source precedence."""

    ENVIRONMENT_MAP: dict[str, tuple[str, Callable[[str], Any]]] = {
        "PROSPECTSIFT_ENV": ("environment", str),
        "PROSPECTSIFT_EXTRACTION_PROVIDERS": (
            "providers.extraction.order",
            lambda value: tuple(part.strip() for part in value.split(",") if part.strip()),
        ),
        "PROSPECTSIFT_LLM_PROVIDER": ("providers.llm.name", str),
        "PROSPECTSIFT_AI_ENABLED": ("providers.llm.enabled", _as_bool),
        "PROSPECTSIFT_STORAGE_PROVIDER": ("storage.provider", str),
        "FIRECRAWL_BASE_URL": ("providers.extraction.firecrawl_base_url", str),
        "OLLAMA_BASE_URL": ("providers.llm.ollama_base_url", str),
        "OLLAMA_MODEL": ("providers.llm.ollama_model", str),
        "OLLAMA_TIMEOUT_SECONDS": ("providers.llm.ollama_timeout_seconds", int),
        "PROSPECTSIFT_REQUEST_TIMEOUT": ("analysis.request_timeout_seconds", int),
        "PROSPECTSIFT_MAX_PAGES": ("analysis.max_pages", int),
        "PROSPECTSIFT_RATE_LIMIT_PER_SECOND": ("analysis.rate_limit_per_second", float),
        "PROSPECTSIFT_USER_AGENT": ("analysis.user_agent", str),
    }
    DEPRECATED_ENVIRONMENT_MAP = {
        "LLM_PROVIDER": "PROSPECTSIFT_LLM_PROVIDER",
        "FIRECRAWL_KEY": "FIRECRAWL_API_KEY",
        "SERPAPI_KEY": "SERPAPI_API_KEY",
    }

    def __init__(
        self,
        settings: AppSettings,
        sources: dict[str, str],
        deprecations: tuple[str, ...] = (),
        secret_values: Mapping[str, str] | None = None,
    ) -> None:
        self.settings = settings
        self._sources = sources
        self.deprecations = deprecations
        self._secret_values = dict(secret_values or {})

    @classmethod
    def load(
        cls,
        config_file: str | Path | None = None,
        *,
        environment: Mapping[str, str] | None = None,
        ui_settings: Mapping[str, Any] | None = None,
        runtime_settings: Mapping[str, Any] | None = None,
        overrides: Mapping[str, Any] | None = None,
    ) -> SettingsResolver:
        env = dict(os.environ if environment is None else environment)
        configured_file = config_file or env.get("PROSPECTSIFT_CONFIG_FILE") or "prospectsift.toml"
        values = asdict(AppSettings())
        sources = {path: "default" for path in _leaf_paths(values)}

        path = Path(configured_file)
        config_secrets: dict[str, str] = {}
        deprecations: list[str] = []
        if path.is_file():
            with path.open("rb") as handle:
                file_values = tomllib.load(handle)
            _normalize_provider_sections(file_values)
            config_secrets = _extract_config_secrets(file_values)
            if config_secrets:
                deprecations.append(
                    "Secrets are present in the TOML file; environment variables or keyring are safer."
                )
            _apply(values, file_values, sources, "config_file")

        env_values: dict[str, Any] = {}
        for old, new in cls.DEPRECATED_ENVIRONMENT_MAP.items():
            if old in env and new not in env:
                env[new] = env[old]
                deprecations.append(f"{old} is deprecated; use {new}")
        for name, (setting_path, converter) in cls.ENVIRONMENT_MAP.items():
            if name in env and env[name] != "":
                _set_path(env_values, setting_path, converter(env[name]))
        _apply(values, env_values, sources, "environment")
        _apply(values, ui_settings or {}, sources, "ui_settings")
        _apply(values, runtime_settings or {}, sources, "runtime")
        _apply(values, overrides or {}, sources, "explicit")

        settings = _settings_from_dict(values)
        _validate_settings(settings)
        return cls(settings, sources, tuple(deprecations), config_secrets)

    def source_for(self, path: str) -> str:
        if any(part in path.lower() for part in ("key", "secret", "token", "password")):
            return "secret"
        return self._sources.get(path, "unknown")

    def masked_dict(self) -> dict[str, Any]:
        return self.settings.to_dict()

    def secret_for(self, key: str) -> str | None:
        return self._secret_values.get(key)

    @property
    def config_secrets(self) -> Mapping[str, str]:
        return dict(self._secret_values)


def _settings_from_dict(data: dict[str, Any]) -> AppSettings:
    analysis = data.get("analysis", {})
    providers = data.get("providers", {})
    research = data.get("research", {})
    extraction = providers.get("extraction", {})
    llm = providers.get("llm", {})
    storage = data.get("storage", {})
    security = data.get("security", {})
    ui = data.get("ui", {})
    return AppSettings(
        environment=str(data.get("environment", "development")),
        analysis=AnalysisSettings(**_known(AnalysisSettings, analysis)),
        research=ResearchSettings(fields=_research_fields_from_data(research)),
        providers=ProviderSettings(
            extraction=ExtractionProviderSettings(
                **_known(ExtractionProviderSettings, extraction, tuple_fields={"order"})
            ),
            llm=LLMProviderSettings(**_known(LLMProviderSettings, llm)),
            serpapi_enabled=bool(providers.get("serpapi_enabled", False)),
        ),
        storage=StorageSettings(**_known(StorageSettings, storage)),
        security=SecuritySettings(**_known(SecuritySettings, security)),
        ui=UISettings(**_known(UISettings, ui)),
    )


def _known(model: type[Any], data: Any, tuple_fields: set[str] | None = None) -> dict[str, Any]:
    if not isinstance(data, dict):
        return {}
    fields = model.__dataclass_fields__
    result = {key: value for key, value in data.items() if key in fields}
    for key in tuple_fields or set():
        if key in result and isinstance(result[key], list):
            result[key] = tuple(result[key])
    return result


def _research_fields_from_data(data: Any) -> tuple[ResearchFieldDefinition, ...]:
    if not isinstance(data, dict) or "fields" not in data:
        return DEFAULT_RESEARCH_FIELDS
    raw_fields = data.get("fields")
    if not isinstance(raw_fields, (list, tuple)):
        return DEFAULT_RESEARCH_FIELDS
    fields: list[ResearchFieldDefinition] = []
    for item in raw_fields:
        if not isinstance(item, dict):
            continue
        key = str(item.get("key", "")).strip()
        label = str(item.get("label", "")).strip()
        instructions = str(item.get("instructions", "")).strip()
        if key and label and instructions:
            fields.append(ResearchFieldDefinition(key, label, instructions))
    return tuple(fields)


def _apply(
    target: dict[str, Any],
    incoming: Mapping[str, Any],
    sources: dict[str, str],
    source: str,
    prefix: str = "",
) -> None:
    for key, value in incoming.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, Mapping) and isinstance(target.get(key), dict):
            _apply(target[key], value, sources, source, path)
        else:
            target[key] = value
            sources[path] = source


def _set_path(target: dict[str, Any], path: str, value: Any) -> None:
    current = target
    parts = path.split(".")
    for part in parts[:-1]:
        current = current.setdefault(part, {})
    current[parts[-1]] = value


def _leaf_paths(data: Mapping[str, Any], prefix: str = "") -> list[str]:
    paths: list[str] = []
    for key, value in data.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, Mapping):
            paths.extend(_leaf_paths(value, path))
        else:
            paths.append(path)
    return paths


def _validate_settings(settings: AppSettings) -> None:
    if settings.analysis.max_pages < 1:
        raise ValueError("analysis.max_pages must be at least 1")
    if settings.analysis.request_timeout_seconds < 1:
        raise ValueError("analysis.request_timeout_seconds must be at least 1")
    if settings.analysis.rate_limit_per_second < 0:
        raise ValueError("analysis.rate_limit_per_second cannot be negative")
    if settings.storage.provider not in {"memory", "sqlite"}:
        raise ValueError("storage.provider must be memory or sqlite")
    if settings.ui.theme not in {"light", "dark", "system"}:
        raise ValueError("ui.theme must be light, dark, or system")
    if settings.providers.llm.ai_api_vendor not in {"openai", "anthropic", "gemini", "custom"}:
        raise ValueError("providers.llm.ai_api_vendor must be openai, anthropic, gemini, or custom")
    if len(settings.research.fields) > 20:
        raise ValueError("research.fields supports at most 20 fields")
    field_keys = [item.key for item in settings.research.fields]
    if len(field_keys) != len(set(field_keys)):
        raise ValueError("research.fields keys must be unique")
    for item in settings.research.fields:
        if not item.key.replace("_", "").isalnum() or not item.key[0].isalpha():
            raise ValueError("research field keys must start with a letter and use letters, numbers, or underscores")
        if len(item.label) > 80 or len(item.instructions) > 300:
            raise ValueError("research field labels or instructions are too long")


def _extract_config_secrets(data: dict[str, Any]) -> dict[str, str]:
    providers = data.get("providers")
    if not isinstance(providers, dict):
        return {}
    secrets: dict[str, str] = {}
    for section, key in (
        ("firecrawl", "firecrawl.api_key"),
        ("serpapi", "serpapi.api_key"),
        ("openai_compatible", "openai_compatible.api_key"),
        ("ai_api", "ai_api.api_key"),
    ):
        values = providers.get(section)
        if isinstance(values, dict):
            value = values.pop("api_key", None)
            if isinstance(value, str) and value.strip():
                secrets[key] = value.strip()
    return secrets


def _normalize_provider_sections(data: dict[str, Any]) -> None:
    providers = data.get("providers")
    if not isinstance(providers, dict):
        return
    extraction = providers.setdefault("extraction", {})
    llm = providers.setdefault("llm", {})
    if not isinstance(extraction, dict) or not isinstance(llm, dict):
        return
    requests_values = providers.get("requests")
    if isinstance(requests_values, dict) and "enabled" in requests_values:
        extraction["requests_enabled"] = requests_values["enabled"]
    commoncrawl = providers.get("commoncrawl")
    if isinstance(commoncrawl, dict):
        if "enabled" in commoncrawl:
            extraction["commoncrawl_enabled"] = commoncrawl["enabled"]
        if "index" in commoncrawl:
            extraction["commoncrawl_index"] = commoncrawl["index"]
    firecrawl = providers.get("firecrawl")
    if isinstance(firecrawl, dict):
        if "enabled" in firecrawl:
            extraction["firecrawl_enabled"] = firecrawl["enabled"]
        if "base_url" in firecrawl:
            extraction["firecrawl_base_url"] = firecrawl["base_url"]
    serpapi = providers.get("serpapi")
    if isinstance(serpapi, dict) and "enabled" in serpapi:
        providers["serpapi_enabled"] = serpapi["enabled"]
    ollama = providers.get("ollama")
    if isinstance(ollama, dict):
        for source, destination in (
            ("enabled", "ollama_enabled"),
            ("base_url", "ollama_base_url"),
            ("model", "ollama_model"),
            ("timeout_seconds", "ollama_timeout_seconds"),
        ):
            if source in ollama:
                llm[destination] = ollama[source]
    compatible = providers.get("openai_compatible")
    if isinstance(compatible, dict):
        for source, destination in (
            ("enabled", "openai_compatible_enabled"),
            ("label", "openai_compatible_label"),
            ("base_url", "openai_compatible_base_url"),
            ("model", "openai_compatible_model"),
            ("timeout_seconds", "openai_compatible_timeout_seconds"),
        ):
            if source in compatible:
                llm[destination] = compatible[source]
    ai_api = providers.get("ai_api")
    if isinstance(ai_api, dict):
        for source, destination in (
            ("enabled", "ai_api_enabled"),
            ("vendor", "ai_api_vendor"),
            ("base_url", "ai_api_base_url"),
            ("model", "ai_api_model"),
            ("timeout_seconds", "ai_api_timeout_seconds"),
        ):
            if source in ai_api:
                llm[destination] = ai_api[source]
