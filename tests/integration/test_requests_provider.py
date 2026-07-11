from tests.fixtures import SYNTHETIC_HTML

from prospectsift.config import AnalysisConfig
from prospectsift.providers.extraction.requests import RequestsProvider


class Response:
    url = "https://example.com"
    text = SYNTHETIC_HTML
    headers = {"content-type": "text/html; charset=utf-8"}
    apparent_encoding = "utf-8"

    def raise_for_status(self):
        return None


def test_requests_provider_uses_mocked_requests(monkeypatch):
    monkeypatch.setattr("requests.get", lambda *args, **kwargs: Response())
    site = RequestsProvider().extract("example.com", AnalysisConfig(max_pages=1))
    assert site.pages[0].title == "Example SaaS"
