from __future__ import annotations

import argparse
import fnmatch
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "public-export.yml"

INTERNAL_TERMS = [
    "Moo" + "dest",
    "Lead " + "Sniper",
    "in" + "take-" + "common-crawl",
    "commoncrawl-" + "lead-research",
]
PERSONAL_USER = "adria" + "castany"

SENSITIVE_PATTERNS = [
    ("internal reference", re.compile("(?i)(" + "|".join(re.escape(term) for term in INTERNAL_TERMS) + ")")),
    ("personal path", re.compile(r"C:\\Users\\[^\\\s]+", re.I)),
    ("personal username", re.compile("(?i)" + re.escape(PERSONAL_USER))),
    ("possible secret", re.compile(r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*['\"]([A-Za-z0-9_\-]{12,})['\"]")),
    ("email address", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("private ip", re.compile(r"\b(?:10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[0-1])|192\.168)\.\d{1,3}\.\d{1,3}\b")),
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT.parent / "prospectsift-public")
    parser.add_argument("--commit", action="store_true", help="Create an initial commit in the exported repo")
    parser.add_argument("--force", action="store_true", help="Replace an existing output directory")
    args = parser.parse_args()

    include, exclude = read_export_config(CONFIG)
    files = collect_allowed_files(include, exclude)
    findings = scan_files(files)

    print(f"Included files: {len(files)}")
    for path in files:
        print(f"  include {path.as_posix()}")

    if findings:
        print("Sensitive findings:")
        for kind, path, line, value in findings:
            print(f"  {kind}: {path}:{line} value={mask(value)}")
        raise SystemExit("Export blocked by sensitive findings")

    if args.dry_run:
        print("Dry run complete. No files copied.")
        return 0

    output = args.output.resolve()
    if output == ROOT.resolve() or ROOT.resolve() in output.parents:
        raise SystemExit("Output must be outside the private repository")
    if output.exists():
        if not args.force:
            raise SystemExit("Output already exists. Pass --force to replace it")
        shutil.rmtree(output)
    output.mkdir(parents=True)

    for relative in files:
        source = ROOT / relative
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)

    subprocess.run(["git", "init", "-b", "main"], cwd=output, check=True)
    if args.commit:
        subprocess.run(["git", "add", "-A"], cwd=output, check=True)
        subprocess.run(["git", "commit", "-m", "Initial public release"], cwd=output, check=True)
    print(f"Exported public copy to {output}")
    print("No remote configured. No push performed.")
    return 0


def read_export_config(path: Path) -> tuple[list[str], list[str]]:
    include: list[str] = []
    exclude: list[str] = []
    current: list[str] | None = None
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line == "include:":
            current = include
            continue
        if line == "exclude:":
            current = exclude
            continue
        if line.endswith(":"):
            current = None
            continue
        if current is not None and line.startswith("- "):
            current.append(line[2:].strip().strip('"').strip("'"))
    return include, exclude


def collect_allowed_files(include: list[str], exclude: list[str]) -> list[Path]:
    files: set[Path] = set()
    for item in include:
        path = ROOT / item
        if path.is_dir():
            for child in path.rglob("*"):
                if child.is_file():
                    relative = child.relative_to(ROOT)
                    if not is_excluded(relative, exclude):
                        files.add(relative)
        elif path.is_file():
            relative = path.relative_to(ROOT)
            if not is_excluded(relative, exclude):
                files.add(relative)
    return sorted(files)


def is_excluded(relative: Path, exclude: list[str]) -> bool:
    value = relative.as_posix()
    for pattern in exclude:
        normalized = pattern.rstrip("/")
        if pattern.endswith("/"):
            if value == normalized or value.startswith(normalized + "/"):
                return True
            if normalized in relative.parts:
                return True
            if any(fnmatch.fnmatch(part, normalized) for part in relative.parts):
                return True
        if fnmatch.fnmatch(value, pattern):
            return True
        if fnmatch.fnmatch(relative.name, pattern):
            return True
    return False


def scan_files(files: list[Path]) -> list[tuple[str, str, int, str]]:
    findings: list[tuple[str, str, int, str]] = []
    for relative in files:
        path = ROOT / relative
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for line_number, line in enumerate(text.splitlines(), 1):
            for kind, pattern in SENSITIVE_PATTERNS:
                for match in pattern.finditer(line):
                    value = match.group(2) if match.lastindex and match.lastindex >= 2 else match.group(0)
                    if is_allowed_match(relative, value):
                        continue
                    findings.append((kind, relative.as_posix(), line_number, value))
    return findings


def is_allowed_match(relative: Path, value: str) -> bool:
    value_lower = value.lower()
    if relative.as_posix() == ".env.example":
        return True
    if "@" in value_lower:
        return value_lower.endswith(
            ("@example.com", "@example.org", "@example.net", "@example.invalid")
        )
    if value_lower.startswith(("synthetic-", "example-", "test-")):
        return True
    return value_lower in {"password", "token", "secret"}


def mask(value: str) -> str:
    if len(value) <= 4:
        return "*" * len(value)
    if "@" in value:
        name, _, domain = value.partition("@")
        return f"{name[:2]}***@{domain[:2]}***"
    return f"{value[:3]}****{value[-2:]}"


if __name__ == "__main__":
    raise SystemExit(main())
