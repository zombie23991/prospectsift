"""Extraccion fina de inteligencia de lead + ICP fit score.

Se centra en los tres bloques que mas ayudan al copy comercial:
- Producto y modelo (que hace el SaaS, pricing, integraciones, a quien va).
- Estado del soporte (canales, idiomas).
- Persona y contacto (personas detectadas, emails, LinkedIn).

Ademas calcula un ICP fit score (0-100) para priorizar SaaS en traccion y
escalando, penalizando gigantes y proyectos sin senales de traccion.
"""

import re
from typing import Any
from urllib.parse import urlparse

from app.html_tools import clean_space, contains_term, normalize_text, unique

# ---------------------------------------------------------------------------
# Producto y modelo
# ---------------------------------------------------------------------------

PRICING_TERMS = {
    "pricing": ["pricing", "precios", "planes", "plans", "tarifas"],
    "free_trial": ["free trial", "prueba gratis", "prueba gratuita", "start free", "empieza gratis"],
    "freemium": ["free plan", "plan gratis", "gratis para siempre", "free forever", "free tier"],
    "demo": ["book a demo", "request a demo", "solicita una demo", "agenda una demo", "get a demo"],
    "per_seat": ["per user", "por usuario", "per seat", "per month", "/mo", "al mes", "/month"],
}

INTEGRATION_TOOLS = [
    "Slack", "Zapier", "Salesforce", "HubSpot", "Shopify", "Stripe", "WooCommerce",
    "Zendesk", "Notion", "Google Workspace", "Microsoft Teams", "Make", "Webhooks",
    "API", "Zoom", "Mailchimp", "Segment", "Intercom", "WhatsApp Business", "QuickBooks",
]

B2B_TERMS = ["for teams", "for business", "para empresas", "para equipos", "b2b", "saas", "workspace", "for companies", "platform for"]
B2C_TERMS = ["for everyone", "para ti", "personal", "consumers", "usuarios", "particulares"]
SMB_TERMS = ["small business", "pyme", "pymes", "startups", "smb", "small teams", "freelancers"]
ENTERPRISE_TERMS = ["enterprise", "fortune 500", "large organizations", "grandes empresas", "corporations"]


def extract_intel(
    domain: str,
    parsed_pages: list[dict[str, str]],
    combined_text: str,
    combined_html: str,
    support_tools: list[str],
) -> dict[str, Any]:
    norm_text = normalize_text(combined_text)
    norm_html = normalize_text(combined_html)

    languages = _detect_languages(combined_html, parsed_pages)
    return {
        "product_summary": _product_summary(parsed_pages),
        "pricing_signals": _detect_pricing(norm_text),
        "integrations": _detect_integrations(combined_text),
        "target_audience": _infer_audience(norm_text),
        "support_channels": _support_channels(norm_text, norm_html, support_tools),
        "languages": languages,
        "people": _extract_people(combined_text),
        "emails": _extract_emails(combined_html),
        "company_linkedin": _extract_company_linkedin(combined_html),
        "traction_signals": _traction_signals(norm_text),
        "size_hints": _size_hints(combined_text),
        "region": detect_region(domain, norm_text, languages),
    }


def _product_summary(parsed_pages: list[dict[str, str]]) -> str:
    if not parsed_pages:
        return ""
    first = parsed_pages[0]
    parts = [first.get("title", ""), first.get("description", "")]
    summary = clean_space(" — ".join(p for p in parts if p))
    return summary[:280]


def _detect_pricing(norm_text: str) -> list[str]:
    found: list[str] = []
    labels = {
        "pricing": "pagina de pricing",
        "free_trial": "free trial",
        "freemium": "plan gratis / freemium",
        "demo": "demo agendable",
        "per_seat": "precio por usuario/mes",
    }
    for key, terms in PRICING_TERMS.items():
        if any(term in norm_text for term in terms):
            found.append(labels[key])
    return found


def _detect_integrations(text: str) -> list[str]:
    norm = normalize_text(text)
    found = [tool for tool in INTEGRATION_TOOLS if normalize_text(tool) in norm]
    return unique(found)[:10]


