from tests.fixtures import FakeProvider

from prospectsift.api import analyze_domain, export_csv
from prospectsift.config import AnalysisConfig
from prospectsift.exporters.csv import serialize_results_csv


def test_export_csv_writes_expected_columns(tmp_path):
    result = analyze_domain("example.com", config=AnalysisConfig(extraction_providers=("requests",)), providers=[FakeProvider()])
    path = export_csv([result], tmp_path / "results.csv")
    text = path.read_text(encoding="utf-8")
    assert "domain,company,final_url" in text
    assert "example.com" in text
    assert "products_services" in text


def test_serialize_csv_uses_the_same_columns():
    result = analyze_domain(
        "example.com",
        config=AnalysisConfig(extraction_providers=("requests",)),
        providers=[FakeProvider()],
    )

    text = serialize_results_csv([result])

    assert text.startswith("domain,company,final_url")
    assert "example.com" in text
