from prospectsift.models import ResearchResult


class MemoryStorage:
    def __init__(self) -> None:
        self._results: list[ResearchResult] = []

    def save(self, result: ResearchResult) -> None:
        self._results = [item for item in self._results if item.domain != result.domain]
        self._results.append(result)

    def get(self, identifier: str) -> ResearchResult | None:
        return next((item for item in self._results if item.domain == identifier), None)

    def list(
        self,
        *,
        limit: int | None = None,
        offset: int = 0,
        category: str | None = None,
        sort_by_score: bool = False,
        descending: bool = True,
    ) -> list[ResearchResult]:
        results = [item for item in self._results if category is None or item.category == category]
        if sort_by_score:
            results.sort(key=lambda item: item.score.total, reverse=descending)
        return results[offset:] if limit is None else results[offset : offset + limit]

    def delete(self, identifier: str) -> bool:
        before = len(self._results)
        self._results = [item for item in self._results if item.domain != identifier]
        return len(self._results) != before

    def clear(self) -> None:
        self._results.clear()
