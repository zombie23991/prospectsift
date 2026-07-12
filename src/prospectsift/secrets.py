from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol

SECRET_ENV_NAMES = {
    "firecrawl.api_key": ("FIRECRAWL_API_KEY", "FIRECRAWL_KEY"),
    "serpapi.api_key": ("SERPAPI_API_KEY", "SERPAPI_KEY"),
    "openai_compatible.api_key": ("PROSPECTSIFT_OPENAI_COMPATIBLE_API_KEY",),
    "ai_api.api_key": ("PROSPECTSIFT_AI_API_KEY",),
    "ai_api.openai.api_key": ("OPENAI_API_KEY",),
    "ai_api.anthropic.api_key": ("ANTHROPIC_API_KEY",),
    "ai_api.gemini.api_key": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
}


class SecretStore(Protocol):
    @property
    def source(self) -> str:
        ...

    def get(self, key: str) -> str | None:
        ...

    def set(self, key: str, value: str) -> None:
        ...

    def delete(self, key: str) -> bool:
        ...


class EnvironmentSecretStore:
    source = "environment"

    def __init__(self, environment: Mapping[str, str] | None = None) -> None:
        self._environment = os.environ if environment is None else environment

    def get(self, key: str) -> str | None:
        for name in SECRET_ENV_NAMES.get(key, (key,)):
            value = self._environment.get(name, "").strip()
            if value:
                return value
        return None

    def set(self, key: str, value: str) -> None:
        raise RuntimeError("environment secrets cannot be changed from the application")

    def delete(self, key: str) -> bool:
        raise RuntimeError("environment secrets cannot be changed from the application")


class MemorySecretStore:
    source = "session"

    def __init__(self) -> None:
        self._values: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        return self._values.get(key)

    def set(self, key: str, value: str) -> None:
        if not value:
            raise ValueError("secret cannot be empty")
        self._values[key] = value

    def delete(self, key: str) -> bool:
        return self._values.pop(key, None) is not None


class MappingSecretStore:
    def __init__(self, values: Mapping[str, str], source: str = "config file") -> None:
        self._values = dict(values)
        self.source = source

    def get(self, key: str) -> str | None:
        return self._values.get(key)

    def set(self, key: str, value: str) -> None:
        raise RuntimeError("this secret store is read-only")

    def delete(self, key: str) -> bool:
        raise RuntimeError("this secret store is read-only")


class KeyringSecretStore:
    source = "system keyring"

    def __init__(self, service_name: str = "prospectsift") -> None:
        try:
            import keyring  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError("Install the keyring extra: pip install 'prospectsift[keyring]'") from exc
        self._keyring = keyring
        self._service_name = service_name

    def get(self, key: str) -> str | None:
        return self._keyring.get_password(self._service_name, key)

    def set(self, key: str, value: str) -> None:
        if not value:
            raise ValueError("secret cannot be empty")
        self._keyring.set_password(self._service_name, key, value)

    def delete(self, key: str) -> bool:
        try:
            self._keyring.delete_password(self._service_name, key)
        except Exception:
            return False
        return True


class ChainedSecretStore:
    """Read from the first configured store and write to the preferred store."""

    def __init__(self, *stores: SecretStore, writable: SecretStore | None = None) -> None:
        if not stores:
            raise ValueError("at least one secret store is required")
        self._stores = stores
        self._writable = writable or stores[0]

    @property
    def source(self) -> str:
        return self._writable.source

    def get(self, key: str) -> str | None:
        for store in self._stores:
            value = store.get(key)
            if value:
                return value
        return None

    def set(self, key: str, value: str) -> None:
        self._writable.set(key, value)

    def delete(self, key: str) -> bool:
        return self._writable.delete(key)


@dataclass(frozen=True)
class SecretMetadata:
    provider: str
    configured: bool
    secret_source: str
    last_four: str
    updated_at: str

    @property
    def masked(self) -> str:
        return f"********{self.last_four}" if self.configured else "Not configured"


def secret_metadata(provider: str, key: str, store: SecretStore) -> SecretMetadata:
    value = store.get(key)
    return SecretMetadata(
        provider=provider,
        configured=bool(value),
        secret_source=store.source if value else "none",
        last_four=value[-4:] if value else "",
        updated_at=datetime.now(UTC).isoformat() if value else "",
    )


def redact(text: str, secrets: Sequence[str | None]) -> str:
    result = text
    for secret in secrets:
        if secret:
            result = result.replace(secret, "[redacted]")
    return result[:300]
