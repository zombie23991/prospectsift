from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class AnalysisConfig:
    """Runtime configuration for analysis.

    Defaults are intentionally side-effect free: no files, no database, no paid
    APIs and no LLM calls.
    """

    max_pages: int = 8
    request_timeout: int = 20
    user_agent: str = "ProspectSift/0.1"
    rate_limit_seconds: float = 0.0
    commoncrawl_index: str = "CC-MAIN-2026-21"
    save_html: bool = False
    use_storage: bool = False
    extraction_providers: tuple[str, ...] = ("requests", "commoncrawl")
    llm_provider: str = "noop"
    language: str = "en"
    scoring_thresholds: dict[str, int] = field(
        default_factory=lambda: {
            "top_prospect": 85,
            "strong_prospect": 70,
            "manual_review": 55,
        }
    )

    def __post_init__(self) -> None:
        if self.max_pages < 1:
            raise ValueError("max_pages must be at least 1")
        if self.request_timeout < 1:
            raise ValueError("request_timeout must be at least 1 second")
        if self.rate_limit_seconds < 0:
            raise ValueError("rate_limit_seconds cannot be negative")
        if not self.user_agent.strip():
            raise ValueError("user_agent cannot be empty")
        if not self.extraction_providers:
            raise ValueError("at least one extraction provider is required")
