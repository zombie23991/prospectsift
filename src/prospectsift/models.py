from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class DomainInput:
    raw: str
    domain: str


@dataclass(frozen=True)
class PageContent:
    url: str
    html: str
    title: str = ""
    description: str = ""
    text: str = ""
    source: str = ""
    timestamp: str = ""


@dataclass(frozen=True)
class ExtractedSite:
    domain: str
    pages: list[PageContent]
    source: str
    errors: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class DetectedSignal:
    name: str
    group: str
    weight: int = 1
    evidence: str = ""


@dataclass(frozen=True)
class ScoreBreakdown:
    volume: int = 0
    complexity: int = 0
    low_maturity: int = 0
    contactability: int = 0
    timing: int = 0

    @property
    def total(self) -> int:
        return min(
            100,
            self.volume
            + self.complexity
            + self.low_maturity
            + self.contactability
            + self.timing,
        )


@dataclass(frozen=True)
class ProspectScore:
    total: int
    category: str
    breakdown: ScoreBreakdown


@dataclass(frozen=True)
class MessagingResult:
    provider: str = "noop"
    status: str = "skipped"
    pain_hypothesis: str = ""
    why_this_prospect: str = ""
    suggested_persona: str = ""
    first_message: str = ""
    follow_up_1: str = ""
    follow_up_2: str = ""
    notes: str = ""


@dataclass(frozen=True)
class ResearchResult:
    domain: str
    company: str
    final_url: str
    title: str
    description: str
    pages: list[PageContent]
    signals: list[DetectedSignal]
    score: ProspectScore
    category: str
    messaging: MessagingResult = field(default_factory=MessagingResult)
    source: str = ""
    status: str = "analyzed"
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
