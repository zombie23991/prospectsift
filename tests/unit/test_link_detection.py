from tests.fixtures import SYNTHETIC_HTML

from prospectsift.extraction.links import find_relevant_links


def test_find_relevant_links_returns_internal_scored_links():
    links = find_relevant_links("https://example.com", SYNTHETIC_HTML, "example.com", 5)
    assert "https://example.com/pricing" in links
    assert "https://example.com/support" in links
    assert all("external" not in link for link in links)
