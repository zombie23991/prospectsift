import sqlite3

from prospectsift.storage.sqlite import SQLiteStorage


def test_sqlite_storage_creates_results_table(tmp_path):
    path = tmp_path / "prospects.db"
    SQLiteStorage(path)
    with sqlite3.connect(path) as connection:
        table = connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='results'").fetchone()
    assert table == ("results",)


def test_sqlite_storage_migrates_legacy_results_table(tmp_path):
    path = tmp_path / "legacy.db"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE results (domain TEXT PRIMARY KEY, payload TEXT NOT NULL)")
        connection.execute(
            "INSERT INTO results VALUES (?, ?)",
            ("legacy.example", '{"domain":"legacy.example","category":"Manual review","score":{"total":55}}'),
        )
    storage = SQLiteStorage(path)
    with sqlite3.connect(path) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(results)")}
    assert {"category", "score", "updated_at"} <= columns
    assert storage.list()[0].score.total == 55
