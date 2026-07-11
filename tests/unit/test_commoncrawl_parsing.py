from prospectsift.providers.extraction.commoncrawl import is_homepage, parse_json_lines


def test_parse_json_lines_skips_invalid_lines():
    rows = parse_json_lines('{"url":"https://example.com","status":"200"}\ninvalid\n')
    assert rows == [{"url": "https://example.com", "status": "200"}]


def test_is_homepage_accepts_www_root():
    assert is_homepage("https://www.example.com/", "example.com")
