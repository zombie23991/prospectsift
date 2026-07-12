from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

import requests

from prospectsift.exceptions import DiscoveryError, ProviderConfigurationError
from prospectsift.models import DiscoveredCompany

NON_OFFICIAL_HOSTS = {
    "amazon.com",
    "angel.co",
    "bloomberg.com",
    "capterra.com",
    "clutch.co",
    "crunchbase.com",
    "facebook.com",
    "f6s.com",
    "forbes.com",
    "g2.com",
    "getapp.com",
    "github.com",
    "glassdoor.com",
    "instagram.com",
    "linkedin.com",
    "medium.com",
    "pinterest.com",
    "producthunt.com",
    "quora.com",
    "reddit.com",
    "saashub.com",
    "similarweb.com",
    "substack.com",
    "techcrunch.com",
    "tiktok.com",
    "trustpilot.com",
    "twitter.com",
    "wikipedia.org",
    "x.com",
    "ycombinator.com",
    "youtube.com",
}


class SerpAPIDiscoveryProvider:
    name = "serpapi"

    def __init__(
        self,
        api_key: str | None,
        *,
        timeout_seconds: int = 20,
        base_url: str = "https://serpapi.com/search.json",
        user_agent: str = "ProspectSift/0.1",
    ) -> None:
        self.api_key = (api_key or "").strip()
        self.timeout_seconds = timeout_seconds
        self.base_url = base_url
        self.user_agent = user_agent

    def discover(self, query: str, limit: int = 10) -> list[DiscoveredCompany]:
        clean_query = " ".join(query.split())
        if not clean_query:
            raise ValueError("discovery query cannot be empty")
        if not self.api_key:
            raise ProviderConfigurationError("SerpAPI requires an API key")
        safe_limit = max(1, min(limit, 25))
        try:
            params: dict[str, str | int] = {
                "engine": "google",
                "q": clean_query,
                "num": max(10, min(safe_limit * 2, 50)),
                "api_key": self.api_key,
            }
            response = requests.get(
                self.base_url,
                params=params,
                headers={"User-Agent": self.user_agent},
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
            payload: Any = response.json()
        except requests.Timeout as exc:
            raise DiscoveryError("SerpAPI timed out") from exc
        except (requests.RequestException, ValueError) as exc:
            raise DiscoveryError("SerpAPI returned an invalid response") from exc
        if not isinstance(payload, dict):
            raise DiscoveryError("SerpAPI returned an invalid response")
        if isinstance(payload.get("error"), str):
            raise DiscoveryError(str(payload["error"])[:220])
        organic = payload.get("organic_results")
        if not isinstance(organic, list):
            return []
        return _companies_from_results(organic, safe_limit)


def _companies_from_results(results: list[Any], limit: int) -> list[DiscoveredCompany]:
    companies: list[DiscoveredCompany] = []
    seen: set[str] = set()
    for item in results:
        if not isinstance(item, dict):
            continue
        source_url = str(item.get("link", ""))
        domain = _official_domain(source_url)
        if not domain or domain in seen:
            continue
        seen.add(domain)
        title = str(item.get("title", "")).strip()
        companies.append(
            DiscoveredCompany(
                company=_company_from_title(title, domain),
                domain=domain,
                title=title,
                snippet=str(item.get("snippet", "")).strip(),
                source_url=source_url,
            )
        )
        if len(companies) >= limit:
            break
    return companies


def _official_domain(url: str) -> str:
    host = (urlparse(url).hostname or "").lower().removeprefix("www.").rstrip(".")
    if not host or "." not in host:
        return ""
    if any(host == blocked or host.endswith(f".{blocked}") for blocked in NON_OFFICIAL_HOSTS):
        return ""
    return host


def _company_from_title(title: str, domain: str) -> str:
    cleaned = re.split(r"\s+[|:\-–—]\s+", title, maxsplit=1)[0].strip()
    if cleaned and len(cleaned) <= 80:
        return cleaned
    return domain.split(".")[0].replace("-", " ").title()
