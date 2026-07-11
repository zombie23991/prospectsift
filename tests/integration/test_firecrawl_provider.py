from tests.fixtures import SYNTHETIC_HTML

from prospectsift.config import AnalysisConfig
from prospectsift.providers.extraction.firecrawl import FirecrawlProvider


class Response:
    def raise_for_status(self):
        return None

    def json(self):
        return {"data": {"rawHtml": SYNTHETIC_HTML, "metadata": {"sourceURL": "https://example.com"}}}


def test_firecrawl_provider_uses_mocked_api(monkeypatch):
    monkeypatch.setenv("FIRECRAWL_KEY", "test-key")
    monkeypatch.setattr("requests.post", lambda *args, **kwargs: Response())
    site = FirecrawlProvider().extract("example.com", AnalysisConfig(max_pages=1))
    assert site.pages[0].title == "Example SaaS"
