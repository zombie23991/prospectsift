import sqlite3
from pathlib import Path
from typing import Any

from app.config import DB_PATH


LEAD_COLUMNS = [
    "company",
    "domain",
    "final_url",
    "title",
    "description",
    "segment",
    "business_model",
    "product_summary",
    "pricing",
    "integrations",
    "target_audience",
    "region",
    "support_channels",
    "languages",
    "people",
    "emails",
    "company_linkedin",
    "traction_signals",
    "size_hints",
    "volume_signals",
    "support_complexity_signals",
    "support_maturity_signals",
    "detected_support_tools",
    "volume_score",
    "support_complexity_score",
    "low_support_maturity_score",
    "contactability_score",
    "timing_score",
    "total_score",
    "icp_fit_score",
    "icp_fit_reason",
    "category",
    "support_maturity",
    "pain_hypothesis",
    "why_this_lead",
    "best_persona_to_contact",
    "contact_priority",
    "action_plan",
    "first_message_angle",
    "first_message",
    "follow_up_1",
    "follow_up_2",
    "risk_notes",
    "analyzed_pages",
    "source",
    "status",
    "ai_status",
    "created_at",
]

INTEGER_COLUMNS = {
    "volume_score",
    "support_complexity_score",
    "low_support_maturity_score",
    "contactability_score",
    "timing_score",
    "total_score",
    "icp_fit_score",
}


