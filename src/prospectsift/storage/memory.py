from prospectsift.models import ResearchResult


class MemoryStorage:
    def __init__(self) -> None:
        self._results: list[ResearchResult] = []

    def save(self, result: ResearchResult) -> None:
        self._results = [item for item in self._results if item.domain != result.domain]
        self._results.append(result)

    def list(self) -> list[ResearchResult]:
        return list(self._results)
