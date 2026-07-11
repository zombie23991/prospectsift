import argparse
import json
import sys
from pathlib import Path

from prospectsift import AnalysisConfig, analyze_domain, analyze_domains, export_csv


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="prospectsift")
    subparsers = parser.add_subparsers(dest="command")

    analyze_parser = subparsers.add_parser("analyze", help="Analyze one or more domains")
    analyze_parser.add_argument("domain", nargs="?", help="Domain to analyze")
    analyze_parser.add_argument("--file", type=Path, help="File with one domain per line")
    analyze_parser.add_argument("--max-pages", type=int, default=8)
    analyze_parser.add_argument("--provider", action="append", dest="providers")
    analyze_parser.add_argument("--csv", type=Path, help="Write CSV output explicitly")
    analyze_parser.add_argument("--json", action="store_true", help="Print JSON output")

    web_parser = subparsers.add_parser("web", help="Run the FastAPI demo app")
    web_parser.add_argument("--host", default="127.0.0.1")
    web_parser.add_argument("--port", type=int, default=8765)

    args = parser.parse_args(argv)
    if args.command == "analyze":
        return _run_analyze(args)
    if args.command == "web":
        return _run_web(args)
    parser.print_help()
    return 0


def _run_analyze(args: argparse.Namespace) -> int:
    domains: list[str] = []
    if args.domain:
        domains.append(args.domain)
    if args.file:
        domains.extend(args.file.read_text(encoding="utf-8").splitlines())
    if not domains:
        raise SystemExit("Provide a domain or --file")
    config = AnalysisConfig(
        max_pages=args.max_pages,
        extraction_providers=tuple(args.providers or ("requests", "commoncrawl")),
    )
    results = analyze_domains(domains, config=config) if len(domains) > 1 else [analyze_domain(domains[0], config=config)]
    if args.csv:
        export_csv(results, args.csv)
    if args.json:
        print(json.dumps([result.to_dict() for result in results], ensure_ascii=False, indent=2))
    else:
        for result in results:
            print(f"{result.domain}\t{result.score.total}\t{result.category}\t{result.title}")
    return 0


def _run_web(args: argparse.Namespace) -> int:
    try:
        import uvicorn
    except ImportError as exc:
        raise SystemExit("Install the web extra: pip install 'prospectsift[web]'") from exc
    uvicorn.run("examples.web_app.main:app", host=args.host, port=args.port, reload=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