def init_db(db_path: Path = DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    column_sql = ",\n".join(_column_definition(column) for column in LEAD_COLUMNS)

    with connect(db_path) as connection:
        connection.execute(
            f"""
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                {column_sql},
                UNIQUE(domain)
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                status TEXT NOT NULL,
                source_type TEXT NOT NULL,
                query TEXT NOT NULL DEFAULT '',
                total INTEGER NOT NULL DEFAULT 0,
                completed INTEGER NOT NULL DEFAULT 0,
                lead_count INTEGER NOT NULL DEFAULT 0,
                current_domain TEXT NOT NULL DEFAULT '',
                current_step TEXT NOT NULL DEFAULT '',
                error TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT '',
                finished_at TEXT NOT NULL DEFAULT ''
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS run_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id INTEGER NOT NULL,
                position INTEGER NOT NULL DEFAULT 0,
                domain TEXT NOT NULL,
                company TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending',
                step TEXT NOT NULL DEFAULT '',
                total_score INTEGER NOT NULL DEFAULT 0,
                category TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT '',
                lead_id INTEGER,
                error TEXT NOT NULL DEFAULT ''
            )
            """
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_run_items_run ON run_items(run_id, position)"
        )
        _migrate_lead_columns(connection)


def _migrate_lead_columns(connection: sqlite3.Connection) -> None:
    """Anade columnas nuevas a una tabla `leads` existente sin perder datos."""
    existing = {row["name"] for row in connection.execute("PRAGMA table_info(leads)")}
    for column in LEAD_COLUMNS:
        if column in existing:
            continue
        column_type = "INTEGER" if column in INTEGER_COLUMNS else "TEXT"
        default = "0" if column in INTEGER_COLUMNS else "''"
        connection.execute(
            f"ALTER TABLE leads ADD COLUMN {column} {column_type} NOT NULL DEFAULT {default}"
        )


def connect(db_path: Path = DB_PATH) -> sqlite3.Connection:
    # timeout deja que el hilo en background y el hilo web esperen el lock
    # en vez de fallar con "database is locked".
    connection = sqlite3.connect(db_path, timeout=30)
    connection.row_factory = sqlite3.Row
    return connection


def save_leads(leads: list[dict[str, Any]]) -> None:
    init_db()
    with connect() as connection:
        for lead in leads:
            connection.execute("DELETE FROM leads WHERE domain = ?", (lead["domain"],))
            columns = [column for column in LEAD_COLUMNS if column in lead]
            placeholders = ", ".join("?" for _ in columns)
            column_names = ", ".join(columns)
            values = [lead.get(column, "") for column in columns]
            connection.execute(
                f"INSERT INTO leads ({column_names}) VALUES ({placeholders})",
                values,
            )


def save_lead(lead: dict[str, Any]) -> int:
    """Guarda un unico lead (upsert por dominio) y devuelve su id."""
    init_db()
    with connect() as connection:
        connection.execute("DELETE FROM leads WHERE domain = ?", (lead["domain"],))
        columns = [column for column in LEAD_COLUMNS if column in lead]
        placeholders = ", ".join("?" for _ in columns)
        column_names = ", ".join(columns)
        values = [lead.get(column, "") for column in columns]
        cursor = connection.execute(
            f"INSERT INTO leads ({column_names}) VALUES ({placeholders})",
            values,
        )
        return int(cursor.lastrowid or 0)


def create_run(source_type: str, query: str, domains: list[str], created_at: str) -> int:
    """Crea un run y un run_item por dominio. Devuelve el id del run."""
    init_db()
    with connect() as connection:
        cursor = connection.execute(
            """
            INSERT INTO runs (status, source_type, query, total, created_at)
            VALUES ('pending', ?, ?, ?, ?)
            """,
            (source_type, query, len(domains), created_at),
        )
        run_id = int(cursor.lastrowid or 0)
        connection.executemany(
            "INSERT INTO run_items (run_id, position, domain) VALUES (?, ?, ?)",
            [(run_id, index, domain) for index, domain in enumerate(domains)],
        )
    return run_id


def set_run_status(run_id: int, status: str) -> None:
    with connect() as connection:
        connection.execute("UPDATE runs SET status = ? WHERE id = ?", (status, run_id))


def update_run_progress(run_id: int, current_domain: str, current_step: str) -> None:
    with connect() as connection:
        connection.execute(
            "UPDATE runs SET current_domain = ?, current_step = ? WHERE id = ?",
            (current_domain, current_step, run_id),
        )


def update_run_item(run_id: int, domain: str, status: str, step: str) -> None:
    with connect() as connection:
        connection.execute(
            "UPDATE run_items SET status = ?, step = ? WHERE run_id = ? AND domain = ?",
            (status, step, run_id, domain),
        )


def finish_run_item(run_id: int, domain: str, lead: dict[str, Any], lead_id: int) -> None:
    with connect() as connection:
        connection.execute(
            """
            UPDATE run_items
            SET status = ?, step = 'guardado', company = ?, total_score = ?,
                category = ?, source = ?, lead_id = ?, error = ?
            WHERE run_id = ? AND domain = ?
            """,
            (
                "error" if lead.get("status") == "error" else "done",
                str(lead.get("company", "")),
                int(lead.get("total_score", 0) or 0),
                str(lead.get("category", "")),
                str(lead.get("source", "")),
                lead_id,
                str(lead.get("risk_notes", "")) if lead.get("status") == "error" else "",
                run_id,
                domain,
            ),
        )
        connection.execute(
            "UPDATE runs SET completed = completed + 1 WHERE id = ?",
            (run_id,),
        )


def fail_run_item(run_id: int, domain: str, error: str) -> None:
    with connect() as connection:
        connection.execute(
            """
            UPDATE run_items
            SET status = 'error', step = 'error', error = ?
            WHERE run_id = ? AND domain = ?
            """,
            (error, run_id, domain),
        )
        connection.execute(
            "UPDATE runs SET completed = completed + 1 WHERE id = ?",
            (run_id,),
        )


def finish_run(run_id: int, status: str, lead_count: int, error: str, finished_at: str) -> None:
    with connect() as connection:
        connection.execute(
            """
            UPDATE runs
            SET status = ?, lead_count = ?, error = ?, finished_at = ?,
                current_domain = '', current_step = ''
            WHERE id = ?
            """,
            (status, lead_count, error, finished_at, run_id),
        )


def get_run(run_id: int) -> dict[str, Any] | None:
    init_db()
    with connect() as connection:
        row = connection.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
    return dict(row) if row else None


def get_run_items(run_id: int) -> list[dict[str, Any]]:
    init_db()
    with connect() as connection:
        rows = connection.execute(
            "SELECT * FROM run_items WHERE run_id = ? ORDER BY position ASC",
            (run_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def recent_searches(limit: int = 8) -> list[str]:
    """Criterios de búsqueda recientes (historial), más nuevos primero."""
    init_db()
    with connect() as connection:
        rows = connection.execute(
            """
            SELECT query, MAX(id) AS last_id
            FROM runs
            WHERE source_type = 'criteria' AND query != ''
            GROUP BY query
            ORDER BY last_id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [str(row["query"]) for row in rows]


def latest_run() -> dict[str, Any] | None:
    init_db()
    with connect() as connection:
        row = connection.execute(
            "SELECT * FROM runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
    return dict(row) if row else None


def list_leads(filters: dict[str, str] | None = None) -> list[dict[str, Any]]:
    init_db()
    where_sql, params = _build_filters(filters or {})

    with connect() as connection:
        rows = connection.execute(
            f"""
            SELECT id, {", ".join(LEAD_COLUMNS)}
            FROM leads
            {where_sql}
            ORDER BY total_score DESC, domain ASC
            """,
            params,
        ).fetchall()

    return [_row_to_dict(row) for row in rows]


def update_lead_copy(lead_id: int, fields: dict[str, Any], ai_status: str) -> None:
    """Actualiza los campos comerciales (generados por IA) y el estado de IA."""
    init_db()
    columns = [column for column in fields if column in LEAD_COLUMNS]
    assignments = ", ".join(f"{column} = ?" for column in columns) + ", ai_status = ?"
    values = [fields[column] for column in columns] + [ai_status, lead_id]
    with connect() as connection:
        connection.execute(f"UPDATE leads SET {assignments} WHERE id = ?", values)


def delete_lead(lead_id: int) -> None:
    init_db()
    with connect() as connection:
        connection.execute("DELETE FROM leads WHERE id = ?", (lead_id,))


def delete_leads(lead_ids: list[int]) -> int:
    clean_ids = [int(value) for value in lead_ids]
    if not clean_ids:
        return 0
    init_db()
    placeholders = ", ".join("?" for _ in clean_ids)
    with connect() as connection:
        cursor = connection.execute(
            f"DELETE FROM leads WHERE id IN ({placeholders})", clean_ids
        )
        return cursor.rowcount


def get_lead(lead_id: int) -> dict[str, Any] | None:
    init_db()
    with connect() as connection:
        row = connection.execute(
            f"SELECT id, {', '.join(LEAD_COLUMNS)} FROM leads WHERE id = ?",
            (lead_id,),
        ).fetchone()

    return _row_to_dict(row) if row else None


def get_distinct_values(column: str) -> list[str]:
    if column not in LEAD_COLUMNS:
        return []

    init_db()
    with connect() as connection:
        rows = connection.execute(
            f"""
            SELECT DISTINCT {column}
            FROM leads
            WHERE {column} IS NOT NULL AND {column} != ''
            ORDER BY {column}
            """
        ).fetchall()

    return [str(row[column]) for row in rows]


def dashboard_stats() -> dict[str, Any]:
    leads = list_leads()
    sniper = [lead for lead in leads if lead["category"] == "Sniper lead"]
    very_good = [lead for lead in leads if lead["category"] == "Muy buen lead"]
    no_tools = [lead for lead in leads if not lead["detected_support_tools"]]
    low_maturity = [lead for lead in leads if lead["support_maturity"] == "Baja"]
    segments: dict[str, int] = {}

    for lead in leads:
        segment = lead["segment"] or "Sin clasificar"
        segments[segment] = segments.get(segment, 0) + 1

    top_segments = sorted(segments.items(), key=lambda item: (-item[1], item[0]))[:6]

    return {
        "total": len(leads),
        "sniper": len(sniper),
        "very_good": len(very_good),
        "no_tools": len(no_tools),
        "low_maturity": len(low_maturity),
        "top_segments": top_segments,
        "top_leads": leads[:8],
    }


def _build_filters(filters: dict[str, str]) -> tuple[str, list[Any]]:
    clauses: list[str] = []
    params: list[Any] = []

    exact_filters = {
        "category": "category",
        "segment": "segment",
        "support_maturity": "support_maturity",
        "source": "source",
        "status": "status",
    }

    for key, column in exact_filters.items():
        value = filters.get(key, "").strip()
        if value:
            clauses.append(f"{column} = ?")
            params.append(value)

    min_score = filters.get("min_score", "").strip()
    if min_score.isdigit():
        clauses.append("total_score >= ?")
        params.append(int(min_score))

    has_tools = filters.get("has_tools", "").strip()
    if has_tools == "yes":
        clauses.append("detected_support_tools != ''")
    elif has_tools == "no":
        clauses.append("detected_support_tools = ''")

    if not clauses:
        return "", []

    return "WHERE " + " AND ".join(clauses), params


def _column_definition(column: str) -> str:
    column_type = "INTEGER" if column in INTEGER_COLUMNS else "TEXT"
    not_null = " NOT NULL" if column == "domain" else ""
    return f"{column} {column_type}{not_null}"


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    result = dict(row)
    for column in INTEGER_COLUMNS:
        result[column] = int(result.get(column) or 0)
    return result
