"""Cliente de SerpAPI para descubrir empresas y resolver su web oficial.

Esta capa esta "gated": si no hay `SERPAPI_KEY` configurada, las funciones
devuelven `(vacio, motivo)` y el resto del pipeline sigue funcionando con la
lista manual de dominios. Con `ENRICHMENT_MOCK=1` se usan datos simulados para
desarrollar sin gastar creditos.
"""

import re
from typing import Any
from urllib.parse import urlparse

import requests

from app.config import (
    ENRICHMENT_MOCK,
    REQUEST_TIMEOUT_SECONDS,
    SERPAPI_BASE_URL,
    SERPAPI_KEY,
    USER_AGENT,
)
from app.intel import GIANT_DOMAINS

# Hosts que nunca son la web oficial de la empresa (redes, directorios, reviews).
NON_OFFICIAL_HOSTS = {
    "linkedin.com",
    "facebook.com",
    "twitter.com",
    "x.com",
    "instagram.com",
    "youtube.com",
    "tiktok.com",
    "pinterest.com",
    "reddit.com",
    "crunchbase.com",
    "wikipedia.org",
    "glassdoor.com",
    "indeed.com",
    "g2.com",
    "capterra.com",
    "getapp.com",
    "trustpilot.com",
    "github.com",
    "medium.com",
    "apps.apple.com",
    "play.google.com",
    "amazon.com",
    "bloomberg.com",
    "yelp.com",
    # Directorios / agregadores / prensa: nunca son el SaaS objetivo.
    "f6s.com",
    "wellfound.com",
    "angel.co",
    "angellist.com",
    "producthunt.com",
    "betalist.com",
    "substack.com",
    "ycombinator.com",
    "builtin.com",
    "clutch.co",
    "goodfirms.co",
    "saashub.com",
    "similarweb.com",
    "owler.com",
    "pitchbook.com",
    "tracxn.com",
    "getlatka.com",
    "eu-startups.com",
    "sifted.eu",
    "techcrunch.com",
    "forbes.com",
    "businessinsider.com",
    "reddit.com",
    "quora.com",
}


def is_enabled() -> bool:
    """True si hay key o si estamos en modo mock."""
    return ENRICHMENT_MOCK or bool(SERPAPI_KEY)


def resolve_official_site(company_name: str, location: str = "") -> tuple[str | None, str | None]:
    """Devuelve el dominio oficial de una empresa a partir de su nombre."""
    name = (company_name or "").strip()
    if not name:
        return None, "Nombre de empresa vacio"
    if not is_enabled():
        return None, "SerpAPI no configurado (define SERPAPI_KEY)"
    if ENRICHMENT_MOCK:
        return _mock_domain(name), None

    query = f"{name} {location}".strip()
    results, error = _google_search(query, num=10)
    if error:
        return None, error

    domain = _pick_official_domain(results, name)
    if not domain:
        return None, f"No se encontro web oficial para: {name}"
    return domain, None


def search_companies(criteria: str, max_results: int = 10) -> tuple[list[dict[str, str]], str | None]:
    """Descubre empresas a partir de un criterio libre (sector, keywords, pais)."""
    text = (criteria or "").strip()
    if not text:
        return [], "Criterio de busqueda vacio"
    if not is_enabled():
        return [], "SerpAPI no configurado (define SERPAPI_KEY)"
    if ENRICHMENT_MOCK:
        return _mock_companies(text, max_results), None

    results, error = _google_search(text, num=max(max_results * 2, 10))
    if error:
        return [], error
    return _organic_to_companies(results, max_results), None


def _google_search(query: str, num: int) -> tuple[list[dict[str, Any]], str | None]:
    params = {
        "engine": "google",
        "q": query,
        "num": num,
        "hl": "es",  # interfaz en español: sesga hacia resultados ES/LATAM (ICP)
        "api_key": SERPAPI_KEY,
    }
    try:
        response = requests.get(
            SERPAPI_BASE_URL,
            params=params,
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        data: dict[str, Any] = response.json()
    except requests.Timeout:
        return [], "SerpAPI tardo demasiado en responder"
    except requests.ConnectionError as exc:
        return [], f"No se pudo conectar con SerpAPI: {_short_error(exc)}"
    except requests.RequestException as exc:
        return [], _short_error(exc)
    except ValueError as exc:
        return [], f"Respuesta JSON invalida de SerpAPI: {_short_error(exc)}"

    if isinstance(data.get("error"), str):
        return [], f"SerpAPI: {data['error']}"

    organic = data.get("organic_results")
    return organic if isinstance(organic, list) else [], None


def _pick_official_domain(results: list[dict[str, Any]], company_name: str) -> str | None:
    candidates: list[str] = []
    for result in results:
        domain = _registrable_domain(str(result.get("link", "")))
        if domain and domain not in candidates:
            candidates.append(domain)

    name_slug = _slug(company_name)
    # Prioriza el dominio cuya raiz coincide con el nombre de la empresa.
    for domain in candidates:
        root = _slug(domain.split(".")[0])
        if root and (root in name_slug or name_slug.startswith(root)):
            return domain
    # Si no hay coincidencia, el primer resultado no descartado.
    return candidates[0] if candidates else None


def _organic_to_companies(results: list[dict[str, Any]], max_results: int) -> list[dict[str, str]]:
    companies: list[dict[str, str]] = []
    seen: set[str] = set()

    for result in results:
        url = str(result.get("link", ""))
        domain = _registrable_domain(url)
        if not domain or domain in seen:
            continue
        seen.add(domain)
        companies.append(
            {
                "company": _company_from_title(str(result.get("title", "")), domain),
                "domain": domain,
                "title": str(result.get("title", "")),
                "snippet": str(result.get("snippet", "")),
                "source_url": url,
            }
        )
        if len(companies) >= max_results:
            break

    return companies


def _registrable_domain(url: str) -> str:
    host = (urlparse(url).hostname or "").lower().removeprefix("www.")
    if not host:
        return ""
    for blocked in NON_OFFICIAL_HOSTS:
        if host == blocked or host.endswith(f".{blocked}"):
            return ""
    if host in GIANT_DOMAINS:  # fuera de ICP: gigantes conocidos
        return ""
    return host


def _company_from_title(title: str, domain: str) -> str:
    cleaned = re.split(r"\s+[|\-–—:]\s+", title.strip())[0].strip()
    return cleaned or domain.split(".")[0].capitalize()


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


def _mock_domain(company_name: str) -> str:
    return f"{_slug(company_name) or 'empresa'}.com"


def _mock_companies(criteria: str, max_results: int) -> list[dict[str, str]]:
    base = _slug(criteria) or "empresa"
    companies: list[dict[str, str]] = []
    for index in range(1, max(1, min(max_results, 5)) + 1):
        domain = f"{base}{index}.com"
        companies.append(
            {
                "company": f"{base.capitalize()} {index}",
                "domain": domain,
                "title": f"{base.capitalize()} {index} | {criteria}",
                "snippet": f"Resultado simulado para el criterio: {criteria}",
                "source_url": f"https://{domain}",
            }
        )
    return companies


def _short_error(exc: Exception) -> str:
    message = str(exc).replace("\n", " ").strip()
    return message[:220] or exc.__class__.__name__
