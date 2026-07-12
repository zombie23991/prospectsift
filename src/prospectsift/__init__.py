"""Public API for ProspectSift."""

__author__ = "Intake"
__copyright__ = "Copyright 2026 Intake"
__url__ = "https://www.intake.es"
__version__ = "0.1.0"

from prospectsift.api import (
    analyze_domain,
    analyze_domains,
    discover_companies,
    export_csv,
    extract_pages,
    score_pages,
)
from prospectsift.config import (
    AnalysisConfig,
    AnalysisSettings,
    AppSettings,
    ExtractionProviderSettings,
    LLMProviderSettings,
    ProviderSettings,
    ResearchFieldDefinition,
    ResearchSettings,
    SecuritySettings,
    SettingsResolver,
    StorageSettings,
    UISettings,
)
from prospectsift.models import (
    DetectedSignal,
    DiscoveredCompany,
    ExtractedSite,
    MessagingResult,
    PageContent,
    ProspectScore,
    ResearchResult,
    ScoreBreakdown,
)
from prospectsift.storage.memory import MemoryStorage
from prospectsift.storage.sqlite import SQLiteStorage

__all__ = [
    "__version__",
    "AnalysisConfig",
    "AnalysisSettings",
    "AppSettings",
    "DetectedSignal",
    "DiscoveredCompany",
    "ExtractedSite",
    "ExtractionProviderSettings",
    "LLMProviderSettings",
    "MemoryStorage",
    "MessagingResult",
    "PageContent",
    "ProspectScore",
    "ProviderSettings",
    "ResearchFieldDefinition",
    "ResearchSettings",
    "ResearchResult",
    "SQLiteStorage",
    "SecuritySettings",
    "SettingsResolver",
    "ScoreBreakdown",
    "StorageSettings",
    "UISettings",
    "analyze_domain",
    "analyze_domains",
    "discover_companies",
    "export_csv",
    "extract_pages",
    "score_pages",
]
