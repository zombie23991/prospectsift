import os
from typing import Any

import requests

from prospectsift.config import AnalysisConfig
from prospectsift.extraction.html import parse_page
from prospectsift.extraction.links import find_relevant_links
from prospectsift.models import ExtractedSite


class FirecrawlProvider:
    name = "firecrawl"

    def extract(self, domain: str, config: AnalysisConfig) -> ExtractedSite:
        key = os.getenv("FIRECRAWL_KEY", "").strip()
        if not key:
            return ExtractedSite(domain=domain, pages=[], source=self.name, errors=["FIRECRAWL_KEY not set"])
        base_url = os.getenv("FIRECRAWL_BASE_URL", "https://api.firecrawl.dev").rstrip("/")
        homepage = self._scrape_url(f"https://{domain}", key, base_url, config)
        pages = [homepage]
        links = find_relevant_links(homepage.url, homepage.html, domain, config.max_pages - 1)
        for link in links:
            try:
                pages.append(self._scrape_url(link, key, base_url, config))
            except Exception:
                continue
            if len(pages) >= config.max_pages:
                break
        return ExtractedSite(domain=domain, pages=pages, source=self.name)

    def _scrape_url(self, url: str, key: str, base_url: str, config: AnalysisConfig):
        response = requests.post(
            f"{base_url}/v2/scrape",
            json={"url": url, "formats": ["rawHtml"]},
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            timeout=max(config.request_timeout, 45),
        )
        response.raise_for_status()
        body: dict[str, Any] = response.json()
        data = body.get("data") if isinstance(body, dict) else None
        if not isinstance(data, dict):
            raise RuntimeError("Firecrawl returned no data")
        html = data.get("rawHtml") or data.get("html") or ""
        if not isinstance(html, str) or not html.strip():
            raise RuntimeError("Firecrawl returned no HTML")
        raw_metadata = data.get("metadata")
        metadata = raw_metadata if isinstance(raw_metadata, dict) else {}
        final_url = str(metadata.get("sourceURL") or metadata.get("url") or url)
        return parse_page(final_url, html, source=self.name)
