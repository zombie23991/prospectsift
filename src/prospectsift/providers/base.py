from typing import Protocol

from prospectsift.config import AnalysisConfig
from prospectsift.models import ExtractedSite, MessagingResult


class BaseExtractionProvider(Protocol):
    name: str

    def extract(self, domain: str, config: AnalysisConfig) -> ExtractedSite:
        ...


class BaseLLMProvider(Protocol):
    name: str

    def generate(self, prompt: str) -> MessagingResult:
        ...
