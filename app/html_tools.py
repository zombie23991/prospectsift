import re
import unicodedata
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from app.config import INTERESTING_PATH_PARTS


SUPPORT_TOOL_PATTERNS: dict[str, list[str]] = {
    "Intercom": [
        "intercom.io",
        "intercomcdn.com",
        "widget.intercom.io",
        "window.intercomsettings",
    ],
    "Crisp": ["client.crisp.chat", "$crisp", "crisp_website_id"],
    "Zendesk": ["static.zdassets.com", "zendesk", "ze-snippet", "zendeskmessaging"],
    "Help Scout": ["helpscout", "beacon-v2.helpscout.net"],
    "HubSpot": ["js.hs-scripts.com", "js.usemessages.com", "hubspot"],
    "Tidio": ["code.tidio.co", "tidiochat"],
    "Chatwoot": ["chatwoot"],
    "Freshdesk": ["freshdesk", "freshworks"],
    "Drift": ["js.driftt.com", "drift.com"],
    "Gorgias": ["gorgias"],
}

VOLUME_PATTERNS = [
    "app",
    "mobile app",
    "download app",
    "app store",
    "google play",
    "miles de usuarios",
    "thousands of users",
    "comunidad",
    "marketplace",
    "reservas",
    "booking",
    "usuarios",
    "clientes",
    "reviews",
    "opiniones",
    "valoracion",
    "rating",
    "pricing",
    "plans",
    "login",
    "signup",
    "register",
    "onboarding",
    "cities",
    "locations",
    "paises",
    "countries",
]

SUPPORT_COMPLEXITY_PATTERNS = [
    "pagos",
    "payment",
    "billing",
    "facturacion",
    "invoices",
    "refunds",
    "reembolsos",
    "cancelacion",
    "cancellation",
    "documentos",
    "documents",
    "verificacion",
    "verification",
    "identidad",
    "identity",
    "reservas",
    "bookings",
    "cambios",
    "changes",
    "onboarding",
    "account",
    "password",
    "subscription",
    "plan",
    "matching",
    "tramites",
    "process",
    "integrations",
    "api",
    "webhooks",
]

SUPPORT_PATTERNS = [
    "help center",
    "centro de ayuda",
    "ayuda",
    "support",
    "soporte",
    "faq",
    "frequently asked questions",
    "preguntas frecuentes",
    "contact support",
    "customer support",
    "knowledge base",
    "base de conocimiento",
    "live chat",
    "chat support",
    "whatsapp",
]

CONTACT_PATTERNS = [
    "about",
    "contact",
    "contacto",
    "equipo",
    "team",
    "founder",
    "ceo",
    "coo",
    "head of",
    "careers",
    "jobs",
]

TIMING_PATTERNS = [
    "careers",
    "jobs",
    "hiring",
    "we are hiring",
    "growth",
    "expansion",
    "expansion",
    "new city",
    "new cities",
    "nuevas ciudades",
    "nuevos paises",
    "locations",
]

BLOCK_TAGS = ["script", "style", "noscript", "svg", "template"]


def parse_page(url: str, html: str) -> dict[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    return {
        "url": url,
        "html": html,
        "title": extract_title(soup),
        "description": extract_description(soup),
        "text": extract_visible_text_from_soup(soup),
    }


def extract_title(soup: BeautifulSoup) -> str:
    if soup.title and soup.title.string:
        return clean_space(soup.title.string)
    return ""


def extract_description(soup: BeautifulSoup) -> str:
    tag = soup.find("meta", attrs={"name": re.compile("^description$", re.I)})
    if not tag:
        tag = soup.find("meta", attrs={"property": re.compile("^og:description$", re.I)})
    return clean_space(str(tag.get("content", ""))) if tag else ""


def extract_visible_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    return extract_visible_text_from_soup(soup)


def extract_visible_text_from_soup(soup: BeautifulSoup) -> str:
    for tag in soup(BLOCK_TAGS):
        tag.decompose()
    return clean_space(soup.get_text(" ", strip=True))


def find_relevant_links(base_url: str, html: str, domain: str, max_links: int) -> list[str]:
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


def detect_support_tools(html: str) -> list[str]:
    normalized_html = normalize_text(html)
    tools: list[str] = []

    for tool, patterns in SUPPORT_TOOL_PATTERNS.items():
        if any(normalize_text(pattern) in normalized_html for pattern in patterns):
            tools.append(tool)

    return tools


def detect_patterns(text: str, patterns: list[str]) -> list[str]:
    normalized_text = normalize_text(text)
    matches: list[str] = []

    for pattern in patterns:
        normalized_pattern = normalize_text(pattern)
        if contains_term(normalized_text, normalized_pattern):
            matches.append(pattern)

    return unique(matches)


def support_maturity_signals(html: str, visible_text: str, tools: list[str]) -> list[str]:
    normalized_html = normalize_text(html)
    normalized_text = normalize_text(visible_text)
    signals: list[str] = []

    if not tools:
        signals.append("no_support_tool_detected")
    if re.search(r"[\w.+-]+@[\w.-]+\.[a-z]{2,}", html, re.I) or "mailto:" in normalized_html:
        signals.append("email_contact")
    if "<form" in normalized_html or "formulario" in normalized_text or "contact form" in normalized_text:
        signals.append("contact_form")
    if "whatsapp" in normalized_html or "wa.me/" in normalized_html:
        signals.append("whatsapp")
    if contains_term(normalized_text, "faq") or "preguntas frecuentes" in normalized_text:
        signals.append("basic_faq")
    if not has_deep_help_center(normalized_text):
        signals.append("no_clear_help_center")
    if "status page" not in normalized_text and "statuspage" not in normalized_html:
        signals.append("no_status_page")
    if "live chat" not in normalized_text and "chat support" not in normalized_text:
        signals.append("no_visible_chat")

    return unique(signals)


def has_deep_help_center(normalized_text: str) -> bool:
    help_terms = [
        "help center",
        "centro de ayuda",
        "knowledge base",
        "base de conocimiento",
        "documentation",
        "developer docs",
    ]
    return any(term in normalized_text for term in help_terms)


def normalize_text(value: str) -> str:
    without_accents = unicodedata.normalize("NFKD", value)
    ascii_text = without_accents.encode("ascii", "ignore").decode("ascii")
    lowercase_text = ascii_text.lower()
    return re.sub(r"\s+", " ", lowercase_text)


def clean_space(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def contains_term(text: str, term: str) -> bool:
    if re.fullmatch(r"[a-z0-9_]+", term):
        return re.search(rf"\b{re.escape(term)}\b", text) is not None
    return term in text


def interesting_link_score(path: str) -> int:
    normalized_path = normalize_text(path)
    score = 0

    for index, part in enumerate(INTERESTING_PATH_PARTS):
        if part in normalized_path:
            score += max(1, len(INTERESTING_PATH_PARTS) - index)

    return score


def is_internal_host(host: str, domain: str) -> bool:
    clean_host = host.lower().removeprefix("www.")
    clean_domain = domain.lower().removeprefix("www.")
    return clean_host == clean_domain or clean_host.endswith(f".{clean_domain}")


def unique(values: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        key = normalize_text(value)
        if key in seen:
            continue
        seen.add(key)
        result.append(value)
    return result
