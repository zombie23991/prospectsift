from pathlib import Path

from scripts.export_public_repo import is_allowed_match, is_excluded, mask


def test_public_export_allows_reserved_fixture_emails_only():
    path = Path("tests/fixtures.py")

    assert is_allowed_match(path, "ada@example.com")
    assert is_allowed_match(path, "test-user" + "@sample.invalid") is False
    assert is_allowed_match(path, "person" + "@company.test") is False


def test_public_export_exclusions_and_masking_are_conservative():
    exclusions = ["data/", "*.db", ".claude/"]

    assert is_excluded(Path("data/results.json"), exclusions)
    assert is_excluded(Path("workspace/auth.db"), exclusions)
    assert is_excluded(Path(".claude/settings.local.json"), exclusions)
    assert not is_excluded(Path("docs/architecture.md"), exclusions)
    assert mask("secret-value") == "sec****ue"
