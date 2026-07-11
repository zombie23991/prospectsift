from tests.fixtures import FakeProvider

from prospectsift.api import analyze_domain
from prospectsift.config import AnalysisConfig


def test_research_result_serializes_to_dict():
    result = analyze_domain("example.com", config=AnalysisConfig(extraction_providers=("requests",)), providers=[FakeProvider()])
    payload = result.to_dict()
    assert payload["domain"] == "example.com"
    assert payload["score"]["total"] >= 0
    assert payload["research_fields"]["summary"] == "Booking software for teams"
