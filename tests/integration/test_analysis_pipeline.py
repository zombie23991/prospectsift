from tests.fixtures import FakeProvider

from prospectsift.api import analyze_domain
from prospectsift.config import AnalysisConfig


def test_analysis_pipeline_with_fake_provider():
    result = analyze_domain("example.com", config=AnalysisConfig(extraction_providers=("requests",)), providers=[FakeProvider()])
    assert result.domain == "example.com"
    assert result.score.total > 0
    assert result.messaging.status == "skipped"
