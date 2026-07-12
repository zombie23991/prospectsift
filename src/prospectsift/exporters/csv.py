import csv
import io
from pathlib import Path
from typing import TextIO

from prospectsift.models import ResearchResult

CSV_COLUMNS = [
    "domain",
    "company",
    "final_url",
    "title",
    "description",
    "source",
    "status",
    "category",
    "score",
    "volume_score",
    "complexity_score",
    "low_maturity_score",
    "contactability_score",
    "timing_score",
    "signals",
]


def export_results_csv(results: list[ResearchResult], destination: str | Path) -> Path:
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as csv_file:
        _write_results(results, csv_file)
    return path


def serialize_results_csv(results: list[ResearchResult]) -> str:
    output = io.StringIO(newline="")
    _write_results(results, output)
    return output.getvalue()


def _write_results(results: list[ResearchResult], csv_file: TextIO) -> None:
    research_columns = sorted({key for result in results for key in result.research_fields})
    writer = csv.DictWriter(csv_file, fieldnames=[*CSV_COLUMNS, *research_columns])
    writer.writeheader()
    for result in results:
        writer.writerow(_row(result))


def _row(result: ResearchResult) -> dict[str, object]:
    breakdown = result.score.breakdown
    row: dict[str, object] = {
        "domain": result.domain,
        "company": result.company,
        "final_url": result.final_url,
        "title": result.title,
        "description": result.description,
        "source": result.source,
        "status": result.status,
        "category": result.category,
        "score": result.score.total,
        "volume_score": breakdown.volume,
        "complexity_score": breakdown.complexity,
        "low_maturity_score": breakdown.low_maturity,
        "contactability_score": breakdown.contactability,
        "timing_score": breakdown.timing,
        "signals": "; ".join(f"{signal.group}:{signal.name}" for signal in result.signals),
    }
    row.update(result.research_fields)
    return row
