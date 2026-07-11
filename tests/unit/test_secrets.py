from prospectsift.secrets import EnvironmentSecretStore, MemorySecretStore, secret_metadata


def test_memory_secret_store_masks_without_exposing_value():
    store = MemorySecretStore()
    store.set("firecrawl.api_key", "synthetic-secret-a8f2")
    metadata = secret_metadata("firecrawl", "firecrawl.api_key", store)
    assert metadata.masked == "••••••••a8f2"
    assert "synthetic-secret" not in repr(metadata)
    assert store.delete("firecrawl.api_key") is True


def test_environment_secret_store_supports_deprecated_alias():
    store = EnvironmentSecretStore({"FIRECRAWL_KEY": "synthetic-test-key"})
    assert store.get("firecrawl.api_key") == "synthetic-test-key"
