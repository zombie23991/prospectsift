from tests.fixtures import FakeProvider

from prospectsift.api import analyze_domain
from prospectsift.config import AnalysisConfig, ResearchFieldDefinition
from prospectsift.extraction.pipeline import extract_with_fallback
from prospectsift.models import MessagingResult


def test_analysis_pipeline_with_fake_provider():
    result = analyze_domain("example.com", config=AnalysisConfig(extraction_providers=("requests",)), providers=[FakeProvider()])
    assert result.domain == "example.com"
    assert result.score.total > 0
    assert result.messaging.status == "skipped"


class FailingProvider:
    name = "failing"

    def extract(self, domain, config):
        raise RuntimeError("offline")


def test_extraction_pipeline_falls_back_after_provider_failure():
    site = extract_with_fallback(
        "example.com",
        [FailingProvider(), FakeProvider()],
        AnalysisConfig(extraction_providers=("requests",)),
    )
    assert site.source == "fake"
    assert site.pages


def test_analysis_populates_configured_generic_research_fields():
    class ResearchProvider:
        name = "research"

        def generate(self, prompt):
            assert '"funding_stage"' in prompt
            assert "general business research" in prompt
            return MessagingResult(
                provider=self.name,
                status="done",
                research_fields={"funding_stage": "Series A", "ignored": "not configured"},
            )

    result = analyze_domain(
        "example.com",
        config=AnalysisConfig(
            extraction_providers=("requests",),
            llm_provider="research",
            research_fields=(
                ResearchFieldDefinition("funding_stage", "Funding", "Find funding rounds."),
            ),
        ),
        providers=[FakeProvider()],
        llm_provider=ResearchProvider(),
    )

    assert result.research_fields == {"funding_stage": "Series A"}
