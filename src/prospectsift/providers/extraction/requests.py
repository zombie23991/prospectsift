import time

import requests

from prospectsift.config import AnalysisConfig
from prospectsift.extraction.html import parse_page
from prospectsift.extraction.links import find_relevant_links
from prospectsift.models import ExtractedSite, PageContent


class RequestsProvider:
    name = "requests"

    def extract(self, domain: str, config: AnalysisConfig) -> ExtractedSite:
        homepage = self._fetch_homepage(domain, config)
        pages = [homepage]
        links = find_relevant_links(
            base_url=homepage.url,
            html=homepage.html,
            domain=domain,
            max_links=config.max_pages - 1,
        )
        for link in links:
            if config.rate_limit_seconds:
                time.sleep(config.rate_limit_seconds)
            try:
                pages.append(self._fetch_url(link, config))
            except Exception:
                continue
            if len(pages) >= config.max_pages:
                break
        return ExtractedSite(domain=domain, pages=pages, source=self.name)

    def _fetch_homepage(self, domain: str, config: AnalysisConfig) -> PageContent:
        errors: list[str] = []
        for scheme in ("https", "http"):
            url = f"{scheme}://{domain}"
            try:
                return self._fetch_url(url, config)
            except requests.RequestException as exc:
                errors.append(f"{url}: {exc}")
        raise RuntimeError("; ".join(errors) or "No current web response")

    def _fetch_url(self, url: str, config: AnalysisConfig) -> PageContent:
        response = requests.get(
            url,
            headers={"User-Agent": config.user_agent},
            timeout=config.request_timeout,
            allow_redirects=True,
        )
        response.raise_for_status()
        if "charset" not in response.headers.get("content-type", "").lower():
            response.encoding = response.apparent_encoding or "utf-8"
        content_type = response.headers.get("content-type", "")
        if "html" not in content_type.lower() and not response.text.strip().startswith("<"):
            raise RuntimeError(f"Non-HTML response at {url}")
        return parse_page(response.url, response.text, source=self.name)
