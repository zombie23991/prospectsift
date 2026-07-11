import json
from io import BytesIO
from typing import Any
from urllib.parse import urlparse

import requests
from warcio.archiveiterator import ArchiveIterator

from prospectsift.config import AnalysisConfig
from prospectsift.extraction.html import parse_page
from prospectsift.models import ExtractedSite

DATA_URL_PREFIX = "https://data.commoncrawl.org/"


class CommonCrawlProvider:
    name = "commoncrawl"

    def extract(self, domain: str, config: AnalysisConfig) -> ExtractedSite:
        records = fetch_index_records(domain, config)
        pages = []
        for record in order_records(records, domain)[: config.max_pages]:
            html = download_html_fragment(record, config)
            pages.append(
                parse_page(
                    str(record.get("url", "")),
                    html,
                    source=self.name,
                    timestamp=str(record.get("timestamp", "")),
                )
            )
        return ExtractedSite(domain=domain, pages=pages, source=self.name)


def fetch_index_records(domain: str, config: AnalysisConfig) -> list[dict[str, Any]]:
    index_url = f"https://index.commoncrawl.org/{config.commoncrawl_index}-index"
    response = requests.get(
        index_url,
        params=[
            ("url", f"{domain}/*"),
            ("output", "json"),
            ("filter", "status:200"),
            ("filter", "mime:text/html"),
            ("limit", str(config.max_pages)),
        ],
        headers={"User-Agent": config.user_agent},
        timeout=config.request_timeout,
    )
    if response.status_code == 404:
        return []
    response.raise_for_status()
    return parse_json_lines(response.text)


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


def order_records(records: list[dict[str, Any]], domain: str) -> list[dict[str, Any]]:
    return sorted(
        records,
        key=lambda record: (
            0 if is_homepage(str(record.get("url", "")), domain) else 1,
            len(str(record.get("url", ""))),
        ),
    )


def download_html_fragment(record: dict[str, Any], config: AnalysisConfig) -> str:
    filename = str(record["filename"])
    offset = int(record["offset"])
    length = int(record["length"])
    end = offset + length - 1
    response = requests.get(
        f"{DATA_URL_PREFIX}{filename}",
        headers={"Range": f"bytes={offset}-{end}", "User-Agent": config.user_agent},
        timeout=config.request_timeout,
    )
    if response.status_code != 206:
        raise RuntimeError(f"Common Crawl byte range failed with status {response.status_code}")
    response.raise_for_status()
    return extract_html_from_warc(response.content)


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