def _infer_audience(norm_text: str) -> str:
    is_b2b = any(t in norm_text for t in B2B_TERMS)
    is_b2c = any(t in norm_text for t in B2C_TERMS)
    tags: list[str] = []
    if is_b2b and not is_b2c:
        tags.append("B2B")
    elif is_b2c and not is_b2b:
        tags.append("B2C")
    else:
        tags.append("B2B/B2C")
    if any(t in norm_text for t in SMB_TERMS):
        tags.append("SMB/startups")
    if any(t in norm_text for t in ENTERPRISE_TERMS):
        tags.append("enterprise")
    return " · ".join(tags)


# ---------------------------------------------------------------------------
# Soporte
# ---------------------------------------------------------------------------

def _support_channels(norm_text: str, norm_html: str, support_tools: list[str]) -> list[str]:
    channels: list[str] = []
    if support_tools:
        channels.append("chat/soporte: " + ", ".join(support_tools))
    if "mailto:" in norm_html or re.search(r"[\w.+-]+@[\w.-]+\.[a-z]{2,}", norm_html):
        channels.append("email")
    if "<form" in norm_html or "formulario" in norm_text or "contact form" in norm_text:
        channels.append("formulario")
    if "whatsapp" in norm_html or "wa.me/" in norm_html:
        channels.append("whatsapp")
    if "tel:" in norm_html or re.search(r"\+\d{2,3}[\s\d]{6,}", norm_text):
        channels.append("telefono")
    if "help center" in norm_text or "centro de ayuda" in norm_text or "knowledge base" in norm_text:
        channels.append("help center")
    if "community" in norm_text or "comunidad" in norm_text or "foro" in norm_text:
        channels.append("comunidad")
    if "docs" in norm_text or "documentation" in norm_text or "developers" in norm_text:
        channels.append("docs")
    return unique(channels)


def _detect_languages(html: str, parsed_pages: list[dict[str, str]]) -> list[str]:
    langs: set[str] = set()
    for match in re.findall(r'<html[^>]*\blang=["\']([a-zA-Z-]{2,5})["\']', html, re.I):
        langs.add(match.split("-")[0].lower())
    for match in re.findall(r'hreflang=["\']([a-zA-Z-]{2,5})["\']', html, re.I):
        code = match.split("-")[0].lower()
        if code != "x":
            langs.add(code)
    return sorted(langs)


# ---------------------------------------------------------------------------
# Persona y contacto
# ---------------------------------------------------------------------------

ROLE_PATTERN = re.compile(
    r"\b(CEO|CTO|COO|CFO|CMO|Co[- ]?Founder|Cofounder|Founder|Chief\s+\w+\s+Officer|"
    r"VP\s+of\s+\w+(?:\s+\w+){0,2}|Head\s+of\s+[A-Z]\w+(?:\s+[A-Z]\w+){0,2}|"
    r"Director\s+of\s+\w+(?:\s+\w+){0,2}|Customer\s+Success|Customer\s+Support|Support\s+Lead)\b",
    re.I,
)
NAME_PATTERN = r"[A-Z][a-zà-ÿ]+(?:\s+[A-Z][a-zà-ÿ]+){1,2}"


def _extract_people(text: str) -> list[dict[str, str]]:
    people: list[dict[str, str]] = []
    seen: set[str] = set()

    # Patron "Nombre Apellido, Rol" o "Nombre Apellido - Rol"
    pattern = re.compile(rf"({NAME_PATTERN})\s*[,\-–—]\s*({ROLE_PATTERN.pattern})", re.I)
    for match in pattern.finditer(text):
        name = clean_space(match.group(1))
        role = clean_space(match.group(2))
        key = name.lower()
        if key in seen or len(name) > 40:
            continue
        seen.add(key)
        people.append({"name": name, "role": role})
        if len(people) >= 6:
            break

    return people


