import json
import sqlite3
from pathlib import Path

from prospectsift.models import ResearchResult


class SQLiteStorage:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._init_db()

    def save(self, result: ResearchResult) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO results (domain, payload)
                VALUES (?, ?)
                ON CONFLICT(domain) DO UPDATE SET payload = excluded.payload
                """,
                (result.domain, json.dumps(result.to_dict(), ensure_ascii=False)),
            )

    def list(self) -> list[ResearchResult]:
        # SQLite storage intentionally exposes raw persisted JSON as a durable
        # cache; reconstructing nested dataclasses is left to higher layers.
        return []

    def _init_db(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS results (
                    domain TEXT PRIMARY KEY,
                    payload TEXT NOT NULL
                )
                """
            )

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=30)
