from urllib.parse import urlparse

import requests

from app.config import MAX_PAGES_PER_DOMAIN, REQUEST_TIMEOUT_SECONDS, USER_AGENT
from app.html_tools import find_relevant_links


def fetch_current_web_pages(
    domain: str,
    max_pages: int = MAX_PAGES_PER_DOMAIN,
) -> list[dict[str, str]]:
    homepage = fetch_homepage(domain)
    pages = [homepage]
    links = find_relevant_links(
        base_url=homepage["url"],
        html=homepage["html"],
        domain=domain,
        max_links=max_pages - 1,
    )

    for link in links:
        try:
            pages.append(fetch_url(link))
        except Exception:
            continue
        if len(pages) >= max_pages:
            break

    return pages


def fetch_homepage(domain: str) -> dict[str, str]:
    errors: list[str] = []

    for scheme in ("https", "http"):
        url = f"{scheme}://{domain}"
        try:
            return fetch_url(url)
        except requests.RequestException as exc:
            errors.append(f"{url}: {exc}")

    raise RuntimeError("; ".join(errors) or "No current web response")


def fetch_url(url: str) -> dict[str, str]:
    response = requests.get(
        url,
        headers={"User-Agent": USER_AGENT},
        timeout=REQUEST_TIMEOUT_SECONDS,
        allow_redirects=True,
    )
    response.raise_for_status()

    # Si la web no declara charset, requests asume ISO-8859-1 y rompe los
    # acentos (mojibake). Usamos la deteccion real del contenido.
    if "charset" not in response.headers.get("content-type", "").lower():
        response.encoding = response.apparent_encoding or "utf-8"

    content_type = response.headers.get("content-type", "")
    if "html" not in content_type.lower() and response.text.strip().startswith("<") is False:
        raise RuntimeError(f"Non-HTML response at {url}")

    return {
        "url": response.url,
        "html": response.text,
        "timestamp": "",
    }


def final_domain(url: str) -> str:
    return (urlparse(url).hostname or "").lower()
