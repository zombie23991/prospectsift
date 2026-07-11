from typing import Protocol

from prospectsift.models import ResearchResult


class StorageBackend(Protocol):
    def save(self, result: ResearchResult) -> None:
        ...

    def list(self) -> list[ResearchResult]:
        ...
