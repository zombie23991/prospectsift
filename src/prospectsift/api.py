from pathlib import Path

from prospectsift.config import AnalysisConfig
from prospectsift.domains.normalize import normalize_domain, normalize_domains
from prospectsift.exceptions import ExtractionError
from prospectsift.exporters.csv import export_results_csv
from prospectsift.extraction.pipeline import extract_with_fallback
from prospectsift.messaging.generator import generate_messaging
from prospectsift.models import ExtractedSite, PageContent, ResearchResult
from prospectsift.providers.base import BaseExtractionProvider
from prospectsift.providers.factory import build_extraction_providers, build_llm_provider
from prospectsift.scoring.engine import score_signals
from prospectsift.signals.detectors import detect_signals
from prospectsift.storage.base import StorageBackend


def analyze_domain(
    domain: str,
    config: AnalysisConfig | None = None,
    providers: list[BaseExtractionProvider] | None = None,
    storage: StorageBackend | None = None,
) -> ResearchResult:
    config = config or AnalysisConfig()
    normalized = normalize_domain(domain)
    if not normalized:
        raise ValueError("domain is empty or invalid")
    site = extract_pages(normalized, config=config, providers=providers)
    result = score_pages(site.pages, config=config, domain=normalized, source=site.source, errors=site.errors)
    if config.llm_provider != "noop":
        result = _with_messaging(result, config)
    if storage is not None:
        storage.save(result)
    return result


def analyze_domains(
    domains: list[str] | tuple[str, ...],
    config: AnalysisConfig | None = None,
    providers: list[BaseExtractionProvider] | None = None,
    storage: StorageBackend | None = None,
) -> list[ResearchResult]:
    return [
        analyze_domain(domain, config=config, providers=providers, storage=storage)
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
    company = infer_company(normalized, title)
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
        source=source or first_page.source,
        errors=errors or [],
    )


def export_csv(results: list[ResearchResult], destination: str | Path) -> Path:
    return export_results_csv(results, destination)


def infer_company(domain: str, title: str) -> str:
    if title:
        first_part = title.split("|")[0].split("-")[0].strip()
        if first_part and len(first_part) <= 60:
            return " ".join(first_part.split())
    return domain.removeprefix("www.").split(".")[0].title()


def _with_messaging(result: ResearchResult, config: AnalysisConfig) -> ResearchResult:
    provider = build_llm_provider(config)
    messaging = generate_messaging(result, provider)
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
        messaging=messaging,
        source=result.source,
        status=result.status,
        errors=result.errors,
    )
