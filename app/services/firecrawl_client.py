"""Cliente de Firecrawl para extraer el HTML de una web de forma fiable.

Firecrawl renderiza JS y devuelve HTML limpio, lo que mejora la extraccion
frente al scraper basico. Esta capa esta "gated": si no hay `FIRECRAWL_KEY`,
`scrape_site` devuelve `([], motivo)` y el pipeline cae al scraper local. Con
`ENRICHMENT_MOCK=1` se simula la respuesta sin gastar creditos.

Se pide el formato `rawHtml` a proposito: el resto del pipeline detecta widgets
de chat/soporte (Intercom, Crisp, etc.) sobre el HTML crudo, no sobre markdown.
"""

from typing import Any

import requests

from app.config import (
    ENRICHMENT_MOCK,
    FIRECRAWL_BASE_URL,
    FIRECRAWL_KEY,
    MAX_PAGES_PER_DOMAIN,
    REQUEST_TIMEOUT_SECONDS,
)
from app.html_tools import find_relevant_links

# Firecrawl puede tardar mas que una peticion HTTP normal (renderiza JS).
SCRAPE_TIMEOUT_SECONDS = max(REQUEST_TIMEOUT_SECONDS, 45)


def is_enabled() -> bool:
    """True si hay key o si estamos en modo mock."""
    return ENRICHMENT_MOCK or bool(FIRECRAWL_KEY)


def scrape_site(domain: str, max_pages: int = MAX_PAGES_PER_DOMAIN) -> tuple[list[dict[str, str]], str | None]:
    """Extrae la home y hasta `max_pages` paginas relevantes con Firecrawl."""
    if not is_enabled():
        return [], "Firecrawl no configurado (define FIRECRAWL_KEY)"
    if ENRICHMENT_MOCK:
        return _mock_pages(domain, max_pages), None

    homepage, error = _scrape_url(f"https://{domain}")
    if error or homepage is None:
        return [], error or "Firecrawl no devolvio la home"

    pages = [homepage]
    links = find_relevant_links(
        base_url=homepage["url"],
        html=homepage["html"],
        domain=domain,
        max_links=max_pages - 1,
    )

    for link in links:
        page, _ = _scrape_url(link)
        if page is not None:
            pages.append(page)
        if len(pages) >= max_pages:
            break

    return pages, None


def _scrape_url(url: str) -> tuple[dict[str, str] | None, str | None]:
    try:
        response = requests.post(
            f"{FIRECRAWL_BASE_URL}/v2/scrape",
            json={"url": url, "formats": ["rawHtml"]},
            headers={
                "Authorization": f"Bearer {FIRECRAWL_KEY}",
                "Content-Type": "application/json",
            },
            timeout=SCRAPE_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        body: dict[str, Any] = response.json()
    except requests.Timeout:
        return None, "Firecrawl tardo demasiado en responder"
    except requests.ConnectionError as exc:
        return None, f"No se pudo conectar con Firecrawl: {_short_error(exc)}"
    except requests.RequestException as exc:
        return None, _short_error(exc)
    except ValueError as exc:
        return None, f"Respuesta JSON invalida de Firecrawl: {_short_error(exc)}"

    data = body.get("data") if isinstance(body, dict) else None
    if not isinstance(data, dict):
        return None, "Firecrawl no devolvio datos"

    html = data.get("rawHtml") or data.get("html") or ""
    if not isinstance(html, str) or not html.strip():
        return None, "Firecrawl no devolvio HTML"

    metadata = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}
    final_url = str(metadata.get("sourceURL") or metadata.get("url") or url)

    return {"url": final_url, "html": html, "timestamp": ""}, None


def _mock_pages(domain: str, max_pages: int) -> list[dict[str, str]]:
    html = (
        f"<html><head><title>{domain} (mock Firecrawl)</title>"
        f"<meta name='description' content='Pagina simulada para {domain}'></head>"
        "<body><h1>Pricing y reservas</h1>"
        "<p>Onboarding, pagos, facturacion y cancelaciones.</p>"
        "<a href='/contacto'>Contacto</a> <a href='/faq'>FAQ</a>"
        "<a href='mailto:hola@" + domain + "'>Email</a></body></html>"
    )
    return [{"url": f"https://{domain}", "html": html, "timestamp": ""}][: max(1, max_pages)]


def _short_error(exc: Exception) -> str:
    message = str(exc).replace("\n", " ").strip()
    return message[:220] or exc.__class__.__name__
