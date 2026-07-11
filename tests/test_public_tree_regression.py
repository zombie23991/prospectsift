from pathlib import Path


def test_public_tree_has_no_internal_references():
    root = Path(__file__).resolve().parents[1]
    forbidden = [
        "In" + "take",
        "Moo" + "dest",
        "Lead " + "Sniper",
        "commoncrawl-" + "lead-research",
        "in" + "take-" + "common-crawl",
        "C:" + "\\Users\\",
        "adria" + "castany",
    ]
    excluded = {
        ".git",
        "data",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
        "__pycache__",
        ".codex",
        ".cursor",
        ".impeccable",
            ".claude",
            ".venv",
    }
    for path in root.rglob("*"):
        if not path.is_file() or any(part in excluded for part in path.parts):
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for value in forbidden:
            assert value.lower() not in text.lower(), f"{value} found in {path}"
