from tests.fixtures import FakeProvider

from prospectsift.api import analyze_domain
from prospectsift.config import AnalysisConfig
from prospectsift.extraction.pipeline import extract_with_fallback


def test_analysis_pipeline_with_fake_provider():
    result = analyze_domain("example.com", config=AnalysisConfig(extraction_providers=("requests",)), providers=[FakeProvider()])
    assert result.domain == "example.com"
    assert result.score.total > 0
    assert result.messaging.status == "skipped"


class FailingProvider:
    name = "failing"

    def extract(self, domain, config):
        raise RuntimeError("offline")


def test_extraction_pipeline_falls_back_after_provider_failure():
    site = extract_with_fallback(
        "example.com",
        [FailingProvider(), FakeProvider()],
        AnalysisConfig(extraction_providers=("requests",)),
    )
    assert site.source == "fake"
    assert site.pages
