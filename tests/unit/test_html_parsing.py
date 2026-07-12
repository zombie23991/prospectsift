from tests.fixtures import SYNTHETIC_HTML

from prospectsift.extraction.html import parse_page


def test_parse_page_extracts_metadata_and_visible_text():
    page = parse_page("https://example.com", SYNTHETIC_HTML)
    assert page.title == "Example SaaS"
    assert page.description == "Booking software for teams"
    assert "Booking platform" in page.text


def test_parse_page_extracts_structured_company_name():
    page = parse_page(
        "https://acme.example",
        '<meta property="og:site_name" content="Acme Corporation"><title>Automate everything</title>',
    )

    assert page.site_name == "Acme Corporation"
