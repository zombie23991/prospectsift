from typing import Any

import requests

from prospectsift.messaging.parsers import parse_llm_json, parse_research_fields
from prospectsift.models import MessagingResult


class OllamaProvider:
    name = "ollama"

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "llama3.1:8b",
        timeout: int = 300,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def generate(self, prompt: str) -> MessagingResult:
        try:
            raw = self.complete_text(prompt)
        except Exception as exc:
            return MessagingResult(provider=self.name, status="error", notes=str(exc)[:220])
        parsed, error = parse_llm_json(raw)
        if error or parsed is None:
            return MessagingResult(provider=self.name, status="error", notes=error or "Invalid JSON")
        return MessagingResult(
            provider=self.name,
            status="done",
            pain_hypothesis=str(parsed.get("pain_hypothesis", "")),
            why_this_prospect=str(parsed.get("why_this_prospect", "")),
            suggested_persona=str(parsed.get("suggested_persona", "")),
            first_message=str(parsed.get("first_message", "")),
            follow_up_1=str(parsed.get("follow_up_1", "")),
            follow_up_2=str(parsed.get("follow_up_2", "")),
            notes=str(parsed.get("notes", "")),
            research_fields=parse_research_fields(parsed),
        )

    def complete_text(self, prompt: str) -> str:
        response = requests.post(
            f"{self.base_url}/api/generate",
            json={
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.3, "num_predict": 700},
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        data: dict[str, Any] = response.json()
        raw = data.get("response")
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError("Ollama returned an empty response.")
        return raw
