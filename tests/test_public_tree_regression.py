from pathlib import Path


def test_public_tree_has_no_internal_references():
    root = Path(__file__).resolve().parents[1]
    forbidden = [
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


def test_public_tree_preserves_intake_attribution():
    root = Path(__file__).resolve().parents[1]
    notice = (root / "NOTICE").read_text(encoding="utf-8")
    metadata = (root / "pyproject.toml").read_text(encoding="utf-8")
    package = (root / "src" / "prospectsift" / "__init__.py").read_text(encoding="utf-8")

    assert "Intake" in notice
    assert "https://www.intake.es" in notice
    assert 'authors = [{ name = "Intake" }]' in metadata
    assert '__copyright__ = "Copyright 2026 Intake"' in package


def test_release_legal_and_agent_files_are_complete():
    root = Path(__file__).resolve().parents[1]
    license_text = (root / "LICENSE").read_text(encoding="utf-8")
    export_config = (root / "public-export.yml").read_text(encoding="utf-8")
    metadata = (root / "pyproject.toml").read_text(encoding="utf-8")

    assert "END OF TERMS AND CONDITIONS" in license_text
    assert "APPENDIX: How to apply the Apache License to your work" in license_text
    assert "  - NOTICE" in export_config
    for file_name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md", "SUPPORT.md"):
        assert (root / file_name).is_file()
        assert f"  - {file_name}" in export_config
    assert "httpx2" not in metadata
    assert '"py.typed"' in metadata
