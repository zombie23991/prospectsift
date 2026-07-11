import json
from io import BytesIO
from typing import Any
from urllib.parse import urlparse

import requests
from warcio.archiveiterator import ArchiveIterator

from app.config import DATA_URL_PREFIX, INDEX_URL, REQUEST_TIMEOUT_SECONDS, USER_AGENT


def fetch_commoncrawl_pages(domain: str, limit: int, max_pages: int) -> list[dict[str, str]]:
    records = fetch_index_records(domain, limit)
    ordered_records = order_records(records, domain)
    pages: list[dict[str, str]] = []

    for record in ordered_records[:max_pages]:
        html = download_html_fragment(record)
        pages.append(
            {
                "url": str(record.get("url", "")),
                "html": html,
                "timestamp": str(record.get("timestamp", "")),
            }
        )

    return pages


def fetch_index_records(domain: str, limit: int) -> list[dict[str, Any]]:
    params = [
        ("url", f"{domain}/*"),
        ("output", "json"),
        ("filter", "status:200"),
        ("filter", "mime:text/html"),
        ("limit", str(limit)),
    ]
    response = requests.get(
        INDEX_URL,
        params=params,
        headers={"User-Agent": USER_AGENT},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )

    if response.status_code == 404:
        return []

    response.raise_for_status()
    return parse_json_lines(response.text)


def order_records(records: list[dict[str, Any]], domain: str) -> list[dict[str, Any]]:
    return sorted(
        records,
        key=lambda record: (
            0 if is_homepage(str(record.get("url", "")), domain) else 1,
            len(str(record.get("url", ""))),
        ),
    )


def download_html_fragment(record: dict[str, Any]) -> str:
    filename = str(record["filename"])
    offset = int(record["offset"])
    length = int(record["length"])
    end = offset + length - 1

    response = requests.get(
        f"{DATA_URL_PREFIX}{filename}",
        headers={
            "Range": f"bytes={offset}-{end}",
            "User-Agent": USER_AGENT,
        },
        timeout=REQUEST_TIMEOUT_SECONDS,
    )

    if response.status_code != 206:
        raise RuntimeError(
            f"Common Crawl did not return a byte range for {filename} "
            f"(status {response.status_code})"
        )

    response.raise_for_status()
    return extract_html_from_warc(response.content)


def parse_json_lines(body: str) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for line in body.splitlines():
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return records


def extract_html_from_warc(content: bytes) -> str:
    for warc_record in ArchiveIterator(BytesIO(content)):
        payload = warc_record.content_stream().read()
        return payload.decode("utf-8", errors="replace")

    raise RuntimeError("No WARC record found in downloaded fragment")


def is_homepage(url: str, domain: str) -> bool:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    path = parsed.path or "/"
    root_domain = domain[4:] if domain.startswith("www.") else domain
    accepted_hosts = {domain, root_domain, f"www.{root_domain}"}
    return host in accepted_hosts and path == "/"
