from tests.fixtures import SYNTHETIC_HTML

from prospectsift.config import AnalysisConfig
from prospectsift.providers.extraction.commoncrawl import CommonCrawlProvider


class IndexResponse:
    status_code = 200
    text = '{"url":"https://example.com/","filename":"x","offset":"0","length":"10"}\n'

    def raise_for_status(self):
        return None


def test_commoncrawl_provider_uses_mocked_helpers(monkeypatch):
    monkeypatch.setattr("prospectsift.providers.extraction.commoncrawl.fetch_index_records", lambda domain, config: [{"url": "https://example.com/", "timestamp": "", "filename": "x", "offset": "0", "length": "10"}])
    monkeypatch.setattr("prospectsift.providers.extraction.commoncrawl.download_html_fragment", lambda record, config: SYNTHETIC_HTML)
    site = CommonCrawlProvider().extract("example.com", AnalysisConfig(max_pages=1))
    assert site.pages[0].title == "Example SaaS"
