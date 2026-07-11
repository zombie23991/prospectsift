import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import DEFAULT_LIMIT, DOMAINS_FILE, EXPORT_FILE
from app.csv_export import export_leads
from app.database import dashboard_stats, init_db
from app.lead_service import read_domains_file, run_analysis


def main() -> None:
    args = parse_args()
    init_db()
    domains = read_domains_file(args.domains)

    print(f"Dominios cargados: {len(domains)}")
    leads = run_analysis(domains, limit=args.limit)
    export_path = export_leads(args.output)
    stats = dashboard_stats()

    print("")
    print(f"Leads analizados en esta ejecucion: {len(leads)}")
    print(f"Total leads en SQLite: {stats['total']}")
    print(f"Sniper leads: {stats['sniper']}")
    print(f"Muy buenos leads: {stats['very_good']}")
    print(f"CSV generado: {export_path}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Intake Lead Sniper CLI")
    parser.add_argument(
        "--domains",
        type=Path,
        default=DOMAINS_FILE,
        help="Archivo con un dominio por linea.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=EXPORT_FILE,
        help="Ruta del CSV de salida.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=DEFAULT_LIMIT,
        help="Resultados maximos de Common Crawl cuando se usa fallback.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    main()
