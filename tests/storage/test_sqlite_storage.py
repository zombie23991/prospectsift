import sqlite3

from tests.fixtures import FakeProvider

from prospectsift.api import analyze_domain
from prospectsift.config import AnalysisConfig
from prospectsift.storage.sqlite import SQLiteStorage


def test_sqlite_storage_persists_json_payload(tmp_path):
    path = tmp_path / "prospects.db"
    storage = SQLiteStorage(path)
    analyze_domain("example.com", config=AnalysisConfig(extraction_providers=("requests",)), providers=[FakeProvider()], storage=storage)
    with sqlite3.connect(path) as connection:
        row = connection.execute("SELECT domain, payload FROM results").fetchone()
    assert row[0] == "example.com"
    assert "Example SaaS" in row[1]
