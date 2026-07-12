import re
from datetime import UTC, datetime
from pathlib import Path

from prospectsift.config import AnalysisConfig
from prospectsift.domains.normalize import normalize_domain, normalize_domains
from prospectsift.exceptions import ExtractionError
from prospectsift.exporters.csv import export_results_csv
from prospectsift.extraction.pipeline import extract_with_fallback
from prospectsift.messaging.generator import generate_messaging
from prospectsift.models import DiscoveredCompany, ExtractedSite, PageContent, ResearchResult
from prospectsift.providers.base import (
    BaseDiscoveryProvider,
    BaseExtractionProvider,
    BaseLLMProvider,
)
from prospectsift.providers.factory import (
    build_discovery_provider,
    build_extraction_providers,
    build_llm_provider,
)
from prospectsift.scoring.engine import score_signals
from prospectsift.signals.detectors import detect_signals
from prospectsift.storage.base import StorageBackend


def analyze_domain(
    domain: str,
    config: AnalysisConfig | None = None,
    providers: list[BaseExtractionProvider] | None = None,
    llm_provider: BaseLLMProvider | None = None,
    storage: StorageBackend | None = None,
) -> ResearchResult:
    config = config or AnalysisConfig()
    normalized = normalize_domain(domain)
    if not normalized:
        raise ValueError("domain is empty or invalid")
    site = extract_pages(normalized, config=config, providers=providers)
    result = score_pages(site.pages, config=config, domain=normalized, source=site.source, errors=site.errors)
    if config.llm_provider != "noop":
        result = _with_messaging(result, config, llm_provider)
    if storage is not None:
        storage.save(result)
    return result


def discover_companies(
    query: str,
    limit: int = 10,
    provider: BaseDiscoveryProvider | None = None,
) -> list[DiscoveredCompany]:
    clean_query = " ".join(query.split())
    if not clean_query:
        raise ValueError("discovery query cannot be empty")
    if len(clean_query) > 500:
        raise ValueError("discovery query must be 500 characters or fewer")
    return (provider or build_discovery_provider()).discover(clean_query, max(1, min(limit, 25)))


def analyze_domains(
    domains: list[str] | tuple[str, ...],
    config: AnalysisConfig | None = None,
    providers: list[BaseExtractionProvider] | None = None,
    llm_provider: BaseLLMProvider | None = None,
    storage: StorageBackend | None = None,
) -> list[ResearchResult]:
    return [
        analyze_domain(
            domain,
            config=config,
            providers=providers,
            llm_provider=llm_provider,
            storage=storage,
        )
        for domain in normalize_domains(domains)
    ]


def extract_pages(
    domain: str,
    config: AnalysisConfig | None = None,
    providers: list[BaseExtractionProvider] | None = None,
) -> ExtractedSite:
    config = config or AnalysisConfig()
    normalized = normalize_domain(domain)
    if not normalized:
        raise ValueError("domain is empty or invalid")
    provider_chain = providers or build_extraction_providers(config)
    return extract_with_fallback(normalized, provider_chain, config)


def score_pages(
    pages: list[PageContent],
    config: AnalysisConfig | None = None,
    domain: str = "",
    source: str = "",
    errors: list[str] | None = None,
) -> ResearchResult:
    config = config or AnalysisConfig()
    if not pages:
        raise ExtractionError("Cannot score an empty page list")
    signals = detect_signals(pages)
    score = score_signals(signals, config)
    first_page = pages[0]
    normalized = normalize_domain(domain or first_page.url)
    title = first_page.title
    company = infer_company(normalized, title, first_page.site_name)
    return ResearchResult(
        domain=normalized,
        company=company,
        final_url=first_page.url,
        title=title,
        description=first_page.description,
        pages=pages,
        signals=signals,
        score=score,
        category=score.category,
        research_fields=_base_research_fields(config, first_page.description),
        source=source or first_page.source,
        errors=errors or [],
        analyzed_at=datetime.now(UTC).isoformat(),
    )


def export_csv(results: list[ResearchResult], destination: str | Path) -> Path:
    return export_results_csv(results, destination)


def infer_company(domain: str, title: str, site_name: str = "") -> str:
    if site_name:
        clean_site_name = " ".join(site_name.split())
        if len(clean_site_name) <= 60:
            return clean_site_name
    domain_label = domain.removeprefix("www.").split(".")[0]
    if title:
        first_part = re.split(r"\s+[|\-–—:]\s+", title, maxsplit=1)[0].strip()
        words = first_part.split()
        normalized_part = re.sub(r"[^a-z0-9]", "", first_part.lower())
        normalized_domain = re.sub(r"[^a-z0-9]", "", domain_label.lower())
        if 1 <= len(words) <= 4 and normalized_domain and normalized_domain in normalized_part:
            return " ".join(words)
    return domain_label.replace("-", " ").replace("_", " ").title()


def _with_messaging(
    result: ResearchResult,
    config: AnalysisConfig,
    provider: BaseLLMProvider | None = None,
) -> ResearchResult:
    provider = provider or build_llm_provider(config)
    messaging = generate_messaging(result, provider, config.research_fields)
    configured_keys = {field.key for field in config.research_fields}
    generated_fields = {
        key: value for key, value in messaging.research_fields.items() if key in configured_keys
    }
    return ResearchResult(
        domain=result.domain,
        company=result.company,
        final_url=result.final_url,
        title=result.title,
        description=result.description,
        pages=result.pages,
        signals=result.signals,
        score=result.score,
        category=result.category,
        research_fields={**result.research_fields, **generated_fields},
        messaging=messaging,
        source=result.source,
        status=result.status,
        errors=result.errors,
        analyzed_at=result.analyzed_at,
    )


def _base_research_fields(config: AnalysisConfig, description: str) -> dict[str, str]:
    values = {field.key: "" for field in config.research_fields}
    if "summary" in values:
        values["summary"] = description.strip()
    return values
