from __future__ import annotations

import builtins
from dataclasses import dataclass, field
from datetime import UTC, datetime
from threading import RLock
from time import monotonic
from uuid import uuid4

from prospectsift.models import ResearchResult


@dataclass(frozen=True)
class ChatMessage:
    role: str
    content: str
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())


@dataclass(frozen=True)
class ChatThreadSummary:
    domain: str
    last_message: str
    updated_at: str


class ChatStore:
    def __init__(self) -> None:
        self._messages: dict[str, list[ChatMessage]] = {}
        self._lock = RLock()

    def list(self, domain: str) -> list[ChatMessage]:
        with self._lock:
            return list(self._messages.get(domain, ()))

    def append(self, domain: str, role: str, content: str) -> ChatMessage:
        if role not in {"user", "assistant"}:
            raise ValueError("chat role must be user or assistant")
        clean_content = content.strip()
        if not clean_content:
            raise ValueError("chat content cannot be empty")
        message = ChatMessage(role=role, content=clean_content)
        with self._lock:
            self._messages.setdefault(domain, []).append(message)
        return message

    def clear(self, domain: str) -> None:
        with self._lock:
            self._messages.pop(domain, None)

    def clear_all(self) -> None:
        with self._lock:
            self._messages.clear()

    def threads(self) -> builtins.list[ChatThreadSummary]:
        with self._lock:
            summaries = [
                ChatThreadSummary(
                    domain=domain,
                    last_message=messages[-1].content,
                    updated_at=messages[-1].created_at,
                )
                for domain, messages in self._messages.items()
                if messages
            ]
        return sorted(summaries, key=lambda item: item.updated_at, reverse=True)


@dataclass
class AnalysisRun:
    id: str
    domains: tuple[str, ...]
    providers: tuple[str, ...]
    started_at: str
    source: str = "domains"
    query: str = ""
    status: str = "Running"
    completed: int = 0
    failed: int = 0
    duration_seconds: float = 0.0
    result_domains: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    _started_monotonic: float = field(default_factory=monotonic, repr=False)

    @property
    def progress(self) -> int:
        if not self.domains:
            return 0
        return round(((self.completed + self.failed) / len(self.domains)) * 100)

    @property
    def duration_label(self) -> str:
        seconds = round(self.duration_seconds)
        if seconds < 60:
            return f"{seconds}s"
        minutes, remainder = divmod(seconds, 60)
        return f"{minutes}m {remainder:02d}s"


class RunStore:
    def __init__(self) -> None:
        self._runs: list[AnalysisRun] = []
        self._lock = RLock()

    def begin(
        self,
        domains: list[str],
        providers: tuple[str, ...],
        *,
        source: str = "domains",
        query: str = "",
        status: str = "Running",
    ) -> AnalysisRun:
        run = AnalysisRun(
            id=f"run-{uuid4().hex[:10]}",
            domains=tuple(domains),
            providers=providers,
            started_at=datetime.now(UTC).isoformat(),
            source=source,
            query=query,
            status=status,
        )
        with self._lock:
            self._runs.insert(0, run)
        return run

    def record_result(self, run: AnalysisRun, result: ResearchResult) -> None:
        with self._lock:
            run.completed += 1
            run.result_domains.append(result.domain)

    def record_error(self, run: AnalysisRun, domain: str, message: str) -> None:
        with self._lock:
            run.failed += 1
            run.errors.append(f"{domain}: {message}")

    def set_domains(self, run: AnalysisRun, domains: list[str]) -> None:
        with self._lock:
            run.domains = tuple(domains)
            run.status = "Running"

    def fail(self, run: AnalysisRun, message: str) -> None:
        with self._lock:
            run.errors.append(message)
            run.status = "Failed"
            run.duration_seconds = monotonic() - run._started_monotonic

    def finish(self, run: AnalysisRun) -> None:
        with self._lock:
            run.duration_seconds = monotonic() - run._started_monotonic
            if run.failed == 0:
                run.status = "Completed"
            elif run.completed == 0:
                run.status = "Failed"
            else:
                run.status = "Partial"

    def list(self, status: str | None = None) -> list[AnalysisRun]:
        with self._lock:
            return [run for run in self._runs if status is None or run.status == status]

    def get(self, run_id: str) -> AnalysisRun | None:
        with self._lock:
            return next((run for run in self._runs if run.id == run_id), None)

    def payload(self, run_id: str) -> dict[str, object] | None:
        with self._lock:
            run = next((item for item in self._runs if item.id == run_id), None)
            if run is None:
                return None
            return {
                "id": run.id,
                "status": run.status,
                "source": run.source,
                "query": run.query,
                "domains": list(run.domains),
                "total": len(run.domains),
                "completed": run.completed,
                "failed": run.failed,
                "progress": run.progress,
                "result_domains": list(run.result_domains),
                "errors": list(run.errors),
                "duration": run.duration_label,
            }

    def clear(self) -> None:
        with self._lock:
            self._runs.clear()
