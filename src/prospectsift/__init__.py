"""Public API for ProspectSift."""

from prospectsift.api import analyze_domain, analyze_domains, export_csv, extract_pages, score_pages
from prospectsift.config import AnalysisConfig
from prospectsift.models import (
    DetectedSignal,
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
    "AnalysisConfig",
    "DetectedSignal",
    "ExtractedSite",
    "MemoryStorage",
    "MessagingResult",
    "PageContent",
    "ProspectScore",
    "ResearchResult",
    "SQLiteStorage",
    "ScoreBreakdown",
    "analyze_domain",
    "analyze_domains",
    "export_csv",
    "extract_pages",
    "score_pages",
]
