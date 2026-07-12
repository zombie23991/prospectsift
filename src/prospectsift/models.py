from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class DomainInput:
    raw: str
    domain: str


@dataclass(frozen=True)
class DiscoveredCompany:
    company: str
    domain: str
    title: str = ""
    snippet: str = ""
    source_url: str = ""


@dataclass(frozen=True)
class PageContent:
    url: str
    html: str
    title: str = ""
    description: str = ""
    site_name: str = ""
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
    research_fields: dict[str, str] = field(default_factory=dict)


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
    research_fields: dict[str, str] = field(default_factory=dict)
    messaging: MessagingResult = field(default_factory=MessagingResult)
    source: str = ""
    status: str = "analyzed"
    errors: list[str] = field(default_factory=list)
    analyzed_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ResearchResult:
        """Rebuild a typed result from current or legacy persisted JSON."""
        if not isinstance(data, dict):
            raise ValueError("research result payload must be an object")

        pages = [_page_from_dict(item) for item in _objects(data.get("pages"))]
        signals = [_signal_from_dict(item) for item in _objects(data.get("signals"))]
        raw_score = data.get("score")
        score_data: dict[str, Any] = raw_score if isinstance(raw_score, dict) else {}
        raw_breakdown = score_data.get("breakdown")
        breakdown_data: dict[str, Any] = (
            raw_breakdown if isinstance(raw_breakdown, dict) else {}
        )
        breakdown = ScoreBreakdown(
            volume=_integer(breakdown_data.get("volume")),
            complexity=_integer(breakdown_data.get("complexity")),
            low_maturity=_integer(breakdown_data.get("low_maturity")),
            contactability=_integer(breakdown_data.get("contactability")),
            timing=_integer(breakdown_data.get("timing")),
        )
        category = _text(data.get("category") or score_data.get("category"), "Manual review")
        score = ProspectScore(
            total=_integer(score_data.get("total"), breakdown.total),
            category=_text(score_data.get("category"), category),
            breakdown=breakdown,
        )
        raw_messaging = data.get("messaging")
        messaging_data: dict[str, Any] = (
            raw_messaging if isinstance(raw_messaging, dict) else {}
        )
        domain = _text(data.get("domain"))
        if not domain:
            raise ValueError("research result payload is missing domain")
        return cls(
            domain=domain,
            company=_text(data.get("company"), domain.split(".")[0].title()),
            final_url=_text(data.get("final_url"), f"https://{domain}"),
            title=_text(data.get("title")),
            description=_text(data.get("description")),
            pages=pages,
            signals=signals,
            score=score,
            category=category,
            research_fields=_string_mapping(data.get("research_fields")),
            messaging=MessagingResult(
                provider=_text(messaging_data.get("provider"), "noop"),
                status=_text(messaging_data.get("status"), "skipped"),
                pain_hypothesis=_text(messaging_data.get("pain_hypothesis")),
                why_this_prospect=_text(messaging_data.get("why_this_prospect")),
                suggested_persona=_text(messaging_data.get("suggested_persona")),
                first_message=_text(messaging_data.get("first_message")),
                follow_up_1=_text(messaging_data.get("follow_up_1")),
                follow_up_2=_text(messaging_data.get("follow_up_2")),
                notes=_text(messaging_data.get("notes")),
                research_fields=_string_mapping(messaging_data.get("research_fields")),
            ),
            source=_text(data.get("source")),
            status=_text(data.get("status"), "analyzed"),
            errors=[str(item) for item in data.get("errors", []) if isinstance(item, str)],
            analyzed_at=_text(data.get("analyzed_at")),
        )


def _objects(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _text(value: Any, default: str = "") -> str:
    return value if isinstance(value, str) else default


def _integer(value: Any, default: int = 0) -> int:
    if isinstance(value, bool):
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _string_mapping(value: Any) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    return {
        str(key): str(item)
        for key, item in value.items()
        if isinstance(key, str) and isinstance(item, (str, int, float, bool))
    }
def _page_from_dict(data: dict[str, Any]) -> PageContent:
    return PageContent(
        url=_text(data.get("url")),
        html=_text(data.get("html")),
        title=_text(data.get("title")),
        description=_text(data.get("description")),
        site_name=_text(data.get("site_name")),
        text=_text(data.get("text")),
        source=_text(data.get("source")),
        timestamp=_text(data.get("timestamp")),
    )


def _signal_from_dict(data: dict[str, Any]) -> DetectedSignal:
    return DetectedSignal(
        name=_text(data.get("name")),
        group=_text(data.get("group")),
        weight=_integer(data.get("weight"), 1),
        evidence=_text(data.get("evidence")),
    )
