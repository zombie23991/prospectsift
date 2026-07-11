import sqlite3

from prospectsift.storage.sqlite import SQLiteStorage


def test_sqlite_storage_creates_results_table(tmp_path):
    path = tmp_path / "prospects.db"
    SQLiteStorage(path)
    with sqlite3.connect(path) as connection:
        table = connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='results'").fetchone()
    assert table == ("results",)
