from urllib.parse import urlparse


def normalize_domain(value: str) -> str:
    cleaned = value.split("#", 1)[0].strip().lower()
    if not cleaned:
        return ""
    candidate = cleaned if "://" in cleaned else f"https://{cleaned}"
    parsed = urlparse(candidate)
    return (parsed.hostname or "").rstrip(".")


def normalize_domains(values: list[str] | tuple[str, ...]) -> list[str]:
    domains: list[str] = []
    seen: set[str] = set()
    for value in values:
        domain = normalize_domain(value)
        if not domain or domain in seen:
            continue
        seen.add(domain)
        domains.append(domain)
    return domains
