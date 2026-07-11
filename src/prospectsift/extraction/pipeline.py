from prospectsift.config import AnalysisConfig
from prospectsift.exceptions import ExtractionError
from prospectsift.models import ExtractedSite
from prospectsift.providers.base import BaseExtractionProvider


def extract_with_fallback(
    domain: str,
    providers: list[BaseExtractionProvider],
    config: AnalysisConfig,
) -> ExtractedSite:
    errors: list[str] = []
    for provider in providers:
        try:
            site = provider.extract(domain, config)
        except Exception as exc:  # provider boundary
            errors.append(f"{provider.name}: {str(exc)[:220]}")
            continue
        if site.pages:
            return site
        errors.extend(site.errors)
    raise ExtractionError("; ".join(errors) or "No pages extracted")
