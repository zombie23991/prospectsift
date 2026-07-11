from prospectsift.domains.normalize import normalize_domain, normalize_domains


def test_normalize_domain_strips_scheme_path_and_comments():
    assert normalize_domain(" HTTPS://Example.COM/pricing # note ") == "example.com"


def test_normalize_domains_deduplicates():
    assert normalize_domains(["example.com", "https://example.com/a", "example.org"]) == [
        "example.com",
        "example.org",
    ]
