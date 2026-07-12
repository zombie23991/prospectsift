import pytest
import requests

from prospectsift.api import discover_companies
from prospectsift.exceptions import DiscoveryError, ProviderConfigurationError
from prospectsift.models import DiscoveredCompany
from prospectsift.providers.discovery.serpapi import SerpAPIDiscoveryProvider


class FakeDiscoveryProvider:
    name = "fake"

    def discover(self, query, limit=10):
        return [DiscoveredCompany("Acme", "acme.example")][:limit]


def test_public_discovery_api_validates_and_delegates():
    results = discover_companies("  B2B   software  ", 10, FakeDiscoveryProvider())

    assert results == [DiscoveredCompany("Acme", "acme.example")]
    with pytest.raises(ValueError):
        discover_companies(" ", provider=FakeDiscoveryProvider())


def test_serpapi_filters_non_official_and_duplicate_domains(monkeypatch):
    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "organic_results": [
                    {"title": "Acme | Home", "link": "https://www.acme.com/"},
                    {"title": "Acme LinkedIn", "link": "https://linkedin.com/company/acme"},
                    {"title": "Acme pricing", "link": "https://acme.com/pricing"},
                    {"title": "Beta — Software", "link": "https://beta.example/"},
                ]
            }

    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: Response())
    provider = SerpAPIDiscoveryProvider("secret")

    results = provider.discover("booking software", 10)

    assert [(item.company, item.domain) for item in results] == [
        ("Acme", "acme.com"),
        ("Beta", "beta.example"),
    ]


def test_serpapi_reports_configuration_timeout_and_invalid_payload(monkeypatch):
    with pytest.raises(ProviderConfigurationError):
        SerpAPIDiscoveryProvider("").discover("software")

    def timeout(*args, **kwargs):
        raise requests.Timeout

    monkeypatch.setattr(requests, "get", timeout)
    with pytest.raises(DiscoveryError, match="timed out"):
        SerpAPIDiscoveryProvider("secret").discover("software")

    class InvalidResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return []

    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: InvalidResponse())
    with pytest.raises(DiscoveryError, match="invalid response"):
        SerpAPIDiscoveryProvider("secret").discover("software")
