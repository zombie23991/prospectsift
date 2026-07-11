from typing import Protocol

from prospectsift.models import ResearchResult


class StorageBackend(Protocol):
    def save(self, result: ResearchResult) -> None:
        ...

    def get(self, identifier: str) -> ResearchResult | None:
        ...

    def list(
        self,
        *,
        limit: int | None = None,
        offset: int = 0,
        category: str | None = None,
        sort_by_score: bool = False,
        descending: bool = True,
    ) -> list[ResearchResult]:
        ...

    def delete(self, identifier: str) -> bool:
        ...
