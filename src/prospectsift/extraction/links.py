import re
import unicodedata
from urllib.parse import urljoin, urlparse

INTERESTING_PATH_PARTS = [
    "about",
    "company",
    "products",
    "services",
    "solutions",
    "industries",
    "customers",
    "case-studies",
    "locations",
    "team",
    "pricing",
    "precios",
    "plans",
    "help",
    "ayuda",
    "faq",
    "support",
    "soporte",
    "contact",
    "contacto",
    "docs",
    "developers",
    "api",
    "login",
    "signup",
    "register",
    "app",
    "careers",
    "jobs",
    "partners",
    "integrations",
    "security",
    "news",
    "press",
]


def find_relevant_links(base_url: str, html: str, domain: str, max_links: int) -> list[str]:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    seen: set[str] = set()
    scored_links: list[tuple[int, str]] = []
    for link in soup.find_all("a", href=True):
        href = str(link["href"]).strip()
        absolute_url = urljoin(base_url, href)
        parsed = urlparse(absolute_url)
        if parsed.scheme not in {"http", "https"}:
            continue
        if not is_internal_host(parsed.hostname or "", domain):
            continue
        normalized_url = parsed._replace(fragment="", query="").geturl().rstrip("/")
        if normalized_url in seen:
            continue
        seen.add(normalized_url)
        score = interesting_link_score(parsed.path)
        if score > 0:
            scored_links.append((score, normalized_url))
    scored_links.sort(key=lambda item: (-item[0], len(item[1]), item[1]))
    return [url for _, url in scored_links[:max_links]]


def is_internal_host(host: str, domain: str) -> bool:
    clean_host = host.lower().removeprefix("www.")
    clean_domain = domain.lower().removeprefix("www.")
    return clean_host == clean_domain or clean_host.endswith(f".{clean_domain}")


def interesting_link_score(path: str) -> int:
    normalized_path = normalize_text(path)
    score = 0
    for index, part in enumerate(INTERESTING_PATH_PARTS):
        if part in normalized_path:
            score += max(1, len(INTERESTING_PATH_PARTS) - index)
    return score


def normalize_text(value: str) -> str:
    without_accents = unicodedata.normalize("NFKD", value)
    ascii_text = without_accents.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", ascii_text.lower())
