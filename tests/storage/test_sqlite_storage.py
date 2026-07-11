import sqlite3

import pytest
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


def test_sqlite_storage_rebuilds_nested_models_and_supports_crud(tmp_path):
    storage = SQLiteStorage(tmp_path / "prospects.db")
    result = analyze_domain(
        "example.com",
        config=AnalysisConfig(extraction_providers=("requests",)),
        providers=[FakeProvider()],
        storage=storage,
    )
    loaded = storage.get("example.com")
    assert loaded == result
    assert loaded is not None
    assert loaded.pages[0].title == "Example SaaS"
    assert loaded.score.breakdown.total == result.score.breakdown.total
    assert storage.list(limit=1, offset=0, sort_by_score=True) == [result]
    assert storage.list(category=result.category) == [result]
    assert storage.delete("example.com") is True
    assert storage.get("example.com") is None


def test_sqlite_storage_reads_incomplete_legacy_payload(tmp_path):
    path = tmp_path / "legacy.db"
    storage = SQLiteStorage(path)
    with sqlite3.connect(path) as connection:
        connection.execute(
            "INSERT INTO results (domain, payload) VALUES (?, ?)",
            ("legacy.example", '{"domain":"legacy.example","score":{"total":12}}'),
        )
    result = storage.get("legacy.example")
    assert result is not None
    assert result.company == "Legacy"
    assert result.messaging.status == "skipped"
    assert result.pages == []


def test_sqlite_storage_reports_invalid_json(tmp_path):
    path = tmp_path / "broken.db"
    storage = SQLiteStorage(path)
    with sqlite3.connect(path) as connection:
        connection.execute(
            "INSERT INTO results (domain, payload) VALUES (?, ?)",
            ("broken.example", "not-json"),
        )
    with pytest.raises(ValueError, match="invalid JSON"):
        storage.get("broken.example")
