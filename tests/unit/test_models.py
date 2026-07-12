from tests.fixtures import FakeProvider

from prospectsift.api import analyze_domain, infer_company
from prospectsift.config import AnalysisConfig


def test_research_result_serializes_to_dict():
    result = analyze_domain("example.com", config=AnalysisConfig(extraction_providers=("requests",)), providers=[FakeProvider()])
    payload = result.to_dict()
    assert payload["domain"] == "example.com"
    assert payload["score"]["total"] >= 0
    assert payload["research_fields"]["summary"] == "Booking software for teams"


def test_company_name_does_not_use_an_unrelated_tagline():
    assert infer_company("acme-platform.com", "Automate your operations with AI") == "Acme Platform"
    assert infer_company("acme.com", "Acme | Business software") == "Acme"
    assert infer_company("acme.com", "Any title", "Acme Corporation") == "Acme Corporation"
