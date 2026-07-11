import json
import sqlite3
from datetime import UTC, datetime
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
                INSERT INTO results (domain, category, score, payload, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(domain) DO UPDATE SET
                    category = excluded.category,
                    score = excluded.score,
                    payload = excluded.payload,
                    updated_at = excluded.updated_at
                """,
                (
                    result.domain,
                    result.category,
                    result.score.total,
                    json.dumps(result.to_dict(), ensure_ascii=False),
                    datetime.now(UTC).isoformat(),
                ),
            )

    def get(self, identifier: str) -> ResearchResult | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT payload FROM results WHERE domain = ?", (identifier,)
            ).fetchone()
        return self._decode(row[0]) if row else None

    def list(
        self,
        *,
        limit: int | None = None,
        offset: int = 0,
        category: str | None = None,
        sort_by_score: bool = False,
        descending: bool = True,
    ) -> list[ResearchResult]:
        clauses: list[str] = []
        parameters: list[object] = []
        if category is not None:
            clauses.append("category = ?")
            parameters.append(category)
        query = "SELECT payload FROM results"
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        if sort_by_score:
            query += " ORDER BY score " + ("DESC" if descending else "ASC")
        else:
            query += " ORDER BY updated_at DESC, domain ASC"
        if limit is not None:
            if limit < 0:
                raise ValueError("limit cannot be negative")
            query += " LIMIT ? OFFSET ?"
            parameters.extend((limit, max(0, offset)))
        elif offset:
            query += " LIMIT -1 OFFSET ?"
            parameters.append(max(0, offset))
        with self._connect() as connection:
            rows = connection.execute(query, parameters).fetchall()
        return [self._decode(row[0]) for row in rows]

    def delete(self, identifier: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM results WHERE domain = ?", (identifier,))
        return cursor.rowcount > 0

    @staticmethod
    def _decode(payload: str) -> ResearchResult:
        try:
            data = json.loads(payload)
        except json.JSONDecodeError as exc:
            raise ValueError("stored research result contains invalid JSON") from exc
        return ResearchResult.from_dict(data)

    def _init_db(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS results (
                    domain TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT '',
                    score INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL DEFAULT ''
                )
                """
            )
            columns = {
                row[1] for row in connection.execute("PRAGMA table_info(results)").fetchall()
            }
            migrations = {
                "category": "ALTER TABLE results ADD COLUMN category TEXT NOT NULL DEFAULT ''",
                "score": "ALTER TABLE results ADD COLUMN score INTEGER NOT NULL DEFAULT 0",
                "updated_at": "ALTER TABLE results ADD COLUMN updated_at TEXT NOT NULL DEFAULT ''",
            }
            for column, statement in migrations.items():
                if column not in columns:
                    connection.execute(statement)
            rows = connection.execute(
                "SELECT domain, payload FROM results WHERE category = '' OR updated_at = ''"
            ).fetchall()
            for domain, payload in rows:
                try:
                    result = self._decode(payload)
                except ValueError:
                    continue
                connection.execute(
                    "UPDATE results SET category = ?, score = ?, updated_at = ? WHERE domain = ?",
                    (
                        result.category,
                        result.score.total,
                        datetime.now(UTC).isoformat(),
                        domain,
                    ),
                )

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=30)
