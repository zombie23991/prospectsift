import csv
from pathlib import Path
from typing import Any

from app.config import EXPORT_FILE
from app.database import LEAD_COLUMNS, list_leads


EXPORT_COLUMNS = ["id", *LEAD_COLUMNS]


def export_leads(path: Path = EXPORT_FILE) -> Path:
    rows = list_leads()
    write_leads_csv(rows, path)
    return path


def write_leads_csv(rows: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=EXPORT_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in EXPORT_COLUMNS})
