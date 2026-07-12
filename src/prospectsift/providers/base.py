from typing import Protocol

from prospectsift.config import AnalysisConfig
from prospectsift.models import DiscoveredCompany, ExtractedSite, MessagingResult


class BaseDiscoveryProvider(Protocol):
    name: str

    def discover(self, query: str, limit: int = 10) -> list[DiscoveredCompany]:
        ...


class BaseExtractionProvider(Protocol):
    name: str

    def extract(self, domain: str, config: AnalysisConfig) -> ExtractedSite:
        ...


class BaseLLMProvider(Protocol):
    name: str

    def generate(self, prompt: str) -> MessagingResult:
        ...
