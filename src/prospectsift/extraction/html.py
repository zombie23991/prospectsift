import re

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


def extract_visible_text_from_soup(soup: BeautifulSoup) -> str:
    for tag in soup(BLOCK_TAGS):
        tag.decompose()
    return clean_space(soup.get_text(" ", strip=True))


def clean_space(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()