def _extract_emails(html: str) -> list[str]:
    raw = re.findall(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}", html)
    emails: list[str] = []
    seen: set[str] = set()
    junk = ("example.com", "sentry.io", "wixpress", "@2x", ".png", ".jpg", ".webp")
    for email in raw:
        low = email.lower()
        if low in seen or any(bad in low for bad in junk):
            continue
        seen.add(low)
        emails.append(low)
        if len(emails) >= 5:
            break
    return emails


def _extract_company_linkedin(html: str) -> str:
    match = re.search(r"https?://[a-z.]*linkedin\.com/company/[\w\-./%]+", html, re.I)
    return match.group(0).rstrip("/") if match else ""


# ---------------------------------------------------------------------------
# Traccion y tamano (para ICP fit)
# ---------------------------------------------------------------------------

TRACTION_RULES = {
    "funding": ["raised", "series a", "series b", "series c", "seed round", "backed by",
                "investors", "funding", "ronda de financiacion", "levantamos", "inversores"],
    "customers": ["trusted by", "join thousands", "customers worldwide", "clientes confian",
                  "used by", "loved by", "empresas confian", "our customers"],
    "hiring": ["we're hiring", "we are hiring", "open positions", "join our team",
               "trabaja con nosotros", "estamos contratando", "careers", "vacantes"],
    "growth": ["fastest growing", "growing fast", "scaling", "expanding to", "new markets",
               "crecimiento", "en expansion", "nuevos mercados"],
    "awards": ["award", "premio", "recognized by", "featured in", "as seen on", "top 10"],
}


def _traction_signals(norm_text: str) -> list[str]:
    found: list[str] = []
    labels = {
        "funding": "financiacion/inversores",
        "customers": "clientes/social proof",
        "hiring": "contratando",
        "growth": "crecimiento/expansion",
        "awards": "premios/prensa",
    }
    for key, terms in TRACTION_RULES.items():
        if any(term in norm_text for term in terms):
            found.append(labels[key])
    return found


def _size_hints(text: str) -> list[str]:
    hints: list[str] = []
    patterns = [
        (r"(\d[\d.,]*\s*(?:k|m|\+)?)\s+(?:customers|clientes|users|usuarios)", "{} usuarios/clientes"),
        (r"(\d[\d.,]*\s*\+?)\s+(?:employees|empleados|people|personas)", "{} empleados"),
        (r"(\d{1,3})\s+(?:countries|paises|markets|mercados)", "{} paises/mercados"),
    ]
    for pattern, template in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            hints.append(template.format(clean_space(match.group(1))))
    return hints[:4]


# ---------------------------------------------------------------------------
# Geografia (ICP: Espana + LATAM)
# ---------------------------------------------------------------------------

ES_LATAM_TLDS = (
    ".es", ".com.ar", ".com.mx", ".com.co", ".com.pe", ".com.uy", ".com.ec",
    ".cl", ".mx", ".ar", ".pe", ".uy", ".ec", ".gt", ".cr", ".do", ".ve", ".bo", ".py",
)
ES_LATAM_TERMS = [
    "espana", "madrid", "barcelona", "valencia", "sevilla", "bilbao", "malaga",
    "mexico", "cdmx", "guadalajara", "monterrey", "argentina", "buenos aires",
    "colombia", "bogota", "medellin", "chile", "santiago de chile", "peru", "lima",
    "uruguay", "montevideo", "ecuador", "quito", "latam", "latinoamerica",
    "america latina", "hispanoamerica",
]


def detect_region(domain: str, norm_text: str, languages: list[str]) -> str:
    host = domain.lower()
    if any(host.endswith(tld) for tld in ES_LATAM_TLDS):
        return "ES/LATAM"
    if any(term in norm_text for term in ES_LATAM_TERMS):
        return "ES/LATAM"
    if "es" in languages:
        return "ES/LATAM (idioma)"
    return ""


# ---------------------------------------------------------------------------
# ICP fit score
# ---------------------------------------------------------------------------

