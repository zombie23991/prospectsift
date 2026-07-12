import json
import re
from typing import Any

from bs4 import BeautifulSoup

from prospectsift.models import PageContent

BLOCK_TAGS = ["script", "style", "noscript", "svg", "template"]


def parse_page(url: str, html: str, source: str = "", timestamp: str = "") -> PageContent:
    soup = BeautifulSoup(html, "html.parser")
    return PageContent(
        url=url,
        html=html,
        title=extract_title(soup),
        description=extract_description(soup),
        site_name=extract_site_name(soup),
        text=extract_visible_text_from_soup(soup),
        source=source,
        timestamp=timestamp,
    )


def extract_title(soup: BeautifulSoup) -> str:
    if soup.title and soup.title.string:
        return clean_space(soup.title.string)
    return ""


def extract_description(soup: BeautifulSoup) -> str:
    tag = soup.find("meta", attrs={"name": re.compile("^description$", re.I)})
    if not tag:
        tag = soup.find("meta", attrs={"property": re.compile("^og:description$", re.I)})
    return clean_space(str(tag.get("content", ""))) if tag else ""


def extract_site_name(soup: BeautifulSoup) -> str:
    for tag in (
        soup.find("meta", attrs={"property": "og:site_name"}),
        soup.find("meta", attrs={"name": "application-name"}),
    ):
        value = clean_space(str(tag.get("content", ""))) if tag else ""
        if value:
            return value
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            value = json.loads(script.string or script.get_text())
        except (json.JSONDecodeError, TypeError):
            continue
        organization = _organization_name(value)
        if organization:
            return organization
    return ""


def _organization_name(value: Any) -> str:
    if isinstance(value, list):
        return next((result for item in value if (result := _organization_name(item))), "")
    if not isinstance(value, dict):
        return ""
    item_type = value.get("@type", "")
    types = item_type if isinstance(item_type, list) else [item_type]
    if any(str(item).lower() in {"organization", "corporation", "localbusiness"} for item in types):
        org_name = value.get("name")
        if isinstance(org_name, str) and clean_space(org_name):
            return clean_space(org_name)
    graph = value.get("@graph")
    return _organization_name(graph) if graph else ""


def extract_visible_text_from_soup(soup: BeautifulSoup) -> str:
    for tag in soup(BLOCK_TAGS):
        tag.decompose()
    return clean_space(soup.get_text(" ", strip=True))


def clean_space(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()