# Dominios demasiado grandes para el ICP (no exhaustivo, ampliable).
GIANT_DOMAINS = {
    "stripe.com", "hubspot.com", "salesforce.com", "google.com", "microsoft.com",
    "amazon.com", "meta.com", "apple.com", "adobe.com", "oracle.com", "sap.com",
    "shopify.com", "atlassian.com", "zoom.us", "slack.com", "notion.so", "zendesk.com",
    "intercom.com", "twilio.com", "workday.com", "servicenow.com", "datadog.com",
}
GIANT_TERMS = [
    "fortune 500", "nasdaq", "nyse", "publicly traded", "global leader",
    "trusted by millions", "billions of", "cotiza en bolsa", "ipo",
    "series d", "series e", "series f", "unicorn", "valued at $1 billion",
]


def is_probably_giant(domain: str, norm_text: str, size_hints: list[str]) -> tuple[bool, str]:
    root = domain.removeprefix("www.")
    if root in GIANT_DOMAINS:
        return True, "dominio en lista de gigantes"
    if any(term in norm_text for term in GIANT_TERMS):
        return True, "lenguaje de gran empresa cotizada"
    for hint in size_hints:
        match = re.search(r"([\d.,]+)\s*([km])?", hint.lower())
        if match and match.group(2) == "m":
            return True, f"escala muy grande ({hint})"
    return False, ""


def compute_icp_fit(
    domain: str,
    intel: dict[str, Any],
    volume_signals: list[str],
    complexity_signals: list[str],
    norm_text: str,
) -> tuple[int, str]:
    """ICP: SaaS B2B/B2C en tracción (seed–Series B) en España/LATAM, ni gigante.

    Perfilado con ejemplos del usuario (Ritmo, RYLTY): producto vertical/consumer
    con operativa compleja, venture-backed, en tracción, ES/LATAM.
    """
    traction = intel.get("traction_signals", [])
    audience = intel.get("target_audience", "")
    pricing = intel.get("pricing_signals", [])
    integrations = intel.get("integrations", [])
    size_hints = intel.get("size_hints", [])
    region = intel.get("region", "")

    giant, giant_reason = is_probably_giant(domain, norm_text, size_hints)
    if giant:
        return 5, f"Fuera de ICP: {giant_reason}."

    score = 0
    reasons: list[str] = []

    # 1) Es claramente un producto SaaS (pricing, B2B, integraciones o uso/volumen).
    is_saas = bool(pricing) or "B2B" in audience or bool(integrations) or len(volume_signals) >= 3
    if is_saas:
        score += 18
        reasons.append("perfil SaaS/producto")

    # 2) Tracción (seed–Series B): lo más importante para "en tracción y escalando".
    score += min(30, len(traction) * 12)
    if traction:
        reasons.append("tracción: " + ", ".join(traction))

    # 3) Volumen de usuarios (vale B2B y B2C).
    if len(volume_signals) >= 4:
        score += 14
        reasons.append("mucho volumen de usuarios")
    elif len(volume_signals) >= 2:
        score += 8

    # 4) Operativa compleja = más dolor de soporte = mejor lead para Intake.
    if len(complexity_signals) >= 3:
        score += 14
        reasons.append("operativa compleja")
    elif complexity_signals:
        score += 7

    # 5) Segmento: SMB/startups encaja; enterprise puro encaja menos.
    if "SMB/startups" in audience:
        score += 8
        reasons.append("segmento SMB/startups")
    elif "enterprise" in audience and "SMB/startups" not in audience:
        score -= 8
        reasons.append("perfil enterprise (menor encaje)")

    # 6) Geografía España/LATAM (prioridad del ICP).
    if region:
        score += 16
        reasons.append(f"geografía {region}")
    else:
        score -= 6
        reasons.append("fuera de España/LATAM")

    # 7) Sin ninguna señal de tracción ni tamaño = probablemente sin tracción.
    if not traction and not size_hints:
        score -= 12
        reasons.append("sin señales de tracción")

    score = max(0, min(100, score))
    reason_text = "; ".join(reasons) if reasons else "Señales insuficientes para confirmar encaje."
    return score, reason_text
